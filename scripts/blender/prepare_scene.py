"""Organize a verified baseline, generate hidden helpers, and rig source doors.

Writes a candidate under build/organize; publication to the production .blend is
handled only after saved-file, exported-animation, and visual checks succeed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "core"), str(Path(__file__).parent)]
from walkthrough import naming, units
from walkthrough.helpers import collision_specs, room_specs
from walkthrough.organization import build_organization
from walkthrough.doors import build_door_inventory, door_overrides
from import_original import json_property, validate
from check_saved_baseline import check_embedded_manifest, check_packed_images


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def embed(name, value):
    text = bpy.data.texts.get(name) or bpy.data.texts.new(name)
    text.clear()
    text.write(json.dumps(value, indent=2))


def layer_tree(root):
    yield root
    for child in root.children:
        yield from layer_tree(child)


def layer_tree_with_masks(root, inherited_mask=7):
    """Carry style exclusions through every nested collection explicitly.

    Blender 5.3 may include a child whose exclude flag is cleared even while its
    parent remains excluded. Every descendant must therefore receive the
    intersection of its own mask and all ancestor masks.
    """
    effective_mask = inherited_mask & int(root.collection.get("active_style_mask", 7))
    yield root, effective_mask
    for child in root.children:
        yield from layer_tree_with_masks(child, effective_mask)


def enable_all():
    for layer in bpy.context.scene.view_layers:
        for item in layer_tree(layer.layer_collection):
            item.exclude = False
    bpy.context.view_layer.update()


def collection_path(path):
    parent = bpy.context.scene.collection
    for name in path.split("/"):
        item = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        if item.name not in parent.children:
            parent.children.link(item)
        if parent != bpy.context.scene.collection and item.name in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.unlink(item)
        parent = item
    return parent


def place(obj, path):
    target = collection_path(path)
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    target.objects.link(obj)


def source_objects():
    objects = {}
    for obj in bpy.context.scene.objects:
        if obj.get("source_id"):
            if obj["source_id"] in objects:
                raise ValueError(f"Duplicate source ID {obj['source_id']}")
            objects[obj["source_id"]] = obj
    return objects


def data_fingerprints(objects):
    """Prove organization never edits local mesh data, UVs, or material graphs."""
    def digest(value):
        return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    meshes = {}
    for source_id, obj in objects.items():
        if obj.type != "MESH":
            continue
        mesh = obj.data
        payload = {"vertices": [list(v.co) for v in mesh.vertices],
                   "polygons": [(list(p.vertices), p.material_index, p.use_smooth) for p in mesh.polygons],
                   "uvs": {uv.name: [list(v.uv) for v in uv.data] for uv in mesh.uv_layers},
                   "materials": [m.get("source_id", "") if m else None for m in mesh.materials]}
        meshes[source_id] = digest(payload)
    materials = {}
    for mat in bpy.data.materials:
        if not mat.get("source_id"):
            continue
        nodes = []
        if mat.node_tree:
            for node in mat.node_tree.nodes:
                inputs = {}
                for socket in node.inputs:
                    value = getattr(socket, "default_value", None)
                    if hasattr(value, "__iter__") and not isinstance(value, str):
                        value = list(value)
                    if isinstance(value, (int, float, str, bool, list)) or value is None:
                        inputs[socket.identifier] = value
                nodes.append({"name": node.name, "type": node.bl_idname, "inputs": inputs,
                              "image": node.image.name if getattr(node, "image", None) else None,
                              "extension": getattr(node, "extension", None),
                              "interpolation": getattr(node, "interpolation", None)})
        links = sorted((l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier)
                       for l in mat.node_tree.links) if mat.node_tree else []
        materials[mat["source_id"]] = digest({"nodes": nodes, "links": links,
                                             "diffuse": list(mat.diffuse_color),
                                             "metallic": mat.metallic, "roughness": mat.roughness})
    return {"meshes": meshes, "materials": materials}


def helper_properties(obj, kind, mask=7):
    obj["helper_kind"] = kind
    obj["semantic_name"] = obj.name
    obj["viewer_hidden"] = True
    obj["active_style_mask"] = mask
    obj.hide_render = True
    obj.display_type = "WIRE"
    obj.show_in_front = True


def make_mesh(spec, kind, path):
    data = bpy.data.meshes.new(spec["name"])
    data.from_pydata(spec["vertices"], [], spec["faces"])
    data.update()
    obj = bpy.data.objects.new(spec["name"], data)
    collection_path(path).objects.link(obj)
    helper_properties(obj, kind, spec["active_style_mask"])
    json_property(obj, "source_bounds_json", spec["source_bounds"])
    return obj


def make_helpers(manifest):
    rooms = room_specs(manifest)
    for spec in rooms:
        obj = make_mesh(spec, "room", "rooms/rooms.footprints")
        obj["room_id"] = spec["room_id"]
        obj["label"] = spec["label"]
        json_property(obj, "footprints_html_json", spec["footprints"])
        obj["metadata_correction"] = "include previously unlabeled hall segment" if spec["room_id"] == "hall" else ""
    for spec in collision_specs(manifest):
        mask = spec["active_style_mask"]
        path = f"collision/collision.mask_{mask}"
        collection_path(path)["active_style_mask"] = mask
        obj = make_mesh(spec, "collision", path)
        for key in ("source_collision_index", "visibility_group_source_id", "display_height_ft"):
            obj[key] = spec[key]
        obj["collision_semantics"] = "horizontal_aabb_2d"
        obj["vertical_extent_is_display_only"] = True
    scene = bpy.context.scene
    for spec in rooms:
        name = "cam." + spec["room_id"]
        obj = bpy.data.objects.get(name)
        if obj is None:
            data = bpy.data.cameras.new(name)
            obj = bpy.data.objects.new(name, data)
            collection_path("cameras").objects.link(obj)
            a, b, c, d = spec["source_bounds"]
            # Navigation aids only; room-center positions never alter scene content.
            obj.location = units.html_to_blender(((a+b)/2, manifest["runtime"]["camera"]["eye"], (c+d)/2))
            target = Vector(units.html_to_blender(((a+b)/2, manifest["runtime"]["camera"]["eye"], d)))
            obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()
        obj.data.lens_unit = "FOV"
        obj.data.angle = math.radians(manifest["runtime"]["camera"]["fov"])
        obj.data.clip_start = units.ft_to_m(manifest["runtime"]["camera"]["near"])
        obj.data.clip_end = units.ft_to_m(manifest["runtime"]["camera"]["far"])
        obj["room_id"] = spec["room_id"]
        helper_properties(obj, "camera")
    spawn = bpy.data.objects.new("spawn.default", None)
    collection_path("cameras").objects.link(spawn)
    helper_properties(spawn, "spawn")
    original = manifest["runtime"]["camera"]["spawn"]
    spawn.location = units.html_to_blender((original["x"], manifest["runtime"]["camera"]["eye"], original["z"]))
    spawn.rotation_euler = bpy.data.objects["cam.covered_porch"].rotation_euler.copy()
    json_property(spawn, "source_spawn_json", original)
    spawn["eye_height_ft"] = manifest["runtime"]["camera"]["eye"]
    spawn["collision_radius_ft"] = manifest["runtime"]["camera"]["collision_radius"]
    scene.camera = bpy.data.objects["cam.covered_porch"]


def apply_organization(manifest, objects, organization):
    for record in organization["nodes"]:
        obj = objects[record["source_id"]]
        obj.name = record["name"]
        obj["semantic_name"] = obj.name
        obj["room_id"] = record.get("room_id") or ""
        obj["semantic_category"] = record["category"]
        json_property(obj, "source_organization_json", record)
        place(obj, record["collection_path"])
    for record in organization["materials"]:
        for mat in bpy.data.materials:
            if mat.get("source_id") == record["source_id"]:
                mat.name = record["name"]
                mat["semantic_name"] = mat.name
                json_property(mat, "source_organization_json", record)
    for style in manifest["styles"]:
        collection_path("style." + style["id"])["active_style_mask"] = 1 << style["index"]
    collection_path("structure/structure.kitchen_wall_a")["active_style_mask"] = 1
    embed("scene.organization.json", organization)


def configure_layers(manifest):
    scene = bpy.context.scene
    for style in manifest["styles"]:
        layer = scene.view_layers["style." + style["id"]]
        for item, mask in layer_tree_with_masks(layer.layer_collection):
            item.exclude = not bool(mask & (1 << style["index"]))
        layer.use = style["index"] == 0
        for obj in scene.objects:
            if obj.get("viewer_hidden") and obj.name in layer.objects:
                obj.hide_set(True, view_layer=layer)
    scene.frame_set(30)


def geometry_report(manifest, objects, parent_overrides=None):
    scale = units.FT_TO_M
    correction = Matrix(((0, -scale, 0, 0), (scale, 0, 0, 0), (0, 0, scale, 0), (0, 0, 0, 1)))
    frame = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    return validate(manifest, objects, correction, frame, parent_overrides)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default="build/extract/manifest.json")
    parser.add_argument("--provenance", default="build/organize/provenance.json")
    parser.add_argument("--output", default="build/organize/house-organized.blend")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if bpy.app.version[:2] != (5, 3):
        raise RuntimeError("Blender 5.3 required")
    if bpy.context.scene.get("scene_prepared"):
        raise RuntimeError("Input is already prepared; use a newly reproduced baseline to avoid overwriting authored work")
    manifest_bytes = (REPO / args.manifest).read_bytes()
    manifest = json.loads(manifest_bytes)
    provenance = json.loads((REPO / args.provenance).read_text(encoding="utf-8"))
    if provenance.get("extraction_manifest_sha256") != hashlib.sha256(manifest_bytes).hexdigest():
        raise RuntimeError("Semantic provenance does not match the current extraction manifest")
    source_hash = hashlib.sha256((REPO / "reference/original-walkthrough/index.html").read_bytes()).hexdigest()
    if source_hash != manifest["source_sha256"] or bpy.context.scene.get("source_html_sha256") != source_hash:
        raise RuntimeError("Source provenance mismatch")
    enable_all()
    objects = source_objects()
    original = geometry_report(manifest, objects)
    if not original["passed"]:
        raise RuntimeError(f"Input baseline verification failed: {original['errors'][:8]}")
    before = data_fingerprints(objects)
    organization = build_organization(manifest, provenance, door_overrides(build_door_inventory(manifest)))
    apply_organization(manifest, objects, organization)
    make_helpers(manifest)
    from door_rigs import rig_doors
    doors = rig_doors(manifest, objects)
    # Explicit contract supplied by the rig module; no other hierarchy changes allowed.
    parent_overrides = {part["source_id"]: door["pivot_name"]
                        for door in doors["doors"] for part in door["components"]}
    doors["parent_overrides"] = parent_overrides
    for obj in objects.values():
        obj["semantic_name"] = obj.name
    bpy.context.scene.frame_set(30)
    bpy.context.view_layer.update()
    after = data_fingerprints(objects)
    if before != after:
        raise RuntimeError("Source local mesh/UV/material data changed during preparation")
    report = geometry_report(manifest, objects, parent_overrides)
    report["data_fingerprints_unchanged"] = True
    report["parent_overrides"] = parent_overrides
    errors = report["errors"]
    report["images"] = check_packed_images(manifest, errors)
    report["embedded_manifest"] = check_embedded_manifest(manifest, errors)
    report["passed"] = not errors
    write_json(REPO / "build/verify/prepared-report.json", report)
    write_json(REPO / "build/verify/doors-report.json", doors)
    write_json(REPO / "build/organize/organization.json", organization)
    if not report["passed"]:
        raise RuntimeError(f"Prepared scene verification failed: {errors[:10]}")
    embed("scene.data-fingerprints.json", before)
    embed("scene.doors.json", doors)
    scene = bpy.context.scene
    scene["scene_prepared"] = True
    scene["prepared_geometry_verified"] = True
    scene["prepared_schema_version"] = 1
    scene["source_collision_semantics"] = "horizontal_aabb_2d"
    print("Exporting organized source and door clips...", flush=True)
    bpy.ops.export_scene.gltf(filepath=str(REPO / "build/verify/roundtrip.glb"), export_format="GLB",
                              export_extras=True, export_yup=True, export_apply=False,
                              export_cameras=True, export_lights=True, use_visible=False,
                              use_renderable=False, export_animations=True, export_animation_mode="ACTIONS",
                              export_merge_animation="ACTION", export_current_frame=True,
                              export_force_sampling=True, export_frame_range=False)
    configure_layers(manifest)
    output = (REPO / args.output).resolve()
    if not output.is_relative_to(REPO / "build"):
        raise ValueError("Candidate must stay in build/ until all checks pass")
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)
    print(json.dumps({"passed": True, "candidate": str(output), "source_meshes": report["meshes_checked"],
                      "max_bounds_error_m": report["max_bounds_error_m"], "doors": len(doors["doors"])}), flush=True)


if __name__ == "__main__":
    main()
