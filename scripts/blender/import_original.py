"""Import the untouched extracted baseline into Blender 5.3 and verify every mesh.

Run through scripts/build/rebuild_baseline.py. Writes source/blender/house.blend
and build/verify/{blender-report.json,roundtrip.glb}. No detailing, cleanup,
decimation, welding, or material upgrades are performed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "core"))

from walkthrough import naming, units
from walkthrough.validation import (
    BASELINE_TOLERANCE_M,
    bounds_from_points,
    compare_bounds,
    compare_inventory,
    compare_point_sets,
    compare_triangle_meshes,
    expected_blender_points,
)


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default="build/extract/manifest.json")
    parser.add_argument("--input", default="build/extract/original.glb")
    parser.add_argument("--output", default="source/blender/house.blend")
    parser.add_argument("--report", default="build/verify/blender-report.json")
    parser.add_argument("--roundtrip", default="build/verify/roundtrip.glb")
    parser.add_argument("--overwrite", action="store_true", help="Replace the generated baseline .blend, never use on authored work.")
    return parser.parse_args(argv)


def repo_path(value):
    path = Path(value)
    return path.resolve() if path.is_absolute() else (REPO / path).resolve()


def matrix_from_column_major(values):
    return Matrix([[values[c * 4 + r] for c in range(4)] for r in range(4)])


def json_property(block, key, value):
    block[key] = json.dumps(value, separators=(",", ":"), ensure_ascii=True)


def collection(name):
    item = bpy.data.collections.get(name)
    if item is None:
        item = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(item)
    return item


def make_empty(node, world):
    obj = bpy.data.objects.new(node["source_id"], None)
    bpy.context.scene.collection.objects.link(obj)
    obj.matrix_world = world
    obj.empty_display_size = 0.08
    obj["source_id"] = node["source_id"]
    obj["source_metadata_only"] = True
    return obj


def organize(obj, node):
    style = node.get("style_id")
    if style:
        target = "style." + style
    elif node.get("wall_a_member"):
        target = "structure.kitchen_wall_a"
    elif node.get("roof_member"):
        target = "roof"
    elif node.get("type") == "Sprite":
        target = "rooms"
    elif obj.type in {"LIGHT", "CAMERA"} or node.get("type", "").endswith("Light"):
        target = "cameras" if obj.type == "CAMERA" else "fixtures"
    else:
        # Source IDs intentionally remain provisional until semantic organization.
        target = "structure"
    destination = collection(target)
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    destination.objects.link(obj)


def preserve_material_metadata(manifest, extraction_dir):
    """Pack original auxiliary images and metadata, including unsupported bump maps.

    Imported PBR nodes are not replaced. Bump maps are retained as original source
    data; baking them to glTF-compatible normals belongs to the later bake stage.
    """
    material_records = {m["source_id"]: m for m in manifest.get("materials", [])}
    for material in bpy.data.materials:
        source_id = material.get("source_id") or material.name.split(".001")[0]
        record = material_records.get(source_id)
        if record:
            material["source_id"] = source_id
            json_property(material, "source_material", record)
    for record in manifest.get("images", []):
        relative = record.get("path") or record.get("file")
        if not relative:
            continue
        path = (extraction_dir / relative).resolve()
        if not path.is_relative_to(extraction_dir.resolve()):
            raise ValueError(f"Image path escapes extraction directory: {relative}")
        if not path.is_file():
            raise FileNotFoundError(f"Captured source image is missing: {relative}")
        if record.get("sha256") and hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
            raise ValueError(f"Captured source image hash mismatch: {relative}")
        image = bpy.data.images.load(str(path), check_existing=True)
        image.use_fake_user = True
        image["source_image_id"] = record.get("source_id", record.get("id", relative))
        image.pack()
    for image in bpy.data.images:
        if image.source == "FILE" and image.has_data and not image.packed_file:
            image.pack()


def validate(manifest, objects, correction, importer_frame, parent_overrides=None):
    nodes = manifest["nodes"]
    parent_overrides = parent_overrides or {}
    errors = []
    original_parents = {node["source_id"]: node.get("parent_id") for node in nodes}
    imported_inventory = []
    for source_id, obj in objects.items():
        parent_id = obj.parent.get("source_id") if obj.parent else None
        if source_id in parent_overrides:
            expected_parent = parent_overrides[source_id]
            if obj.parent is None or obj.parent.name != expected_parent:
                errors.append(f"{source_id}: rig parent differs from approved {expected_parent}")
            if obj.get("source_parent_id", "") != (original_parents.get(source_id) or ""):
                errors.append(f"{source_id}: original parent provenance changed")
            parent_id = original_parents.get(source_id)
        imported_inventory.append({"source_id": source_id, "parent_id": parent_id})
    errors.extend(compare_inventory(nodes, imported_inventory))
    details = []
    max_bound_error = 0.0
    total_triangles = 0
    for node in nodes:
        source_id = node["source_id"]
        obj = objects.get(source_id)
        if not obj:
            continue
        errors.extend(f"{source_id}: {problem}" for problem in naming.validate_name(obj.name))
        expected_matrix = correction @ importer_frame @ matrix_from_column_major(node["matrix_world"]) @ importer_frame.inverted()
        if node.get("type", "").endswith("Light"):
            # glTF light import has a light-type basis adjustment; preserve source
            # orientation/target metadata and check source location separately.
            matrix_error = (expected_matrix.translation - obj.matrix_world.translation).length
        else:
            matrix_error = max(abs(expected_matrix[r][c] - obj.matrix_world[r][c]) for r in range(4) for c in range(4))
        if matrix_error > BASELINE_TOLERANCE_M:
            errors.append(f"{source_id}: world transform differs by {matrix_error:g}")
        if not node.get("geometry"):
            continue
        if obj.type != "MESH":
            errors.append(f"{source_id}: expected a mesh, found {obj.type}")
            continue
        actual = [tuple(obj.matrix_world @ vertex.co) for vertex in obj.data.vertices]
        expected = expected_blender_points(node)
        expected_bounds = bounds_from_points(expected)
        actual_bounds = bounds_from_points(actual)
        problems = compare_bounds(expected_bounds, actual_bounds)
        problems += compare_point_sets(expected, actual)
        obj.data.calc_loop_triangles()
        triangle_count = len(obj.data.loop_triangles)
        geo = node["geometry"]
        indices = geo.get("indices")
        problems += compare_triangle_meshes(expected, indices or None, actual,
                                             [tuple(tri.vertices) for tri in obj.data.loop_triangles])
        expected_triangles = geo.get("triangle_count", len(indices) // 3 if indices else len(geo["positions"]) // 9)
        if triangle_count != expected_triangles:
            problems.append(f"triangles changed: {expected_triangles} -> {triangle_count}")
        total_triangles += triangle_count
        # Bounds representations are normalized here for the compact report.
        def flatten(bounds):
            return list(bounds["min"]) + list(bounds["max"]) if isinstance(bounds, dict) else list(bounds[0]) + list(bounds[1])
        bound_error = max(abs(a - b) for a, b in zip(flatten(expected_bounds), flatten(actual_bounds)))
        max_bound_error = max(max_bound_error, bound_error)
        errors.extend(f"{source_id}: {problem}" for problem in problems)
        details.append({"source_id": source_id, "style_id": node.get("style_id"),
                        "triangles": triangle_count, "source_vertices": len(expected),
                        "imported_vertices": len(actual), "max_bounds_error_m": bound_error,
                        "passed": not problems})
        if len(details) % 300 == 0:
            print(f"Validated {len(details)} meshes", flush=True)
    return {
        "schema_version": 1,
        "passed": not errors,
        "blender_version": bpy.app.version_string,
        "source_sha256": manifest.get("source_sha256"),
        "tolerance_m": BASELINE_TOLERANCE_M,
        "source_nodes": len(nodes),
        "imported_source_nodes": len(objects),
        "meshes_checked": len(details),
        "triangles_checked": total_triangles,
        "max_bounds_error_m": max_bound_error,
        "style_mesh_counts": dict(Counter(d["style_id"] or "shared" for d in details)),
        "checks": ["source ID inventory", "parent hierarchy", "world transforms (light positions only)", "unique world vertex positions",
                   "world bounds", "triangle counts/connectivity/winding", "provisional source naming"],
        "limitations": ["Material/UV/render appearance checked separately in the verification viewer.",
                        "Sprites and unsupported ambient/hemisphere lights retained as metadata empties.",
                        "A deterministic source realization does not reproduce random details of an earlier live session."],
        "errors": errors,
        "meshes": details,
    }


def add_inspection_camera(manifest):
    data = bpy.data.cameras.new("cam.covered_porch")
    data.lens_unit = "FOV"
    data.angle = math.radians(72)
    data.clip_start = units.ft_to_m(0.4)
    data.clip_end = units.ft_to_m(500)
    obj = bpy.data.objects.new("cam.covered_porch", data)
    collection("cameras").objects.link(obj)
    obj.location = units.html_to_blender((16.5, 5.4, -6.5))
    target = Vector(units.html_to_blender((16.5, 5.4, 0)))
    obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()
    obj["verification_helper"] = True
    bpy.context.scene.camera = obj
    return obj


def create_style_view_layers(manifest):
    """Keep all source layouts accessible through Blender's View Layer selector."""
    scene = bpy.context.scene
    original_layer = scene.view_layers[0]
    original_layer.name = "style." + manifest["styles"][0]["id"]
    for style in manifest["styles"]:
        name = "style." + style["id"]
        layer = scene.view_layers.get(name) or scene.view_layers.new(name)
        for child in layer.layer_collection.children:
            if child.name.startswith("style."):
                child.exclude = child.name != name
            elif child.name == "structure.kitchen_wall_a":
                child.exclude = style["index"] != 0
        layer.use = style["index"] == 0
    if bpy.context.window:
        bpy.context.window.view_layer = original_layer


