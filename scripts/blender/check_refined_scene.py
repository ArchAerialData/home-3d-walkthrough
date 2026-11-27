"""Validate declared albedo/light refinement without relaxing prior scene checks.

Only approved image references are temporarily projected back to their retained
originals when checking the preceding PBR contract. The actual refined images
are checked independently and every reference is restored in a finally block.
This command never saves the opened Blender file.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "core"), str(Path(__file__).parent)]


def _plain(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return [_plain(item) for item in value]


def _properties(data, names):
    return {name: _plain(getattr(data, name)) for name in names if hasattr(data, name)}


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _packed_hash(image):
    if image.packed_file is None:
        raise ValueError(f"Image is not packed: {image.name}")
    return hashlib.sha256(bytes(image.packed_file.data)).hexdigest()


def _file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _node_tree_state(tree, image_cache=None):
    if tree is None:
        return None
    image_cache = image_cache if image_cache is not None else {}
    records = []
    for node in sorted(tree.nodes, key=lambda item: item.name):
        record = {"name": node.name, "type": node.bl_idname, "inputs": {}}
        record["properties"] = _properties(node, (
            "operation", "blend_type", "data_type", "vector_type", "uv_map", "space", "mode",
            "interpolation", "extension", "projection", "projection_blend", "attribute_name",
            "from_instancer", "invert", "use_clamp", "mute", "is_active_output", "target",
            "sky_type", "sun_direction", "turbidity", "ground_albedo", "sun_disc", "sun_size",
            "sun_intensity", "sun_elevation", "sun_rotation", "altitude", "air_density",
            "dust_density", "ozone_density"))
        for socket in node.inputs:
            record["inputs"][socket.identifier] = _plain(getattr(socket, "default_value", None))
        image = getattr(node, "image", None)
        if image is not None:
            if image.as_pointer() not in image_cache:
                image_cache[image.as_pointer()] = {
                    "name": image.name, "source": image.source, "size": list(image.size),
                    "colorspace": image.colorspace_settings.name, "alpha_mode": image.alpha_mode,
                    "packed_sha256": _packed_hash(image)}
            record["image"] = image_cache[image.as_pointer()]
        records.append(record)
    links = sorted([link.from_node.name, link.from_socket.identifier,
                    link.to_node.name, link.to_socket.identifier] for link in tree.links)
    return {"nodes": records, "links": links}


def capture_fixed_state():
    """Capture authoring state that albedo/lighting refinement cannot change.

    Capture before authoring. The checker compares materials after projecting
    declared image substitutions to their originals; all other fields compare
    directly against the reopened candidate.
    """
    objects, materials, cameras = {}, {}, {}
    images = {}
    for obj in sorted(bpy.context.scene.objects, key=lambda item: item.name):
        objects[obj.name] = {
            "type": obj.type, "parent": obj.parent.name if obj.parent else None,
            "source_id": obj.get("source_id"), "helper_kind": obj.get("helper_kind"),
            "matrix_basis": [list(row) for row in obj.matrix_basis],
            "matrix_parent_inverse": [list(row) for row in obj.matrix_parent_inverse],
            "rotation_mode": obj.rotation_mode, "hide_render": obj.hide_render,
            "hide_viewport": obj.hide_viewport,
            "collections": sorted(collection.name for collection in obj.users_collection),
            "constraints": [{"name": item.name, "type": item.type, "mute": item.mute} for item in obj.constraints],
            "modifiers": [{"name": item.name, "type": item.type,
                           "show_viewport": item.show_viewport, "show_render": item.show_render} for item in obj.modifiers]}
        if obj.type == "CAMERA":
            cameras[obj.name] = _properties(obj.data, ("type", "lens", "lens_unit", "sensor_fit",
                "sensor_width", "sensor_height", "shift_x", "shift_y", "clip_start", "clip_end", "ortho_scale"))
    for material in bpy.data.materials:
        identity = material.get("source_id", material.name)
        if identity in materials:
            raise ValueError(f"Duplicate material identity: {identity}")
        materials[identity] = {"name": material.name, "node_graph_sha256": _digest(_node_tree_state(material.node_tree, images)),
                              "properties": _properties(material, ("use_nodes", "diffuse_color", "surface_render_method",
                                  "use_backface_culling", "use_backface_culling_shadow", "use_transparency_overlap",
                                  "alpha_threshold", "pass_index", "displacement_method"))}
    return {"objects": objects, "materials": materials, "cameras": cameras,
            "active_camera": bpy.context.scene.camera.name if bpy.context.scene.camera else None,
            "frame_current": bpy.context.scene.frame_current}


def capture_lighting_state():
    """Capture every light, world shader and relevant render/color parameter."""
    scene = bpy.context.scene
    lights = {}
    for obj in sorted(scene.objects, key=lambda item: item.name):
        if obj.type != "LIGHT":
            continue
        identity = obj.get("source_id", obj.name)
        if identity in lights:
            raise ValueError(f"Duplicate light identity: {identity}")
        lights[identity] = {"object_name": obj.name, "data_name": obj.data.name,
                           "matrix_basis": [list(row) for row in obj.matrix_basis],
                           "matrix_world": [list(row) for row in obj.matrix_world],
                           "properties": _properties(obj.data, ("type", "color", "energy", "use_shadow",
                               "shadow_soft_size", "angle", "spot_size", "spot_blend", "cutoff_distance",
                               "use_custom_distance", "diffuse_factor", "specular_factor", "volume_factor", "use_nodes")),
                           "node_tree": _node_tree_state(getattr(obj.data, "node_tree", None))}
    world = None if scene.world is None else {
        "name": scene.world.name, "use_nodes": scene.world.use_nodes, "color": list(scene.world.color),
        "node_tree": _node_tree_state(scene.world.node_tree)}
    render = {"render": _properties(scene.render, ("engine", "film_transparent", "resolution_x", "resolution_y",
                  "resolution_percentage", "pixel_aspect_x", "pixel_aspect_y")),
              "view": _properties(scene.view_settings, ("view_transform", "look", "exposure", "gamma", "use_curve_mapping")),
              "display": _properties(scene.display_settings, ("display_device",)),
              "image": _properties(scene.render.image_settings, ("file_format", "color_mode", "color_depth", "compression"))}
    if hasattr(scene, "cycles"):
        render["cycles"] = _properties(scene.cycles, ("samples", "preview_samples", "use_denoising",
            "use_preview_denoising", "use_adaptive_sampling", "adaptive_threshold", "max_bounces",
            "diffuse_bounces", "glossy_bounces", "transmission_bounces", "transparent_max_bounces", "volume_bounces"))
    return {"lights": lights, "world": world, "render": render}


def _image_codes(image):
    """Read packed 8-bit PNG pixels in Blender's existing image coordinates."""
    data = bytes(image.packed_file.data) if image.packed_file else b""
    if not data.startswith(b"\x89PNG\r\n\x1a\n") or len(data) < 26 or data[24] != 8:
        raise ValueError(f"Expected packed 8-bit PNG for albedo proof: {image.name}")
    width, height = image.size
    values = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(values)
    channels = len(values) // (width * height)
    if channels not in (3, 4) or not np.isfinite(values).all() or values.min() < 0 or values.max() > 1:
        raise ValueError(f"Unexpected albedo pixel buffer: {image.name}")
    pixels = np.rint(values.reshape(height, width, channels) * 255).astype(np.uint8)
    if channels == 3:
        pixels = np.concatenate((pixels, np.full((height, width, 1), 255, dtype=np.uint8)), axis=2)
    return pixels


