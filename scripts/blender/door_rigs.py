"""Rig only existing swinging doors in the current Blender 5.3 scene.

No file writes. The caller owns loading/saving/exporting the production scene.
Call rig_doors(manifest, source_id_to_object), then export with ACTIONS mode,
export_merge_animation='ACTION', export_current_frame=True and frame 30 active.
"""
from __future__ import annotations

from contextlib import contextmanager
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "core"))

from walkthrough import doors, units
from walkthrough.validation import BASELINE_TOLERANCE_M, bounds_from_points, compare_bounds, compare_point_sets


@contextmanager
def evaluated_collections():
    """Evaluate all variants without persisting changes to their view-layer flags."""
    def walk(entry):
        yield entry
        for child in entry.children:
            yield from walk(child)
    saved = [(entry, entry.exclude) for entry in walk(bpy.context.view_layer.layer_collection)]
    try:
        for entry, _ in saved:
            entry.exclude = False
        bpy.context.view_layer.update()
        yield
    finally:
        for entry, excluded in saved:
            entry.exclude = excluded
        bpy.context.view_layer.update()


def _matrix_error(left, right):
    return max(abs(left[row][col] - right[row][col]) for row in range(4) for col in range(4))


def _world_points(obj):
    return [tuple(obj.matrix_world @ vertex.co) for vertex in obj.data.vertices]


def _action_curves(action):
    return [curve for layer in action.layers for strip in layer.strips
            for bag in strip.channelbags for curve in bag.fcurves]


def _door_collection():
    collection = bpy.data.collections.get("doors")
    if collection is None:
        collection = bpy.data.collections.new("doors")
        bpy.context.scene.collection.children.link(collection)
    return collection


def _move_to_collection(obj, collection):
    for previous in list(obj.users_collection):
        previous.objects.unlink(obj)
    collection.objects.link(obj)


def rig_doors(manifest, objects):
    """Create nine independent pivot actions; return JSON-serializable inventory/report.

    All pivots are unparented project-space empties with unit scale and local Z
    up. Source mesh world transforms and geometry are unchanged at frame 30.
    An already-rigged scene is rejected rather than overwriting authored actions.
    """
    if bpy.app.version[:2] != (5, 3):
        raise RuntimeError("Door rig authoring requires Blender 5.3")
    inventory = doors.build_door_inventory(manifest)
    for spec in inventory["doors"]:
        if bpy.data.objects.get(spec["pivot_name"]) or bpy.data.actions.get(spec["clip_name"]):
            raise ValueError(f"Door rig/action already exists: {spec['id']}; start from the saved baseline")
    scene = bpy.context.scene
    scene.render.fps = doors.FPS
    scene.render.fps_base = 1
    scene.frame_start, scene.frame_end = doors.CLOSED_FRAME, doors.OPEN_FRAME
    target_collection = _door_collection()
    with evaluated_collections():
        scene.frame_set(doors.OPEN_FRAME)
        before = {source_id: obj.matrix_world.copy() for source_id, obj in objects.items()}
        for spec in inventory["doors"]:
            pivot = bpy.data.objects.new(spec["pivot_name"], None)
            target_collection.objects.link(pivot)
            pivot.empty_display_type = "PLAIN_AXES"
            pivot.empty_display_size = .12
            pivot.location = spec["hinge_blender_m"]
            pivot.rotation_mode = "XYZ"
            pivot.rotation_euler = (0, 0, math.radians(spec["open_deg"]))
            pivot["helper_kind"] = "door_pivot"
            pivot["door_id"] = spec["id"]
            pivot["clip_name"] = spec["clip_name"]
            pivot["open_deg"] = spec["open_deg"]
            pivot["closed_frame"] = doors.CLOSED_FRAME
            pivot["open_frame"] = doors.OPEN_FRAME
            pivot["source_component_ids"] = json.dumps([part["source_id"] for part in spec["components"]])
            pivot["source_hinge_gap_ft"] = spec["source_hinge_gap_ft"]
            bpy.context.view_layer.update()
            for part in spec["components"]:
                obj = objects[part["source_id"]]
                world = obj.matrix_world.copy()
                obj.parent = pivot
                obj.matrix_parent_inverse = Matrix.Identity(4)
                obj.matrix_world = world
                obj.name = part["name"]
                obj["door_id"] = spec["id"]
                obj["door_component"] = part["kind"]
                obj["door_clip"] = spec["clip_name"]
                _move_to_collection(obj, target_collection)
            pivot.rotation_euler.z = 0
            pivot.keyframe_insert(data_path="rotation_euler", index=2, frame=doors.CLOSED_FRAME)
            pivot.rotation_euler.z = math.radians(spec["open_deg"])
            pivot.keyframe_insert(data_path="rotation_euler", index=2, frame=doors.OPEN_FRAME)
            action = pivot.animation_data.action
            action.name = spec["clip_name"]
            action.use_fake_user = True
            action["door_id"] = spec["id"]
            for curve in _action_curves(action):
                for keyframe in curve.keyframe_points:
                    keyframe.interpolation = "LINEAR"
        for panel in inventory["static_panels"]:
            obj = objects[panel["source_id"]]
            obj.name = panel["name"]
            obj["door_component"] = "static_panel"
            obj["door_interactive"] = False
            _move_to_collection(obj, target_collection)
        scene.frame_set(doors.OPEN_FRAME)
        bpy.context.view_layer.update()
        changed = [source_id for source_id, obj in objects.items()
                   if _matrix_error(before[source_id], obj.matrix_world) > BASELINE_TOLERANCE_M]
        if changed:
            raise RuntimeError(f"Door rigging changed the source-open pose: {changed[:12]}")
        inventory["validation"] = validate_door_rigs(manifest, objects, inventory)
        inventory["validation"]["all_source_world_transforms_preserved_at_open"] = True
    scene.frame_set(doors.OPEN_FRAME)
    if not inventory["validation"]["passed"]:
        raise RuntimeError(f"Door validation failed: {inventory['validation']['errors'][:12]}")
    return inventory