def main():
    args = parse_args()
    if bpy.app.version[:2] != (5, 3):
        raise RuntimeError(f"Blender 5.3 required, found {bpy.app.version_string}")
    output = repo_path(args.output)
    if output.exists() and not args.overwrite:
        raise FileExistsError(f"Refusing to overwrite {output}; use --overwrite only for a generated baseline.")
    manifest_path = repo_path(args.manifest)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["schema_version"] != 1 or manifest["frame"] != "html_feet":
        raise ValueError("Expected extraction schema 1 in html_feet")
    source_path = REPO / "reference" / "original-walkthrough" / "index.html"
    if hashlib.sha256(source_path.read_bytes()).hexdigest() != manifest["source_sha256"]:
        raise ValueError("Extraction does not match the preserved HTML; regenerate it first.")
    input_path = repo_path(args.input)
    if hashlib.sha256(input_path.read_bytes()).hexdigest() != manifest["artifacts"]["glb_sha256"]:
        raise ValueError("Extraction GLB hash does not match its manifest.")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "IMPERIAL"
    scene.unit_settings.length_unit = "FEET"
    scene.unit_settings.scale_length = 1.0
    scene.render.fps = 30
    scene.frame_set(0)
    bpy.ops.import_scene.gltf(filepath=str(input_path), merge_vertices=False,
                              import_scene_as_collection=False)
    # Importer F maps original Y-up (x,y,z) to Blender (x,-z,y).
    # A = scale * Rz(+90deg) then yields project ENU (z,x,y) meters.
    scale = units.FT_TO_M
    correction = Matrix(((0, -scale, 0, 0), (scale, 0, 0, 0),
                         (0, 0, scale, 0), (0, 0, 0, 1)))
    importer_frame = Matrix(((1, 0, 0, 0), (0, 0, -1, 0),
                             (0, 1, 0, 0), (0, 0, 0, 1)))
    for obj in list(scene.objects):
        if obj.parent is None:
            obj.matrix_world = correction @ obj.matrix_world
    bpy.context.view_layer.update()
    objects = {}
    for obj in scene.objects:
        source_id = obj.get("source_id") or (obj.name if obj.name.startswith("source.") else None)
        if source_id:
            if source_id in objects:
                raise RuntimeError(f"Duplicate imported source ID: {source_id}")
            obj["source_id"] = source_id
            objects[source_id] = obj
        elif obj.type == "MESH":
            raise RuntimeError(f"Imported mesh has no source ID: {obj.name}")
    missing_meshes = [n["source_id"] for n in manifest["nodes"] if n.get("geometry") and n["source_id"] not in objects]
    if missing_meshes:
        raise RuntimeError(f"glTF import dropped {len(missing_meshes)} meshes: {missing_meshes[:10]}")
    for node in manifest["nodes"]:
        if node["source_id"] not in objects:
            original_world = matrix_from_column_major(node["matrix_world"])
            world = correction @ importer_frame @ original_world @ importer_frame.inverted()
            objects[node["source_id"]] = make_empty(node, world)
    # Restore nodes that stock glTF cannot represent without moving imported meshes.
    for node in manifest["nodes"]:
        obj = objects[node["source_id"]]
        parent = objects.get(node.get("parent_id"))
        if obj.parent != parent:
            world = obj.matrix_world.copy()
            obj.parent = parent
            obj.matrix_world = world
        obj.name = node["source_id"]
        obj["source_type"] = node["type"]
        if obj.type == "EMPTY" and node["type"] in {"Sprite", "AmbientLight", "HemisphereLight"}:
            obj["source_metadata_only"] = True
        obj["source_parent_id"] = node.get("parent_id") or ""
        obj["source_style_id"] = node.get("style_id") or ""
        obj["source_roof_member"] = bool(node.get("roof_member"))
        obj["source_wall_a_member"] = bool(node.get("wall_a_member"))
        obj["source_visible"] = bool(node.get("visible", True))
        obj["source_cast_shadow"] = bool(node.get("cast_shadow", False))
        obj["source_receive_shadow"] = bool(node.get("receive_shadow", False))
        json_property(obj, "source_matrix_world", node["matrix_world"])
        organize(obj, node)
    for name in ("structure", "roof", "doors", "fixtures", "site", "rooms", "collision", "cameras", "_work"):
        collection(name)
    for style in manifest["styles"]:
        collection("style." + style["id"])
    bpy.context.view_layer.update()
    print(f"Validating {len(objects)} source nodes...", flush=True)
    report = validate(manifest, objects, correction, importer_frame)
    report_path = repo_path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if not report["passed"]:
        raise RuntimeError(f"Baseline parity failed: {report['errors'][:20]}; see {report_path}")
    print("Packing original source images and material metadata...", flush=True)
    preserve_material_metadata(manifest, manifest_path.parent)
    print("Embedding source manifest metadata...", flush=True)
    # Mesh arrays already live in Blender's mesh datablocks. Retain all runtime,
    # provenance and material metadata without a redundant 33 MB single text line.
    embedded_manifest = dict(manifest)
    embedded_manifest["nodes"] = []
    for node in manifest["nodes"]:
        record = dict(node)
        if node.get("geometry"):
            record["geometry"] = {"vertex_count": len(node["geometry"]["positions"]) // 3,
                                  "triangle_count": node["geometry"]["triangle_count"],
                                  "arrays_stored_in": "Blender mesh datablock; full original arrays in generated extraction manifest"}
        embedded_manifest["nodes"].append(record)
    text = bpy.data.texts.new("source.manifest.json")
    text.write(json.dumps(embedded_manifest, indent=2))
    scene["source_html_sha256"] = manifest.get("source_sha256", "")
    scene["baseline_generated"] = True
    scene["baseline_geometry_verified"] = True
    scene["baseline_tolerance_m"] = BASELINE_TOLERANCE_M
    scene["active_style"] = "oxblood_olive"
    scene["reference_authority"] = "reference/original-walkthrough/index.html"
    roundtrip = repo_path(args.roundtrip)
    roundtrip.parent.mkdir(parents=True, exist_ok=True)
    print("Exporting Blender verification GLB...", flush=True)
    bpy.ops.export_scene.gltf(filepath=str(roundtrip), export_format="GLB", export_extras=True,
                              export_yup=True, export_apply=False, export_animations=False,
                              export_cameras=False, export_lights=True, use_visible=False,
                              use_renderable=False)
    add_inspection_camera(manifest)
    create_style_view_layers(manifest)
    for obj in objects.values():
        if obj.get("source_metadata_only"):
            obj.hide_render = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)
    print(json.dumps({"passed": True, "blend": str(output), "roundtrip": str(roundtrip),
                      "nodes": len(objects), "meshes": report["meshes_checked"],
                      "triangles": report["triangles_checked"],
                      "max_bounds_error_m": report["max_bounds_error_m"]}), flush=True)


if __name__ == "__main__":
    main()
