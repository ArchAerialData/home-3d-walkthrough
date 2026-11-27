"""Render an unsaved native-Blender proof from the saved refined candidate.

Example (Blender 5.3, background):
  blender --background --python-exit-code 1 --python scripts/blender/render_refined_proof.py

The only temporary object is a comparison camera. Existing materials, lights,
world, geometry, helpers, animations and visibility are retained and checked.
The script writes a PNG and JSON proof report, never a .blend or preferences.
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "core"), str(Path(__file__).parent)]

from walkthrough.units import ft_to_m, html_to_blender
from check_refined_scene import capture_fixed_state, capture_lighting_state
from prepare_scene import data_fingerprints, source_objects


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _layer_tree(layer):
    yield layer
    for child in layer.children:
        yield from _layer_tree(child)


def require_default_walk_state(scene):
    """Fail instead of silently changing authored visibility or door poses."""
    style = "oxblood_olive"
    if scene.get("active_style") != style or scene.frame_current != 30:
        raise ValueError("Proof requires the saved default style and original frame-30 door pose")
    layer = scene.view_layers.get("style." + style)
    if layer is None or not layer.use:
        raise ValueError("Default style render layer is missing or disabled")
    if any(item.use for item in scene.view_layers if item != layer):
        raise ValueError("Proof requires only the default style render layer to be enabled")
    roof_layers = [item for item in _layer_tree(layer.layer_collection) if item.collection.name == "roof"]
    if len(roof_layers) != 1 or roof_layers[0].exclude or roof_layers[0].collection.hide_render:
        raise ValueError("Proof requires the saved walk-mode roof collection to be enabled")
    roof_meshes = [obj for obj in scene.objects if obj.type == "MESH" and obj.get("source_roof_member")]
    if not roof_meshes or any(obj.hide_render or obj.name not in layer.objects for obj in roof_meshes):
        raise ValueError("Original roof meshes are missing from the default walk-mode render")
    return layer


def layer_state(scene):
    return {layer.name: {"use": layer.use,
                         "collections": {item.collection.name: item.exclude
                                         for item in _layer_tree(layer.layer_collection)}}
            for layer in scene.view_layers}


def require_proof_style(layer):
    """Require the actual saved layer inventory; never mask an authoring bug.

    Blender 5.3 can retain enabled room subcollections below an excluded style
    parent. Parent exclusion flags alone therefore do not establish parity.
    """
    layer.update()
    expected = {node["source_id"] for node in json.loads(bpy.data.texts["source.manifest.json"].as_string())["nodes"]
                if node["type"] == "Mesh" and node.get("style_id") in (None, "oxblood_olive")}
    actual = {obj["source_id"] for obj in layer.objects
              if obj.type == "MESH" and obj.get("source_id") and not obj.hide_render}
    if actual != expected:
        raise ValueError(f"Native proof render inventory differs: {len(actual)} actual / {len(expected)} expected; "
                         f"extra={sorted(actual-expected)[:8]}, missing={sorted(expected-actual)[:8]}")
    counts = Counter(obj.get("source_style_id") or "shared" for obj in layer.objects
                     if obj.type == "MESH" and obj.get("source_id") and not obj.hide_render)
    if set(counts) != {"shared", "oxblood_olive"}:
        raise ValueError(f"Native proof contains inactive variants: {dict(counts)}")
    return {"source_mesh_count": len(actual), "by_style": dict(counts),
            "inactive_variants_absent": True, "roof_enabled": True,
            "saved_collection_state_used_without_overrides": True}


def require_linear_environment(scene):
    """Reject mislabeled or non-floating World assets before native rendering."""
    world = scene.world
    if world is None or not world.use_nodes or world.node_tree is None:
        raise ValueError("Native proof requires the authored node-based daylight World")
    environments = [node.image for node in world.node_tree.nodes
                    if node.type == "TEX_ENVIRONMENT" and node.image is not None]
    if len(environments) != 1:
        raise ValueError("Native proof requires exactly one authored World environment image")
    image = environments[0]
    if image.colorspace_settings.name != "Linear Rec.709" or not image.is_float:
        raise ValueError(f"World environment must be floating Linear Rec.709: {image.name} "
                         f"({image.colorspace_settings.name}, is_float={image.is_float})")
    if image.packed_file is None:
        raise ValueError("Native proof requires the World environment to remain packed")
    encoded = bytes(image.packed_file.data)
    if not encoded.startswith(b"\x76\x2f\x31\x01"):
        raise ValueError("Native proof requires a packed OpenEXR World environment")
    return {"image_name": image.name, "colorspace": image.colorspace_settings.name,
            "floating_point": True, "packed_format": "OpenEXR",
            "packed_sha256": hashlib.sha256(encoded).hexdigest()}


@contextmanager
def render_device(scene):
    """Prefer the RTX 4070 Ti SUPER through OptiX; never save preferences."""
    old_scene_device = scene.cycles.device
    addon = bpy.context.preferences.addons.get("cycles")
    prefs = addon.preferences if addon else None
    old_backend = prefs.compute_device_type if prefs else None
    old_devices = {}
    result = {"backend": "CPU", "devices": ["CPU"], "gpu_attempted": False}
    try:
        scene.cycles.device = "CPU"
        if prefs:
            try:
                old_devices = {(device.id, device.name, device.type): device.use for device in prefs.devices}
                prefs.compute_device_type = "OPTIX"
                prefs.get_devices()
                devices = [device for device in prefs.devices if device.type == "OPTIX"]
                preferred = [device for device in devices
                             if "4070tisuper" in device.name.lower().replace(" ", "")]
                selected = preferred or sorted(devices, key=lambda device: device.name)[:1]
                if selected:
                    for device in prefs.devices:
                        device.use = device in selected
                    scene.cycles.device = "GPU"
                    result.update({"backend": "OPTIX", "devices": [device.name for device in selected],
                                   "gpu_attempted": True})
                else:
                    result["fallback_reason"] = "No OptiX device available"
            except Exception as error:
                scene.cycles.device = "CPU"
                result["fallback_reason"] = f"OptiX unavailable: {error}"
        yield result
    finally:
        scene.cycles.device = old_scene_device
        if prefs:
            for device in prefs.devices:
                key = (device.id, device.name, device.type)
                if key in old_devices:
                    device.use = old_devices[key]
            prefs.compute_device_type = old_backend


def proof_camera(scene):
    eye_html = (10.5, 5.4, 10.0)
    yaw, pitch = math.radians(90), 0.0
    eye = Vector(html_to_blender(eye_html))
    direction_html = (-math.sin(yaw) * math.cos(pitch), math.sin(pitch),
                      -math.cos(yaw) * math.cos(pitch))
    direction = Vector(html_to_blender(direction_html)).normalized()
    camera_data = bpy.data.cameras.new("proof.refined_living.unsaved")
    camera = bpy.data.objects.new("proof.refined_living.unsaved", camera_data)
    scene.collection.objects.link(camera)
    camera.location = eye
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    camera_data.type = "PERSP"
    camera_data.sensor_fit = "VERTICAL"
    camera_data.sensor_height = 24
    camera_data.lens = camera_data.sensor_height / (2 * math.tan(math.radians(72) / 2))
    camera_data.clip_start = ft_to_m(.4)
    camera_data.clip_end = ft_to_m(500)
    camera_data.dof.use_dof = False
    scene.camera = camera
    return camera, {"eye_html_feet": list(eye_html), "eye_blender_meters": list(eye),
                    "direction_html": list(direction_html), "yaw_degrees": 90,
                    "pitch_degrees": 0, "vertical_fov_degrees": 72,
                    "resolution": [960, 800], "sensor_fit": "VERTICAL"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="build/refinement/house-refined.blend")
    parser.add_argument("--output", default="build/verify/refined-native-living.png")
    parser.add_argument("--report", default="build/verify/refined-native-report.json")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    source, output, report_path = [(REPO / value).resolve() for value in (args.input, args.output, args.report)]
    if bpy.app.version[:2] != (5, 3):
        raise ValueError("Native proof must run in Blender 5.3")
    if source.suffix.lower() != ".blend" or not source.is_file():
        raise FileNotFoundError(f"Refined candidate is not ready: {source}")
    if output.suffix.lower() != ".png" or report_path.suffix.lower() != ".json":
        raise ValueError("Proof outputs must be PNG and JSON; no authoring-file output is supported")
    source_hash = file_hash(source)
    if not bpy.data.filepath or Path(bpy.data.filepath).resolve() != source:
        bpy.ops.wm.open_mainfile(filepath=str(source))
    scene = bpy.context.scene
    if not scene.get("refinement_version") or not bpy.data.texts.get("scene.refinement.json"):
        raise ValueError("Input must be the saved refined candidate")
    layer = require_default_walk_state(scene)
    render_inventory = require_proof_style(layer)
    environment = require_linear_environment(scene)
    before_fixed = capture_fixed_state()
    before_lighting = capture_lighting_state()
    before_meshes = data_fingerprints(source_objects())["meshes"]
    before_layers = layer_state(scene)
    old_camera = scene.camera
    render_names = ("engine", "resolution_x", "resolution_y", "resolution_percentage", "pixel_aspect_x",
                    "pixel_aspect_y", "filepath", "use_file_extension", "use_border", "use_crop_to_border")
    old_render = {name: getattr(scene.render, name) for name in render_names}
    old_image = {name: getattr(scene.render.image_settings, name)
                 for name in ("file_format", "color_mode", "color_depth", "compression")}
    old_cycles = {name: getattr(scene.cycles, name) for name in ("samples", "use_denoising")}
    output.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    camera = None
    camera_name = None
    report = {"schema_version": 1, "passed": False, "input": str(source), "input_sha256": source_hash,
              "output": str(output), "blender_version": bpy.app.version_string,
              "style": "oxblood_olive", "mode": "walk", "frame": 30,
              "render_inventory": render_inventory, "world_environment": environment,
              "engine": "CYCLES", "samples": 32, "denoising": True,
              "saved_blend": False, "saved_preferences": False}
    start = time.monotonic()
    error = None
    try:
        camera, report["camera"] = proof_camera(scene)
        camera_name = camera.name
        scene.render.engine = "CYCLES"
        scene.render.resolution_x, scene.render.resolution_y = 960, 800
        scene.render.resolution_percentage = 100
        scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
        scene.render.use_border = scene.render.use_crop_to_border = False
        scene.render.filepath = str(output)
        scene.render.use_file_extension = True
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGBA"
        scene.render.image_settings.color_depth = "8"
        scene.cycles.samples, scene.cycles.use_denoising = 32, True
        bpy.context.view_layer.update()
        actual_direction = (camera.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
        expected_direction = Vector(html_to_blender(tuple(report["camera"]["direction_html"]))).normalized()
        if actual_direction.dot(expected_direction) < 1 - 1e-6:
            raise ValueError("Temporary comparison camera has the wrong orientation")
        if abs(camera.data.angle_y - math.radians(72)) > 1e-6:
            raise ValueError("Temporary comparison camera has the wrong vertical field of view")
        with render_device(scene) as device:
            report["device"] = device
            try:
                result = bpy.ops.render.render(write_still=True, layer=layer.name, scene=scene.name)
            except Exception as gpu_error:
                if device["backend"] != "OPTIX":
                    raise
                device.update({"backend": "CPU", "devices": ["CPU"],
                               "fallback_reason": f"OptiX render failed: {gpu_error}"})
                scene.cycles.device = "CPU"
                result = bpy.ops.render.render(write_still=True, layer=layer.name, scene=scene.name)
            if "FINISHED" not in result or not output.is_file():
                raise RuntimeError("Native proof did not write a completed PNG")
        report["output_sha256"] = file_hash(output)
    except Exception as caught:
        error = caught
        report["error"] = str(caught)
    finally:
        scene.camera = old_camera
        if camera is not None:
            camera_data = camera.data
            bpy.data.objects.remove(camera, do_unlink=True)
            bpy.data.cameras.remove(camera_data)
        for name, value in old_render.items():
            setattr(scene.render, name, value)
        for name, value in old_image.items():
            setattr(scene.render.image_settings, name, value)
        for name, value in old_cycles.items():
            setattr(scene.cycles, name, value)
        bpy.context.view_layer.update()
        report["existing_objects_materials_cameras_unchanged"] = capture_fixed_state() == before_fixed
        report["existing_geometry_uv_assignments_unchanged"] = data_fingerprints(source_objects())["meshes"] == before_meshes
        report["existing_world_lights_and_render_settings_restored"] = capture_lighting_state() == before_lighting
        report["input_file_unchanged"] = file_hash(source) == source_hash
        report["view_layer_state_unchanged"] = layer_state(scene) == before_layers
        report["temporary_camera_removed"] = camera_name is None or camera_name not in bpy.data.objects
        checks = (report["existing_objects_materials_cameras_unchanged"],
                  report["existing_geometry_uv_assignments_unchanged"],
                  report["existing_world_lights_and_render_settings_restored"],
                  report["input_file_unchanged"], report["temporary_camera_removed"],
                  report["view_layer_state_unchanged"])
        report["elapsed_seconds"] = time.monotonic() - start
        report["passed"] = error is None and all(checks)
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report), flush=True)
    if error is not None:
        raise error
    if not report["passed"]:
        raise RuntimeError("Native proof altered existing authoring state; see its JSON report")


if __name__ == "__main__":
    main()