def registered_bilinear(source, width, height):
    """Independent pixel-center interpolation, with source borders clamped."""
    source = np.asarray(source, dtype=np.float32)
    sh, sw = source.shape[:2]
    x = np.clip((np.arange(width, dtype=np.float32) + .5) * sw / width - .5, 0, sw - 1)
    y = np.clip((np.arange(height, dtype=np.float32) + .5) * sh / height - .5, 0, sh - 1)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    x1, y1 = np.minimum(x0 + 1, sw - 1), np.minimum(y0 + 1, sh - 1)
    fx = (x - x0)[None, :, None]
    result = np.empty((height, width, source.shape[2]), dtype=np.float32)
    for start in range(0, height, 64):
        stop = min(start + 64, height)
        top = source[y0[start:stop, None], x0[None, :]] * (1 - fx) + source[y0[start:stop, None], x1[None, :]] * fx
        bottom = source[y1[start:stop, None], x0[None, :]] * (1 - fx) + source[y1[start:stop, None], x1[None, :]] * fx
        fy = (y[start:stop] - y0[start:stop])[:, None, None]
        result[start:stop] = top * (1 - fy) + bottom * fy
    return result


def _protected_source_edges(source_rgb, threshold=16):
    source = source_rgb.astype(np.int16)
    height, width = source.shape[:2]
    padded = np.pad(source, ((1, 1), (1, 1), (0, 0)), mode="edge")
    edges = np.zeros((height, width), dtype=bool)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        neighbor = padded[1+dy:1+dy+height, 1+dx:1+dx+width]
        edges |= np.max(np.abs(source - neighbor), axis=2) > threshold
    padded_edges = np.pad(edges, 1, mode="edge")
    return np.logical_or.reduce([padded_edges[y:y+height, x:x+width] for y in range(3) for x in range(3)])


