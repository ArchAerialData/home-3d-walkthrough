"""Verify a reopened baseline .blend; write only build/verify/saved-blend-report.json.

Run with Blender 5.3 --background source/blender/house.blend --python-exit-code 1
--python scripts/blender/check_saved_baseline.py. Never saves or edits the .blend.
The extraction manifest supplies all expected counts, IDs and variant states.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "core"))

from walkthrough import units
from walkthrough.validation import BASELINE_TOLERANCE_M, compare_inventory


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default="build/extract/manifest.json")
    parser.add_argument("--report", default="build/verify/saved-blend-report.json")
    return parser.parse_args(argv)


def repo_path(value):
    path = Path(value)
    return path.resolve() if path.is_absolute() else (REPO / path).resolve()


def triangle_count(geometry):
    indices = geometry.get("indices")
    # The capture schema uses [] for non-indexed geometry.
    return len(indices) // 3 if indices else len(geometry["positions"]) // 9


def check_embedded_manifest(manifest, errors):
    text = bpy.data.texts.get("source.manifest.json")
    if text is None:
        errors.append("embedded source.manifest.json is missing")
        return {"present": False}
    try:
        embedded = json.loads(text.as_string())
    except (ValueError, TypeError) as error:
        errors.append(f"embedded source manifest is invalid JSON: {error}")
        return {"present": True, "valid_json": False}
    for key, expected in manifest.items():
        if key != "nodes" and embedded.get(key) != expected:
            errors.append(f"embedded manifest field differs: {key}")
    captured = embedded.get("nodes", [])
    errors.extend(f"embedded manifest: {problem}" for problem in compare_inventory(manifest["nodes"], captured))
    records = {node["source_id"]: node for node in captured if node.get("source_id")}
    for node in manifest["nodes"]:
        source_id = node["source_id"]
        stored = records.get(source_id)
        if stored is None:
            continue
        for key, expected in node.items():
            if key != "geometry" and stored.get(key) != expected:
                errors.append(f"embedded node {source_id}: field differs: {key}")
        geometry = node.get("geometry")
        if geometry:
            summary = stored.get("geometry") or {}
            if summary.get("vertex_count") != len(geometry["positions"]) // 3:
                errors.append(f"embedded node {source_id}: source vertex count differs")
            if summary.get("triangle_count") != triangle_count(geometry):
                errors.append(f"embedded node {source_id}: source triangle count differs")
            if not summary.get("arrays_stored_in"):
                errors.append(f"embedded node {source_id}: geometry storage reference missing")
        elif stored.get("geometry") != geometry:
            errors.append(f"embedded node {source_id}: unexpected geometry metadata")
    return {"present": True, "valid_json": True, "nodes": len(captured),
            "source_sha256": embedded.get("source_sha256")}


def check_packed_images(manifest, errors):
    expected = {}
    for record in manifest.get("images", []):
        relative = record.get("path") or record.get("file")
        source_id = record.get("source_id", record.get("id", relative))
        if source_id in expected:
            errors.append(f"source image ID appears twice in extraction manifest: {source_id}")
        expected[source_id] = record
    saved = {}
    for image in bpy.data.images:
        source_id = image.get("source_image_id")
        if source_id:
            saved.setdefault(source_id, []).append(image)
    for source_id in sorted(expected.keys() - saved.keys()):
        errors.append(f"source image missing from .blend: {source_id}")
    for source_id in sorted(saved.keys() - expected.keys()):
        errors.append(f"unexpected source image ID in .blend: {source_id}")
    packed = 0
    hashes_checked = 0
    for source_id, images in saved.items():
        if len(images) != 1:
            errors.append(f"source image ID {source_id} appears {len(images)} times in .blend")
        record = expected.get(source_id)
        for image in images:
            if image.packed_file is None:
                errors.append(f"source image is not packed: {source_id}")
                continue
            packed += 1
            if record and record.get("sha256"):
                packed_hash = hashlib.sha256(bytes(image.packed_file.data)).hexdigest()
                hashes_checked += 1
                if packed_hash != record["sha256"]:
                    errors.append(f"packed source image hash differs: {source_id}")
            if record and tuple(image.size) != (record["width"], record["height"]):
                errors.append(f"packed source image dimensions differ: {source_id}")
    return {"expected_source_images": len(expected), "saved_source_image_ids": len(saved),
            "packed_source_images": packed, "packed_hashes_checked": hashes_checked}


def check_style_layers(manifest, errors):
    scene = bpy.context.scene
    expected_names = {"style." + style["id"] for style in manifest["styles"]}
    actual_names = {layer.name for layer in scene.view_layers}
    if expected_names != actual_names:
        errors.append(f"view layer names differ: expected {sorted(expected_names)}, got {sorted(actual_names)}")
    summaries = []

    def walk(layer_collection):
        yield layer_collection
        for child in layer_collection.children:
            yield from walk(child)

    for style in manifest["styles"]:
        name = "style." + style["id"]
        layer = scene.view_layers.get(name)
        if layer is None:
            continue
        entries = list(walk(layer.layer_collection))
        names = Counter(item.name for item in entries)
        for required in expected_names | {"structure.kitchen_wall_a"}:
            if names[required] != 1:
                errors.append(f"{name}: expected one layer collection {required}, got {names[required]}")
        excluded = []
        for entry in entries:
            should_exclude = ((entry.name in expected_names and entry.name != name)
                              or (entry.name == "structure.kitchen_wall_a" and style["layout"] != 0))
            if entry.exclude != should_exclude:
                errors.append(f"{name}: collection {entry.name} exclusion is {entry.exclude}, expected {should_exclude}")
            if entry.exclude:
                excluded.append(entry.name)
            if entry.collection.hide_render or entry.collection.hide_viewport:
                errors.append(f"{name}: collection {entry.name} is globally hidden")
        if layer.use != (style["index"] == 0):
            errors.append(f"{name}: default render-layer enable state differs")
        summaries.append({"name": name, "excluded": sorted(excluded), "use": layer.use})
    return summaries


def check_geometry(manifest, objects):
    # Import the existing validation function without invoking the importer main.
    path = Path(__file__).with_name("import_original.py")
    spec = importlib.util.spec_from_file_location("baseline_import_validation", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    scale = units.FT_TO_M
    correction = Matrix(((0, -scale, 0, 0), (scale, 0, 0, 0),
                         (0, 0, scale, 0), (0, 0, 0, 1)))
    importer_frame = Matrix(((1, 0, 0, 0), (0, 0, -1, 0),
                             (0, 1, 0, 0), (0, 0, 0, 1)))
    # Excluded collections are not evaluated after reopening. Their saved local
    # transforms/parents are intact, but matrix_world may still be stale until
    # those objects enter a dependency graph. Check the saved exclusions first,
    # then temporarily include every collection for numerical validation only.
    # Restore the in-memory flags afterwards; this script never saves the file.
    def walk(layer_collection):
        yield layer_collection
        for child in layer_collection.children:
            yield from walk(child)

    saved_exclusions = [(entry, entry.exclude)
                        for entry in walk(bpy.context.view_layer.layer_collection)]
    try:
        for entry, _ in saved_exclusions:
            entry.exclude = False
        bpy.context.view_layer.update()
        return module.validate(manifest, objects, correction, importer_frame)
    finally:
        for entry, excluded in saved_exclusions:
            entry.exclude = excluded
        bpy.context.view_layer.update()


def run_checks(manifest, report):
    errors = report["errors"]
    scene = bpy.context.scene
    if bpy.app.version[:2] != (5, 3):
        errors.append(f"Blender 5.3 required, found {bpy.app.version_string}")
    if not bpy.data.filepath:
        raise ValueError("No saved .blend is open; pass the baseline file before --python")
    if manifest.get("schema_version") != 1 or manifest.get("frame") != "html_feet":
        raise ValueError("Expected extraction manifest schema 1 in html_feet")
    source_hash = hashlib.sha256((REPO / "reference/original-walkthrough/index.html").read_bytes()).hexdigest()
    if manifest.get("source_sha256") != source_hash:
        errors.append("extraction source hash does not match preserved HTML")
    if scene.get("source_html_sha256") != source_hash:
        errors.append("saved scene source hash does not match preserved HTML")
    if not math.isclose(scene.unit_settings.scale_length, 1.0, rel_tol=0, abs_tol=1e-12):
        errors.append(f"scene unit scale must be 1.0, found {scene.unit_settings.scale_length}")
    if scene.unit_settings.system != "IMPERIAL" or scene.unit_settings.length_unit != "FEET":
        errors.append("scene display units do not match the feet-display convention")
    if scene.get("baseline_tolerance_m") != BASELINE_TOLERANCE_M:
        errors.append("saved baseline tolerance differs from current validation tolerance")
    for flag in ("baseline_generated", "baseline_geometry_verified"):
        if scene.get(flag) is not True:
            errors.append(f"saved scene flag missing or false: {flag}")
    if scene.get("reference_authority") != "reference/original-walkthrough/index.html":
        errors.append("saved scene reference_authority differs")

    objects = {}
    inventory = []
    for obj in scene.objects:
        source_id = obj.get("source_id")
        if source_id:
            inventory.append({"source_id": source_id,
                              "parent_id": obj.parent.get("source_id") if obj.parent else None})
            objects[source_id] = obj
            if obj.type == "MESH" and obj.hide_render:
                errors.append(f"source mesh is globally hidden from rendering: {source_id}")
        elif obj.type == "MESH":
            errors.append(f"untagged renderable mesh in saved .blend: {obj.name}")
    errors.extend(compare_inventory(manifest["nodes"], inventory))
    for node in manifest["nodes"]:
        obj = objects.get(node["source_id"])
        if obj is None:
            continue
        style_id = node.get("style_id") or ""
        if obj.get("source_style_id") != style_id:
            errors.append(f"{node['source_id']}: saved style metadata differs")
        if style_id:
            memberships = {item.name for item in obj.users_collection}
            if memberships != {"style." + style_id}:
                errors.append(f"{node['source_id']}: style collection membership differs")
        elif node.get("wall_a_member"):
            if {item.name for item in obj.users_collection} != {"structure.kitchen_wall_a"}:
                errors.append(f"{node['source_id']}: kitchen-wall collection membership differs")

    report.update({"source_sha256": source_hash,
                   "source_nodes_expected": len(manifest["nodes"]),
                   "saved_source_nodes": len(inventory),
                   "unit_scale_length": scene.unit_settings.scale_length,
                   "embedded_manifest": check_embedded_manifest(manifest, errors),
                   "images": check_packed_images(manifest, errors),
                   "style_view_layers": check_style_layers(manifest, errors)})
    bpy.context.view_layer.update()
    print(f"Checking reopened geometry for {len(objects)} source objects...", flush=True)
    geometry = check_geometry(manifest, objects)
    errors.extend(geometry["errors"])
    expected_meshes = sum(bool(node.get("geometry")) for node in manifest["nodes"])
    expected_triangles = sum(triangle_count(node["geometry"]) for node in manifest["nodes"] if node.get("geometry"))
    if geometry["meshes_checked"] != expected_meshes:
        errors.append(f"reopened mesh count differs: {geometry['meshes_checked']} versus {expected_meshes}")
    if geometry["triangles_checked"] != expected_triangles:
        errors.append(f"reopened triangle count differs: {geometry['triangles_checked']} versus {expected_triangles}")
    report["geometry"] = {key: value for key, value in geometry.items() if key not in {"meshes", "errors"}}
    report["source_meshes_expected"] = expected_meshes
    report["source_triangles_expected"] = expected_triangles


def main():
    args = parse_args()
    report_path = repo_path(args.report)
    if not report_path.is_relative_to((REPO / "build").resolve()):
        raise ValueError("Verification report must stay within the repository build/ directory")
    report = {"schema_version": 1, "passed": False,
              "blend_file": bpy.data.filepath, "blender_version": bpy.app.version_string,
              "checks": ["reopened source inventory and numerical geometry", "packed image IDs and hashes",
                         "embedded source/runtime metadata", "style view layer exclusions", "units and source provenance"],
              "errors": []}
    try:
        manifest = json.loads(repo_path(args.manifest).read_text(encoding="utf-8"))
        run_checks(manifest, report)
    except Exception as error:
        report["errors"].append(f"verification error: {type(error).__name__}: {error}")
    report["passed"] = not report["errors"]
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": report["passed"], "report": str(report_path),
                      "errors": len(report["errors"]), "source_nodes": report.get("saved_source_nodes"),
                      "images": report.get("images"), "geometry": report.get("geometry")}), flush=True)
    if not report["passed"]:
        raise RuntimeError(f"Saved baseline verification failed: {report['errors'][:12]}; see {report_path}")


if __name__ == "__main__":
    main()
