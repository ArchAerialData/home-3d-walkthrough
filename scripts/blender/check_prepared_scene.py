"""Read-only verification of the reopened organized .blend and its door rigs."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "core"), str(Path(__file__).parent)]
from walkthrough import naming
from walkthrough.helpers import room_specs, collision_specs
from walkthrough.validation import compare_bounds, bounds_from_points, compare_point_sets
from check_saved_baseline import check_embedded_manifest, check_packed_images
from prepare_scene import source_objects, enable_all, data_fingerprints, geometry_report, layer_tree, layer_tree_with_masks, write_json
from door_rigs import validate_door_rigs


def check_style_membership(manifest, errors):
    """Compare evaluated view-layer membership to the original style inventory."""
    result = []
    for style in manifest["styles"]:
        layer = bpy.context.scene.view_layers.get("style." + style["id"])
        if layer is None:
            errors.append(f"Missing style view layer: {style['id']}")
            continue
        layer.update()
        expected = {node["source_id"] for node in manifest["nodes"]
                    if node["type"] == "Mesh"
                    and node.get("style_id") in (None, style["id"])
                    and (not node.get("wall_a_member") or style["index"] == 0)}
        objects = [obj for obj in layer.objects if obj.type == "MESH" and obj.get("source_id")]
        included = {obj["source_id"] for obj in objects}
        visible = {obj["source_id"] for obj in objects if obj.visible_get(view_layer=layer)}

        def render_collection_objects(entry, inherited_enabled=True):
            enabled = inherited_enabled and not entry.exclude and not entry.collection.hide_render
            if enabled:
                for obj in entry.collection.objects:
                    if obj.type == "MESH" and obj.get("source_id") and not obj.hide_render:
                        yield obj["source_id"]
            for child in entry.children:
                yield from render_collection_objects(child, enabled)

        renderable = included & set(render_collection_objects(layer.layer_collection))
        row = {"style_id": style["id"], "expected_source_meshes": len(expected)}
        for label, actual in (("included", included), ("visible", visible), ("renderable", renderable)):
            missing, unexpected = sorted(expected - actual), sorted(actual - expected)
            row[label + "_source_meshes"] = len(actual)
            row[label + "_missing"] = missing
            row[label + "_unexpected"] = unexpected
            if missing or unexpected:
                errors.append(f"{layer.name}: evaluated {label} source mesh membership differs "
                              f"(missing {len(missing)}, unexpected {len(unexpected)})")
        result.append(row)
    return result


def check(manifest, *, allow_material_upgrade=False):
    scene = bpy.context.scene
    errors = []
    report = {"schema_version": 1, "errors": errors, "blend_file": bpy.data.filepath}
    source_hash = hashlib.sha256((REPO / "reference/original-walkthrough/index.html").read_bytes()).hexdigest()
    if scene.get("source_html_sha256") != source_hash or manifest["source_sha256"] != source_hash:
        errors.append("Source HTML/hash mismatch")
    if bpy.app.version[:2] != (5, 3) or scene.unit_settings.scale_length != 1:
        errors.append("Pinned Blender version/unit scale differs")
    if not scene.get("scene_prepared") or scene.frame_current != 30:
        errors.append("Prepared flag or original-open default frame missing")
    style_names = {"style."+s["id"] for s in manifest["styles"]}
    if {layer.name for layer in scene.view_layers} != style_names:
        errors.append("Three style view layers not preserved")
    expected_masks = {"style." + s["id"]: 1 << s["index"] for s in manifest["styles"]}
    expected_masks["structure.kitchen_wall_a"] = 1
    expected_masks.update({f"collision.mask_{s['active_style_mask']}": s["active_style_mask"]
                           for s in collision_specs(manifest)})
    for name, expected_mask in expected_masks.items():
        collection = bpy.data.collections.get(name)
        if collection is None or collection.get("active_style_mask") != expected_mask:
            errors.append(f"{name}: source-derived collection style mask differs")
    for style in manifest["styles"]:
        layer = scene.view_layers.get("style." + style["id"])
        if not layer:
            continue
        for entry, mask in layer_tree_with_masks(layer.layer_collection):
            expected = not bool(mask & (1 << style["index"]))
            if entry.exclude != expected:
                errors.append(f"{layer.name}: incorrect collection exclusion {entry.name}")
        if layer.use != (style["index"] == 0):
            errors.append(f"{layer.name}: wrong default render-layer state")
    report["style_membership"] = check_style_membership(manifest, errors)
    enable_all()
    objects = source_objects()
    organization = json.loads(bpy.data.texts["scene.organization.json"].as_string())
    doors = json.loads(bpy.data.texts["scene.doors.json"].as_string())
    originals = {node["source_id"]: node for node in manifest["nodes"]}
    if len(objects) != len(originals):
        errors.append("Source node count differs")
    for record in organization["nodes"]:
        obj = objects[record["source_id"]]
        node = originals[record["source_id"]]
        if obj.name != record["name"] or obj.get("semantic_name") != obj.name:
            errors.append(f"{record['source_id']}: semantic name differs")
        if obj.get("source_style_id") != (node.get("style_id") or ""):
            errors.append(f"{obj.name}: style provenance differs")
        if obj.get("source_roof_member") != bool(node.get("roof_member")) or obj.get("source_wall_a_member") != bool(node.get("wall_a_member")):
            errors.append(f"{obj.name}: source visibility provenance differs")
        expected_collection = record["collection_path"].split("/")[-1]
        if {c.name for c in obj.users_collection} != {expected_collection}:
            errors.append(f"{obj.name}: collection differs from semantic mapping")
        if obj.type == "MESH" and (obj.hide_render or obj.get("viewer_hidden")):
            errors.append(f"{obj.name}: source geometry accidentally hidden")
        errors.extend(naming.validate_name(obj.name))
    expected_fingerprints = json.loads(bpy.data.texts["scene.data-fingerprints.json"].as_string())
    current_fingerprints = data_fingerprints(objects)
    if current_fingerprints["meshes"] != expected_fingerprints["meshes"]:
        errors.append("Saved mesh/UV/material-slot data differs from unchanged baseline fingerprints")
    if not allow_material_upgrade and current_fingerprints["materials"] != expected_fingerprints["materials"]:
        errors.append("Saved material data differs from unchanged baseline fingerprints")
    report["intentional_material_upgrade_allowed"] = allow_material_upgrade
    report["data_fingerprints_unchanged"] = not any("fingerprints" in error for error in errors)
    report["images"] = check_packed_images(manifest, errors)
    report["embedded_manifest"] = check_embedded_manifest(manifest, errors)
    specs = {s["name"]: ("room", s) for s in room_specs(manifest)}
    specs.update({s["name"]: ("collision", s) for s in collision_specs(manifest)})
    helper_counts = {}
    for obj in scene.objects:
        if obj.get("source_id"):
            continue
        kind = obj.get("helper_kind")
        helper_counts[kind or "untagged"] = helper_counts.get(kind or "untagged", 0) + 1
        if kind not in {"room", "collision", "camera", "spawn", "door_pivot"}:
            errors.append(f"Unclassified non-source object: {obj.name}")
        if kind != "door_pivot" and (not obj.get("viewer_hidden") or not obj.hide_render):
            errors.append(f"Helper can render: {obj.name}")
        errors.extend(naming.validate_name(obj.name))
    for name, (kind, spec) in specs.items():
        obj = bpy.data.objects.get(name)
        if obj is None or obj.type != "MESH":
            errors.append(f"Missing {kind} proxy {name}")
            continue
        if obj.get("helper_kind") != kind or obj.get("active_style_mask") != spec["active_style_mask"]:
            errors.append(f"{name}: helper kind/style mask differs")
        if json.loads(obj["source_bounds_json"]) != spec["source_bounds"]:
            errors.append(f"{name}: source bounds metadata differs")
        actual = [tuple(obj.matrix_world @ vertex.co) for vertex in obj.data.vertices]
        errors.extend(f"{name}: {error}" for error in compare_point_sets(spec["vertices"], actual))
        if kind == "collision":
            for key in ("source_collision_index", "visibility_group_source_id", "display_height_ft"):
                if obj.get(key) != spec[key]:
                    errors.append(f"{name}: {key} differs")
            if obj.get("collision_semantics") != "horizontal_aabb_2d":
                errors.append(f"{name}: collision behavior changed")
        elif json.loads(obj["footprints_html_json"]) != spec["footprints"] or obj.get("label") != spec["label"]:
            errors.append(f"{name}: room footprint metadata differs")
    expected_counts = {"room": 15, "collision": 62, "camera": 15, "spawn": 1, "door_pivot": 9}
    if helper_counts != expected_counts:
        errors.append(f"Helper inventory differs: {helper_counts}")
    report["helper_counts"] = helper_counts
    report["doors"] = validate_door_rigs(manifest, objects, doors)
    errors.extend(report["doors"]["errors"])
    scene.frame_set(30)
    bpy.context.view_layer.update()
    geometry = geometry_report(manifest, objects, doors["parent_overrides"])
    errors.extend(geometry["errors"])
    report["geometry"] = {k: v for k, v in geometry.items() if k not in {"meshes", "errors"}}
    report["passed"] = not errors
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", default="build/verify/prepared-saved-report.json")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    manifest = json.loads((REPO / "build/extract/manifest.json").read_text(encoding="utf-8"))
    report = check(manifest)
    path = (REPO / args.report).resolve()
    if not path.is_relative_to(REPO / "build"):
        raise ValueError("Verification report must be under build/")
    write_json(path, report)
    print(json.dumps({"passed": report["passed"], "errors": report["errors"][:15],
                      "helper_counts": report["helper_counts"], "report": str(path)}), flush=True)
    if not report["passed"]:
        raise RuntimeError("Prepared scene verification failed")


if __name__ == "__main__":
    main()
