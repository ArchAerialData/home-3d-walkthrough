"""Refine existing PBR albedo and lighting without rebuilding the source scene."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys

import bpy
import numpy as np
from mathutils import Vector

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "core"), str(Path(__file__).parent)]
from walkthrough.refinement import build_albedo_refinement_plan
from walkthrough.units import html_to_blender
from prepare_scene import configure_layers, enable_all, embed, write_json
from upgrade_materials import principled, find_image, image_nodes, derivative_image, compact_delivery_metadata
from refined_maps import pixels, write_albedo, generate_sky


def packed_hash(image):
    return hashlib.sha256(bytes(image.packed_file.data)).hexdigest()


def apply_albedo(plan, manifest):
    materials = {m.get("source_id"): m for m in bpy.data.materials if m.get("source_id")}
    by_image = {image["refined_from_image_id"]: image for image in plan["images"]}
    textures = {t["source_id"]: t for t in manifest["textures"]}
    captured = {i.get("source_image_id"): i for i in bpy.data.images if i.get("source_image_id")}
    candidates = {}
    for record in plan["materials"]:
        if record["action"] != "refine_albedo":
            continue
        mat = materials[record["source_id"]]
        node = find_image(principled(mat).inputs["Base Color"])
        if node is None:
            raise ValueError(f"Expected Base Color image: {mat.name}")
        # Original texture provenance determines orientation; never search for a fit.
        source = next(m for m in manifest["materials"] if m["source_id"] == record["source_id"])
        texture = textures[source["maps"]["map"]]
        image_id = texture["image_id"]
        orientation = "flip_y" if texture["flip_y"] else "identity"
        reference = pixels(captured[image_id])
        if orientation == "flip_y": reference = reference[::-1]
        actual = pixels(node.image)
        # Canvas premultiplication roundtrips can differ by a code value in RGB;
        # alpha and registered orientation are independently checked after save.
        error = float(np.max(np.abs(reference-actual))*255)
        if error > 1.01:
            raise ValueError(f"Source/bound image orientation mismatch: {image_id}: {error}")
        group = candidates.setdefault(image_id, {"original": node.image, "orientation": orientation, "uses": []})
        if packed_hash(group["original"]) != packed_hash(node.image):
            raise ValueError(f"One captured image has differently encoded bound inputs: {image_id}")
        group["uses"].append((mat, node, node.image))
    if set(candidates) != set(by_image):
        raise ValueError("Bound albedo inventory differs from plan")
    files, bindings = [], []
    for image_id, group in candidates.items():
        print(f"Refining source albedo: {image_id}", flush=True)
        image, file = write_albedo(group["original"], by_image[image_id], REPO)
        file["source_to_bound_orientation"] = group["orientation"]
        files.append(file)
        for mat, node, original in group["uses"]:
            original.use_fake_user = True
            bindings.append({"material_source_id": mat["source_id"], "node_name": node.name,
                             "original_image_name": original.name, "replacement_image_name": image.name,
                             "original_sha256": packed_hash(original), "refined_sha256": packed_hash(image)})
            node.image = image
    return {"plan": plan, "files": files, "bindings": bindings}


def set_rotation_preserving_mode(obj, quaternion):
    """Set the active Blender rotation representation without changing its mode."""
    if obj.rotation_mode == 'QUATERNION':
        obj.rotation_quaternion = quaternion
    elif obj.rotation_mode == 'AXIS_ANGLE':
        axis, angle = quaternion.to_axis_angle()
        obj.rotation_axis_angle = (angle, *axis)
    else:
        obj.rotation_euler = quaternion.to_euler(obj.rotation_mode)


def apply_lighting(config, manifest, environment):
    objects = {o.get("source_id"): o for o in bpy.data.objects if o.get("source_id")}
    nodes = {n["source_id"]: n for n in manifest["nodes"]}
    override = config["light_overrides"]
    calibration = config["blender_calibration"]
    sun = objects[override["sun_source_id"]]
    target = Vector(html_to_blender(tuple(calibration["sun_target_html"])))
    direction = target-sun.matrix_world.translation
    world_rotation = direction.to_track_quat('-Z', 'Y')
    if sun.parent:
        effective_parent = sun.parent.matrix_world @ sun.matrix_parent_inverse
        world_rotation = effective_parent.to_quaternion().inverted() @ world_rotation
    set_rotation_preserving_mode(sun, world_rotation)
    sun.data.energy = calibration["sun_energy"]
    sun.data.color = override["sun_color_linear"]
    sun.data.angle = math.radians(calibration.get("sun_angle_degrees", 3.0))
    for identity, obj in objects.items():
        if obj.type == "LIGHT" and obj.data.type == "POINT":
            source_intensity = nodes[identity].get("light", {}).get("intensity")
            if source_intensity is None:
                raise ValueError(f"Missing source light intensity for {identity}")
            obj.data.energy = source_intensity * override["point_intensity_multiplier"] * calibration.get("point_watts_per_source_intensity", 120)
            obj.data.shadow_soft_size = calibration["point_soft_size_m"]
    world = bpy.data.worlds.new("refined.daylight.world")
    world.use_nodes = True
    tree = world.node_tree
    tree.nodes.clear()
    tex = tree.nodes.new('ShaderNodeTexEnvironment'); tex.name = "refined.daylight.environment"; tex.image = environment
    bg = tree.nodes.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = config["environment"]["strength"]
    out = tree.nodes.new('ShaderNodeOutputWorld')
    tree.links.new(tex.outputs['Color'], bg.inputs['Color']); tree.links.new(bg.outputs['Background'], out.inputs['Surface'])
    bpy.context.scene.world = world
    bpy.context.scene.render.engine = 'CYCLES'
    bpy.context.scene.cycles.samples = 64
    bpy.context.scene.cycles.use_denoising = True
    bpy.context.scene.view_settings.view_transform = 'AgX'
    bpy.context.scene.view_settings.exposure = math.log2(config["renderer"]["exposure"])
    bpy.context.view_layer.update()
    actual_direction = (sun.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    if actual_direction.dot(direction.normalized()) < 1-1e-6:
        raise ValueError('Sun direction does not match the preserved source target')


def export_refined(report, output_dir='build/refinement', asset_prefix='refined'):
    current_config = json.loads((REPO/'config/refined-lighting.json').read_text())
    if current_config != report['lighting']['config']:
        raise ValueError('Lighting config differs from the saved authoring recipe; refine lighting before exporting')
    plan_images = {r["refined_from_image_id"]: r for r in report["albedo"]["plan"]["images"]}
    assignments = [(node, node.image) for node in image_nodes()]
    originals = sorted({image for _, image in assignments}, key=lambda image: image.name)
    enable_all(); bpy.context.scene.frame_set(30)
    exports = []
    for tier, detail_size in (("mobile", 256), ("desktop", 1024)):
        directory = REPO / output_dir / 'textures' / tier
        directory.mkdir(parents=True, exist_ok=True)
        derived, records = {}, []
        try:
            for serial, original in enumerate(originals):
                if original.get('detail_role'):
                    size = original['detail_'+tier+'_size']
                elif original.get("refinement_kind") == "albedo":
                    size = max(plan_images[original["refined_from_image_id"]][tier+"_size"])
                else:
                    size = detail_size if original.get("pbr_profile") else 512
                derived[original], record = derivative_image(original, tier, size, directory, serial)
                records.append(record)
            for node, original in assignments: node.image = derived[original]
            target = REPO / f"build/verify/{asset_prefix}-{tier}.glb"
            with compact_delivery_metadata():
                bpy.ops.export_scene.gltf(filepath=str(target), export_format='GLB', export_extras=True,
                    export_yup=True, export_apply=False, export_cameras=True, export_lights=True,
                    use_visible=False, use_renderable=False, export_animations=True,
                    export_animation_mode='ACTIONS', export_merge_animation='ACTION',
                    export_current_frame=True, export_force_sampling=True, export_frame_range=False,
                    export_image_format='AUTO', export_tangents=False)
            exports.append({"tier": tier, "path": target.relative_to(REPO).as_posix(), "bytes": target.stat().st_size,
                            "sha256": hashlib.sha256(target.read_bytes()).hexdigest(), "textures": records})
        finally:
            for node, original in assignments: node.image = original
            for image in derived.values(): bpy.data.images.remove(image)
    source = REPO / report["environment"]["web_path"]
    shutil.copy2(source, REPO / "build/verify/daylight-environment.hdr")
    shutil.copy2(REPO / "config/refined-lighting.json", REPO / "build/verify/refined-lighting.json")
    write_json(REPO / output_dir / 'delivery-report.json', {"schema_version": 1, "exports": exports,
               "environment": report["environment"], "lighting": report["lighting"]["config"]})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export-only', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if bpy.app.version[:2] != (5, 3) or not bpy.context.scene.get('material_upgrade_version'):
        raise ValueError('Blender 5.3 and verified first PBR source required')
    manifest = json.loads((REPO/'build/extract/manifest.json').read_text())
    if args.export_only:
        report = json.loads(bpy.data.texts['scene.refinement.json'].as_string())
    else:
        if bpy.data.texts.get('scene.refinement.json'):
            raise ValueError('Already refined; export it without reapplying or supply the prior verified source')
        from check_material_scene import check as check_previous
        from check_refined_scene import capture_fixed_state, capture_lighting_state
        # Upgrade legacy parent-only visibility to effective descendant masks
        # in memory before checking the otherwise unchanged first-pass source.
        configure_layers(manifest)
        previous = check_previous(manifest)
        if not previous['passed']: raise RuntimeError(previous['errors'])
        configure_layers(manifest)
        plan = build_albedo_refinement_plan(manifest, json.loads(bpy.data.texts['scene.organization.json'].as_string()))
        fixed = capture_fixed_state()
        before = capture_lighting_state()
        config = json.loads((REPO/'config/refined-lighting.json').read_text())
        albedo = apply_albedo(plan, manifest)
        environment, environment_record = generate_sky(config, REPO)
        apply_lighting(config, manifest, environment)
        configure_layers(manifest)
        report = {'schema_version': 1, 'source_sha256': manifest['source_sha256'], 'fixed_state': fixed,
                  'albedo': albedo, 'environment': environment_record,
                  'lighting': {'before': before, 'expected': capture_lighting_state(), 'config': config,
                               'allowed_transform_ids': [config['light_overrides']['sun_source_id']]}}
        embed('scene.refinement.json', report)
        bpy.context.scene['refinement_version'] = 1
        output = REPO/'build/refinement/house-refined.blend'
        output.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)
    write_json(REPO/'build/refinement/refinement-report.json', report)
    previous_upgrade = json.loads(bpy.data.texts['scene.material-upgrade.json'].as_string())
    write_json(REPO/'build/materials/upgrade-report.json', previous_upgrade)
    write_json(REPO/'build/materials/upgrade-plan.json', previous_upgrade['plan'])
    export_refined(report)


if __name__ == '__main__':
    main()