def compare_albedo_pixels(source, refined, validation):
    """Measure registered pattern preservation; never search for alignment."""
    sh, sw = source.shape[:2]
    height, width = refined.shape[:2]
    if width % sw or height % sh or width // sw != height // sh or width < sw:
        raise ValueError("Refined master must be an integer uniform upscale of its bound original")
    sx, sy = width // sw, height // sh
    reference = registered_bilinear(source[:, :, :3], width, height)
    delta = refined[:, :, :3].astype(np.float32) - reference
    maximum_delta = float(np.max(np.abs(delta)))
    chroma_spread = float(np.max(np.max(delta, axis=2) - np.min(delta, axis=2)))
    protected = _protected_source_edges(source[:, :, :3]).repeat(sy, axis=0).repeat(sx, axis=1)
    protected |= np.any((reference < 5) | (reference > 250), axis=2)
    protected_max = float(np.max(np.abs(delta[protected]))) if protected.any() else 0.0
    block_errors = {}
    for source_block in (8, 16, 32):
        if sh % source_block or sw % source_block:
            continue
        bh, bw = source_block * sy, source_block * sx
        means = delta.reshape(height // bh, bh, width // bw, bw, 3).mean(axis=(1, 3), dtype=np.float64)
        block_errors[str(source_block)] = float(np.max(np.abs(means)))
    alpha = source[:, :, 3].repeat(sy, axis=0).repeat(sx, axis=1)
    alpha_mismatches = int(np.count_nonzero(refined[:, :, 3] != alpha))
    errors = []
    if maximum_delta > validation["max_rgb_delta_code_values"]:
        errors.append("RGB detail exceeds the approved source-relative limit")
    if chroma_spread > validation["max_chroma_delta_code_values"]:
        errors.append("Refinement introduces unapproved chromatic detail")
    if protected_max > validation["max_protected_edge_or_ineligible_delta_code_values"]:
        errors.append("Refinement changes protected source edges or ineligible colors")
    if not block_errors or max(block_errors.values()) > validation["max_block_mean_delta_code_values"]:
        errors.append("Registered source-block color means drift")
    if alpha_mismatches:
        errors.append("Refined alpha differs spatially from nearest-resampled source alpha")
    return {"passed": not errors, "errors": errors, "source_size": [sw, sh], "refined_size": [width, height],
            "max_rgb_delta_code_values": maximum_delta, "max_chroma_delta_code_values": chroma_spread,
            "max_protected_or_ineligible_delta_code_values": protected_max,
            "registered_block_mean_max_errors": block_errors, "alpha_mismatched_pixels": alpha_mismatches,
            "rgb_delta_rmse_code_values": float(np.sqrt(np.mean(delta * delta, dtype=np.float64))),
            "detail_pixel_fraction_above_half_code": float(np.mean(np.max(np.abs(delta), axis=2) > .51)),
            "alignment_search": False}


def check_albedo_images(manifest, refinement, errors):
    from walkthrough.refinement import build_albedo_refinement_plan

    organization = json.loads(bpy.data.texts["scene.organization.json"].as_string())
    plan = build_albedo_refinement_plan(manifest, organization)
    albedo = refinement["albedo"]
    if albedo.get("plan") != plan:
        errors.append("Albedo plan differs from deterministic source/organization policy")
    planned_images = {record["refined_image_id"]: record for record in plan["images"]}
    files = {record["refined_image_id"]: record for record in albedo["files"]}
    if len(files) != len(albedo["files"]) or set(files) != set(planned_images):
        errors.append("Refined image inventory differs from plan")
    bindings = albedo["bindings"]
    materials = {record["source_id"]: record for record in plan["materials"] if record["action"] == "refine_albedo"}
    actual_material_ids = [record["material_source_id"] for record in bindings]
    if len(set(actual_material_ids)) != len(actual_material_ids) or set(actual_material_ids) != set(materials):
        errors.append("Refined Base Color binding material inventory differs from plan")
    image_names = {record["image_name"] for record in files.values()}
    tagged_names = {image.name for image in bpy.data.images if image.get("refinement_kind") == "albedo"}
    if image_names != tagged_names:
        errors.append("Packed refined-albedo inventory differs from declared files")
    details = []
    for refined_id in sorted(set(files) & set(planned_images)):
        record, planned = files[refined_id], planned_images[refined_id]
        original = bpy.data.images.get(record["original_image_name"])
        image = bpy.data.images.get(record["image_name"])
        source_id = planned["refined_from_image_id"]
        if original is None or image is None:
            errors.append(f"{refined_id}: retained input or refined image is missing")
            continue
        if record["refined_from_image_id"] != source_id or image.get("refined_from_image_id") != source_id:
            errors.append(f"{refined_id}: original image identity differs")
        if [record["width"], record["height"]] != planned["master_size"] or list(image.size) != planned["master_size"]:
            errors.append(f"{refined_id}: refined master dimensions differ from plan")
        if image.colorspace_settings.name != "sRGB":
            errors.append(f"{refined_id}: refined color image must use sRGB")
        path = (REPO / record["path"]).resolve()
        if not path.is_relative_to(REPO) or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
            errors.append(f"{refined_id}: generated image file is missing or hash differs")
        if _packed_hash(image) != record["sha256"]:
            errors.append(f"{refined_id}: packed refined-image hash differs")
        bound_users = [binding for binding in bindings if binding["replacement_image_name"] == image.name]
        if {binding["material_source_id"] for binding in bound_users} != set(planned["material_ids"]):
            errors.append(f"{refined_id}: shared image is bound to the wrong source materials")
        if any(binding["original_image_name"] != original.name or binding["original_sha256"] != _packed_hash(original)
               or binding["refined_sha256"] != record["sha256"] for binding in bound_users):
            errors.append(f"{refined_id}: file/binding provenance differs")
        source_images = [item for item in bpy.data.images if item.get("source_image_id") == source_id]
        if len(source_images) != 1:
            errors.append(f"{refined_id}: expected one retained captured source image")
            continue
        source_pixels = _image_codes(source_images[0])
        original_pixels = _image_codes(original)
        orientation = record.get("source_to_bound_orientation")
        oriented = source_pixels if orientation == "identity" else source_pixels[::-1] if orientation == "flip_y" else None
        # The existing canvas/glTF roundtrip can quantize partially transparent
        # RGB by one code value. This is a bound-input provenance tolerance, not
        # an additional allowance on newly refined pixels. Alpha stays exact.
        orientation_shape = oriented is not None and oriented.shape == original_pixels.shape
        source_rgb_error = int(np.max(np.abs(oriented[:, :, :3].astype(np.int16) - original_pixels[:, :, :3].astype(np.int16)))) if orientation_shape else None
        source_alpha_exact = orientation_shape and np.array_equal(oriented[:, :, 3], original_pixels[:, :, 3])
        if not orientation_shape or source_rgb_error > 1 or not source_alpha_exact:
            errors.append(f"{refined_id}: declared source-to-bound pixel orientation proof fails")
        metrics = compare_albedo_pixels(original_pixels, _image_codes(image), plan["validation"])
        errors.extend(f"{refined_id}: {message}" for message in metrics["errors"])
        details.append({"refined_image_id": refined_id, "source_to_bound_orientation": orientation,
                        "source_to_bound_max_rgb_error_codes": source_rgb_error,
                        "source_to_bound_alpha_exact": bool(source_alpha_exact), **metrics})
        if len(details) % 10 == 0 or len(details) == len(planned_images):
            print(f"Checked registered albedo masters: {len(details)}/{len(planned_images)}", flush=True)
    return {"planned_images": len(planned_images), "checked_images": len(details),
            "planned_materials": len(materials), "images": details}


def check_lighting_config(manifest, refinement, errors):
    from walkthrough.units import html_to_blender

    config = refinement["lighting"]["config"]
    config_file = REPO / "config/refined-lighting.json"
    if config != json.loads(config_file.read_text(encoding="utf-8")):
        errors.append("Saved lighting config differs from the tracked refinement config")
    calibration = config["blender_calibration"]
    override = config["light_overrides"]
    objects = {obj.get("source_id"): obj for obj in bpy.context.scene.objects if obj.get("source_id")}
    originals = {node["source_id"]: node for node in manifest["nodes"]}
    sun = objects[override["sun_source_id"]]
    target = np.asarray(html_to_blender(calibration["sun_target_html"]), dtype=np.float64)
    matrix = np.asarray(sun.matrix_world, dtype=np.float64)
    toward_target = target - matrix[:3, 3]
    direction = -matrix[:3, 2]
    toward_target /= np.linalg.norm(toward_target)
    direction /= np.linalg.norm(direction)
    alignment = float(np.dot(direction, toward_target))
    if not math.isfinite(alignment) or alignment < 1 - 1e-6:
        errors.append("SUN world direction does not aim at the declared HTML target")
    if not math.isclose(sun.data.energy, calibration["sun_energy"], rel_tol=1e-6, abs_tol=1e-6):
        errors.append("SUN radiometric energy differs from declared Blender calibration")
    if not np.allclose(list(sun.data.color), override["sun_color_linear"], rtol=1e-6, atol=1e-7):
        errors.append("SUN color differs from declared lighting config")
    for identity, obj in objects.items():
        if obj.type != "LIGHT" or obj.data.type != "POINT":
            continue
        expected = originals[identity]["light"]["intensity"] * override["point_intensity_multiplier"] * calibration["point_watts_per_source_intensity"]
        if not math.isclose(obj.data.energy, expected, rel_tol=1e-6, abs_tol=1e-6):
            errors.append(f"Point light energy differs from source-derived calibration: {identity}")
        if not math.isclose(obj.data.shadow_soft_size, calibration["point_soft_size_m"], rel_tol=1e-6, abs_tol=1e-7):
            errors.append(f"Point light radius differs from declared calibration: {identity}")
    environment = refinement["environment"]
    image = bpy.data.images.get(environment["image_name"])
    if image is None or _packed_hash(image) != environment["blender_sha256"]:
        errors.append("Packed Blender environment differs from the declared generated sky")
    elif list(image.size) != environment["blender_size"] or image.colorspace_settings.name != "Linear Rec.709":
        errors.append("Blender environment dimensions or linear color space differ")
    environment_pixel_error = None
    if image is not None:
        if not image.is_float or not image.packed_file or bytes(image.packed_file.data)[:4] != b"\x76\x2f\x31\x01":
            errors.append("Blender environment must contain floating-point EXR data")
        else:
            # Independently sample the analytic sky in the packed Blender image.
            # Correct labels alone do not prove that EXR bytes contain linear
            # radiance: Image.save() can apply an sRGB transfer during encoding.
            width, height = image.size
            sky = config["environment"]["analytic_sky"]
            horizon, zenith, ground = [np.asarray(sky[key], dtype=np.float64)
                                      for key in ("horizon_linear", "zenith_linear", "ground_linear")]
            toward_sun = np.asarray([-48.0, 58.0, 48.0]); toward_sun /= np.linalg.norm(toward_sun)
            samples = ((0, 0), (width//4, height//2), (width//2, height//2),
                       (3*width//4, height//2), (width-1, height-1),
                       (width//8, 3*height//4), (7*width//8, height//4), (width//2, height-1))
            environment_pixel_error = 0.0
            for x, y in samples:
                longitude = (.5-(x+.5)/width)*2*math.pi
                latitude = ((y+.5)/height-.5)*math.pi
                direction = np.asarray([math.cos(latitude)*math.sin(longitude), math.sin(latitude),
                                        math.cos(latitude)*math.cos(longitude)])
                up = direction[1]
                expected = horizon + (zenith-horizon)*max(up, 0)**.55
                lower = min(max(-up*5, 0), 1)
                expected = expected*(1-lower)+ground*lower
                angle = math.acos(float(np.clip(direction @ toward_sun, -1, 1)))
                expected += math.exp(-.5*(angle/sky["soft_lobe_width_radians"])**2)*np.asarray(sky["soft_lobe_linear"])
                offset = (y*width+x)*4
                actual = np.asarray(image.pixels[offset:offset+4], dtype=np.float64)
                error = float(np.max(np.abs(actual-np.append(expected, 1))))
                environment_pixel_error = max(environment_pixel_error, error) if np.isfinite(actual).all() else math.inf
            if environment_pixel_error > 1e-6:
                errors.append("Packed environment radiance differs from the linear analytic sky")
    for role in ("web", "blender"):
        path = (REPO / environment[role + "_path"]).resolve()
        if not path.is_relative_to(REPO) or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != environment[role + "_sha256"]:
            errors.append(f"Generated {role} sky file is missing or hash differs")
    world = bpy.context.scene.world
    outputs = [node for node in world.node_tree.nodes if node.bl_idname == "ShaderNodeOutputWorld" and node.is_active_output] if world and world.use_nodes else []
    background = outputs[0].inputs["Surface"].links[0].from_node if len(outputs) == 1 and len(outputs[0].inputs["Surface"].links) == 1 else None
    if background is None or background.bl_idname != "ShaderNodeBackground":
        errors.append("World requires one directly connected Background shader")
    else:
        strength, color = background.inputs["Strength"], background.inputs["Color"]
        if strength.is_linked or not math.isclose(strength.default_value, config["environment"]["strength"], rel_tol=1e-6, abs_tol=1e-7):
            errors.append("World strength differs from lighting configuration")
        env_node = color.links[0].from_node if len(color.links) == 1 else None
        if env_node is None or env_node.bl_idname != "ShaderNodeTexEnvironment" or env_node.image != image or env_node.inputs["Vector"].is_linked:
            errors.append("World color must use the approved environment with its baked orientation")
    return {"sun_target_html": calibration["sun_target_html"], "sun_direction_target_dot": alignment,
            "environment_image": environment["image_name"],
            "environment_sample_max_linear_error": environment_pixel_error}


def _validate_bindings(refinement, errors):
    bindings = []
    seen = set()
    for record in refinement["albedo"]["bindings"]:
        identity = (record["material_source_id"], record["node_name"])
        if identity in seen:
            errors.append(f"Duplicate albedo binding: {identity}")
            continue
        seen.add(identity)
        materials = [material for material in bpy.data.materials if material.get("source_id") == identity[0]]
        if len(materials) != 1:
            errors.append(f"Albedo binding material missing/duplicated: {identity}")
            continue
        node = materials[0].node_tree.nodes.get(identity[1])
        original = bpy.data.images.get(record["original_image_name"])
        replacement = bpy.data.images.get(record["replacement_image_name"])
        if node is None or node.bl_idname != "ShaderNodeTexImage" or original is None or replacement is None:
            errors.append(f"Albedo binding node or retained image is missing: {identity}")
            continue
        if node.image != replacement or original == replacement:
            errors.append(f"Albedo binding does not use its declared distinct replacement: {identity}")
        if _packed_hash(original) != record["original_sha256"] or _packed_hash(replacement) != record["refined_sha256"]:
            errors.append(f"Albedo binding packed-image hash differs: {identity}")
        if replacement.get("refinement_kind") != "albedo" or replacement.get("refinement_version") != 1:
            errors.append(f"Albedo refinement provenance is missing: {identity}")
        if replacement.get("source_image_id") is not None or replacement.get("pbr_profile") is not None:
            errors.append(f"Refined albedo must not impersonate a retained original or normal/ORM map: {identity}")
        if replacement.colorspace_settings.name != original.colorspace_settings.name or replacement.alpha_mode != original.alpha_mode:
            errors.append(f"Albedo replacement color space or alpha interpretation changed: {identity}")
        from check_material_scene import _principled, _upstream_nodes
        shader = _principled(materials[0])
        if node not in _upstream_nodes(shader.inputs["Base Color"]):
            errors.append(f"Declared albedo image is not upstream of Base Color: {identity}")
        for socket in shader.inputs:
            if socket.name != "Base Color" and node in _upstream_nodes(socket):
                errors.append(f"Albedo replacement also changes protected {socket.name} branch: {identity}")
        bindings.append((node, original, replacement))
    return bindings


@contextmanager
def original_albedo_projection(bindings):
    saved = [(node, node.image) for node, _, _ in bindings]
    try:
        for node, original, _ in bindings:
            node.image = original
        yield
    finally:
        for node, image in saved:
            node.image = image


def check(manifest, refinement_path=None):
    from check_material_scene import check as check_previous

    text = bpy.data.texts.get("scene.refinement.json")
    if text is None:
        raise ValueError("Embedded scene.refinement.json is required")
    refinement = json.loads(text.as_string())
    errors = []
    if refinement.get("source_sha256") != manifest["source_sha256"]:
        errors.append("Refinement source hash differs")
    if refinement_path is not None and refinement != json.loads(refinement_path.read_text(encoding="utf-8")):
        errors.append("Embedded refinement differs from supplied report")
    lighting = refinement["lighting"]
    current_lighting = capture_lighting_state()
    if current_lighting != lighting["expected"]:
        errors.append("Saved lighting/world/render state differs from the declared refinement")
    before_lights, after_lights = lighting["before"]["lights"], lighting["expected"]["lights"]
    allowed_rotations = lighting.get("allowed_transform_ids", [])
    if len(set(allowed_rotations)) != len(allowed_rotations):
        errors.append("Allowed light-rotation list contains duplicate source IDs")
    source_types = {node["source_id"]: node["type"] for node in manifest["nodes"]}
    if any(identity not in before_lights or source_types.get(identity) != "DirectionalLight"
           or before_lights[identity]["properties"]["type"] != "SUN" for identity in allowed_rotations):
        errors.append("Only an existing source directional/SUN light may have a declared rotation correction")
    if set(before_lights) != set(after_lights):
        errors.append("Refinement must not add or remove light objects")
    for identity in set(before_lights) & set(after_lights):
        before, after = before_lights[identity], after_lights[identity]
        if any(before[key] != after[key] for key in ("object_name", "data_name")) or before["properties"]["type"] != after["properties"]["type"]:
            errors.append(f"Existing light identity/type changed: {identity}")
        if identity not in allowed_rotations:
            if any(before[key] != after[key] for key in ("matrix_basis", "matrix_world")):
                errors.append(f"Undeclared source light transform changed: {identity}")
        else:
            for key in ("matrix_basis", "matrix_world"):
                old, new = np.asarray(before[key]), np.asarray(after[key])
                if not np.array_equal(old[:3, 3], new[:3, 3]):
                    errors.append(f"Declared SUN correction moved its position: {identity}/{key}")
                if not np.allclose(old[:3, :3].T @ old[:3, :3], new[:3, :3].T @ new[:3, :3], rtol=1e-6, atol=1e-7):
                    errors.append(f"Declared SUN correction changed scale/shear: {identity}/{key}")
                if np.linalg.det(old[:3, :3]) * np.linalg.det(new[:3, :3]) <= 0:
                    errors.append(f"Declared SUN correction changed handedness: {identity}/{key}")
    bindings = _validate_bindings(refinement, errors)
    albedo = check_albedo_images(manifest, refinement, errors)
    lighting_config = check_lighting_config(manifest, refinement, errors)
    with original_albedo_projection(bindings):
        fixed = capture_fixed_state()
        for identity in allowed_rotations:
            if identity in before_lights:
                name = before_lights[identity]["object_name"]
                if name in fixed["objects"] and name in refinement["fixed_state"]["objects"]:
                    fixed["objects"][name]["matrix_basis"] = refinement["fixed_state"]["objects"][name]["matrix_basis"]
        if fixed != refinement["fixed_state"]:
            for category in set(fixed) | set(refinement["fixed_state"]):
                if fixed.get(category) != refinement["fixed_state"].get(category):
                    errors.append(f"Protected {category} changed outside declared albedo substitutions")
        previous = check_previous(manifest)
    errors.extend(previous["errors"])
    return {"schema_version": 1, "passed": not errors, "errors": errors,
            "blend_file": bpy.data.filepath, "source_sha256": manifest["source_sha256"],
            "declared_albedo_bindings": len(bindings), "lighting_matches_declared": current_lighting == lighting["expected"],
            "albedo": albedo, "allowed_light_rotation_ids": allowed_rotations,
            "lighting_config": lighting_config,
            "previous_material_contract": previous}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default="build/extract/manifest.json")
    parser.add_argument("--refinement-report")
    parser.add_argument("--report", default="build/verify/refined-saved-report.json")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    output = (REPO / args.report).resolve()
    if not output.is_relative_to((REPO / "build").resolve()):
        raise ValueError("Refined-scene validation report must remain under build/")
    try:
        blend_path = Path(bpy.data.filepath)
        if not bpy.data.filepath or not blend_path.is_file():
            raise ValueError("Load the saved refined candidate before running this checker")
        blend_hash = _file_hash(blend_path)
        manifest = json.loads((REPO / args.manifest).read_text(encoding="utf-8"))
        report = check(manifest, (REPO / args.refinement_report).resolve() if args.refinement_report else None)
        report["blend_sha256"] = blend_hash
        if _file_hash(blend_path) != blend_hash:
            report["errors"].append("Candidate .blend bytes changed while verification was running")
            report["passed"] = False
    except Exception as error:
        report = {"schema_version": 1, "passed": False, "blend_file": bpy.data.filepath,
                  "errors": [f"refined verification error: {type(error).__name__}: {error}"]}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": report["passed"], "errors": report["errors"][:15], "report": str(output)}), flush=True)
    if not report["passed"]:
        raise RuntimeError("Saved refined scene verification failed")


if __name__ == "__main__":
    main()