def validate_door_rigs(manifest, objects, inventory):
    """Check endpoints, midpoint, action isolation, static panels and source-open pose."""
    scene = bpy.context.scene
    nodes = {node["source_id"]: node for node in manifest["nodes"]}
    errors = []
    checked_components = 0
    endpoint_checks = 0
    with evaluated_collections():
        scene.frame_set(doors.OPEN_FRAME)
        bpy.context.view_layer.update()
        open_matrices = {source_id: obj.matrix_world.copy() for source_id, obj in objects.items()}
        for spec in inventory["doors"]:
            pivot = bpy.data.objects.get(spec["pivot_name"])
            if pivot is None:
                errors.append(f"missing pivot: {spec['pivot_name']}")
                continue
            if pivot.parent or max(abs(value - 1) for value in pivot.scale) > 1e-7:
                errors.append(f"{spec['id']}: pivot must have no parent and unit scale")
            if abs(pivot.rotation_euler.x) > 1e-7 or abs(pivot.rotation_euler.y) > 1e-7:
                errors.append(f"{spec['id']}: pivot rotates outside local Z")
            data = pivot.animation_data
            action = data.action if data else None
            if action is None or action.name != spec["clip_name"] or data.action_slot is None:
                errors.append(f"{spec['id']}: missing action or bound Blender action slot")
                continue
            curves = _action_curves(action)
            if len(curves) != 1 or curves[0].data_path != "rotation_euler" or curves[0].array_index != 2:
                errors.append(f"{spec['id']}: action must contain only the pivot Z rotation curve")
            elif [(round(key.co.x), key.interpolation) for key in curves[0].keyframe_points] != [(0, "LINEAR"), (30, "LINEAR")]:
                errors.append(f"{spec['id']}: action keys must be linear at frames 0 and 30")
            for part in spec["components"]:
                if objects[part["source_id"]].parent != pivot:
                    errors.append(f"{part['source_id']}: component is not parented to its pivot")
                checked_components += 1
            for frame, fraction in ((0, 0), (15, .5), (30, 1)):
                scene.frame_set(frame)
                bpy.context.view_layer.update()
                for part in spec["components"]:
                    expected = [units.html_to_blender(point) for point in doors.endpoint_points(nodes[part["source_id"]], spec, fraction)]
                    actual = _world_points(objects[part["source_id"]])
                    problems = compare_bounds(bounds_from_points(expected), bounds_from_points(actual))
                    problems += compare_point_sets(expected, actual)
                    errors.extend(f"{spec['id']} frame {frame} {part['kind']}: {problem}" for problem in problems)
                    endpoint_checks += 1
            # Mimic evaluating only this action at its closed endpoint. Other
            # source objects must retain their frame-30 matrices independently.
            scene.frame_set(doors.OPEN_FRAME)
            slot = data.action_slot
            data.action = None
            try:
                pivot.rotation_euler.z = 0
                bpy.context.view_layer.update()
                own_ids = {part["source_id"] for part in spec["components"]}
                changed_others = [source_id for source_id, obj in objects.items() if source_id not in own_ids
                                  and _matrix_error(open_matrices[source_id], obj.matrix_world) > BASELINE_TOLERANCE_M]
                if changed_others:
                    errors.append(f"{spec['id']}: closing moves unrelated source objects: {changed_others[:8]}")
            finally:
                data.action = action
                data.action_slot = slot
                scene.frame_set(doors.OPEN_FRAME)
                bpy.context.view_layer.update()
        for panel in inventory["static_panels"]:
            obj = objects[panel["source_id"]]
            if obj.animation_data and (obj.animation_data.action or obj.animation_data.nla_tracks):
                errors.append(f"{panel['source_id']}: solid-backed panel unexpectedly animated")
        scene.frame_set(doors.OPEN_FRAME)
    return {"passed": not errors, "errors": errors, "swinging_doors": len(inventory["doors"]),
            "animated_source_components": checked_components, "endpoint_and_midpoint_checks": endpoint_checks,
            "independent_actions_checked": len(inventory["doors"]), "static_panels": len(inventory["static_panels"]),
            "default_frame": doors.OPEN_FRAME, "tolerance_m": BASELINE_TOLERANCE_M,
            "limitations": ["Source slabs have small inherited offsets from ideal jambs; hinges follow captured geometry.",
                            "Static AC/pantry/bifold fronts and the shower glass panel receive no invented opening mechanism."]}
