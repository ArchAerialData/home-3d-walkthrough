"""Apply a source-faithful PBR pass and export phone/desktop material candidates.

Input: saved organized source (never reconstructed or overwritten here).
Output: packed build/materials/house-materials.blend, tracked technical masters
under assets/textures/baked/pbr/, and derived GLBs under build/verify/.
"""
from __future__ import annotations

import argparse
from array import array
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
from walkthrough.materials import build_material_upgrade_plan
from prepare_scene import source_objects, data_fingerprints, enable_all, configure_layers, embed, write_json
from check_material_scene import preserved_shader_fingerprint, check_material_shaders
from material_maps import generate_master_maps, RECIPE_VERSION


def principled(mat):
    return next(node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED")


def find_image(socket):
    pending = [link.from_node for link in socket.links]
    seen = set()
    while pending:
        node = pending.pop()
        if node in seen:
            continue
        seen.add(node)
        if node.type == "TEX_IMAGE" and node.image:
            return node
        pending.extend(link.from_node for input in node.inputs for link in input.links)
    return None


def vector_for_detail(mat, record):
    tree = mat.node_tree
    mapping = record["detail_mapping"]
    # Compose source repeat/flipped-V origin and new microdetail into ONE
    # Mapping node: Blender's glTF exporter does not traverse chained Mapping
    # nodes. Source color nodes remain completely untouched.
    if mapping["rotation"] or mapping["offset"] != [0, 0] or mapping["center"] != [0, 0]:
        raise ValueError("Unexpected source texture rotation/offset; explicit conversion required")
    uv = tree.nodes.new("ShaderNodeTexCoord")
    uv.name = "pbr.uv0"
    repeat = mapping["repeat"]
    extra = mapping["detail_repeat"]
    angle = mapping["detail_rotation"]
    translated_y = extra[1] * (1-repeat[1])
    detail = tree.nodes.new("ShaderNodeMapping")
    detail.name = "pbr.microdetail_mapping"
    detail.vector_type = "POINT"
    detail.inputs["Scale"].default_value = (repeat[0]*extra[0], repeat[1]*extra[1], 1)
    detail.inputs["Rotation"].default_value.z = angle
    detail.inputs["Location"].default_value = (-math.sin(angle)*translated_y, math.cos(angle)*translated_y, 0)
    tree.links.new(uv.outputs["UV"], detail.inputs["Vector"])
    return detail.outputs["Vector"]


def apply_material(mat, record, images):
    tree = mat.node_tree
    shader = principled(mat)
    vector = vector_for_detail(mat, record)
    profile = record["profile_id"]
    nodes = {}
    for channel in ("normal", "orm"):
        node = tree.nodes.new("ShaderNodeTexImage")
        node.name = "pbr." + channel
        node.label = f"{profile}: shared {channel} master"
        node.image = images[(profile, channel)]
        node.extension = "REPEAT"
        node.interpolation = "Linear"
        tree.links.new(vector, node.inputs["Vector"])
        nodes[channel] = node
    normal = tree.nodes.new("ShaderNodeNormalMap")
    normal.name = "pbr.tangent_normal"
    normal.space = "TANGENT"
    normal.inputs["Strength"].default_value = record["parameters"]["normal_strength"]
    tree.links.new(nodes["normal"].outputs["Color"], normal.inputs["Color"])
    tree.links.new(normal.outputs["Normal"], shader.inputs["Normal"])
    separate = tree.nodes.new("ShaderNodeSeparateColor")
    separate.mode = "RGB"
    separate.name = "pbr.orm_channels"
    tree.links.new(nodes["orm"].outputs["Color"], separate.inputs["Color"])
    for socket, channel, factor in (("Roughness", "Green", "roughness_factor"), ("Metallic", "Blue", "metallic_factor")):
        multiply = tree.nodes.new("ShaderNodeMath")
        multiply.operation = "MULTIPLY"
        multiply.name = "pbr." + socket.lower() + "_factor"
        multiply.inputs[1].default_value = record["parameters"][factor]
        shader.inputs[socket].default_value = record["parameters"][factor]
        tree.links.new(separate.outputs[channel], multiply.inputs[0])
        tree.links.new(multiply.outputs[0], shader.inputs[socket])
    mat["material_upgrade_version"] = RECIPE_VERSION
    mat["material_profile"] = profile
    mat["material_surface_family"] = record["surface_family"]
    mat["material_detail_mapping"] = json.dumps(record["detail_mapping"], separators=(",", ":"))
    # Place additions in their own readable frame without moving existing nodes.
    frame = tree.nodes.new("NodeFrame")
    frame.name = "pbr.source_faithful_upgrade"
    frame.label = "PBR microdetail — original color / UV branch preserved"
    added = [node for node in tree.nodes if node.name.startswith("pbr.") and node != frame]
    for index, node in enumerate(added):
        node.parent = frame
        node.location = ((index % 4)*240, -(index // 4)*300)


def image_nodes():
    return [node for mat in bpy.data.materials if mat.node_tree for node in mat.node_tree.nodes
            if node.type == "TEX_IMAGE" and node.image]


@contextmanager
def compact_delivery_metadata():
    """Keep runtime identity/behavior; omit bulky provenance already in .blend.

    Never delete source IDs, semantic names, style/roof/helper metadata or rigs.
    Restore all removed fields in memory after export; never save this state.
    """
    keys = {"source_organization_json", "source_matrix_world", "source_material"}
    removed = []
    for block in [*bpy.data.objects, *bpy.data.materials]:
        for key in keys:
            if key in block:
                removed.append((block, key, block[key]))
                del block[key]
    try:
        yield
    finally:
        for block, key, value in removed:
            block[key] = value


def image_opacity(image):
    """Prove pixel opacity before choosing an encoding that discards alpha."""
    count = image.size[0] * image.size[1]
    values = array("f", [0]) * len(image.pixels)
    image.pixels.foreach_get(values)
    channels = len(values) // count if count else 0
    if not count or len(values) != count * channels or channels not in (1, 2, 3, 4):
        raise ValueError(f"Unexpected decoded image buffer: {image.name}")
    if channels in (1, 3):
        return {"fully_opaque": True, "alpha_min": 1.0, "alpha_max": 1.0,
                "decoded_channels": channels}
    # View the existing float buffer without copying or iterating millions of
    # 2K-master pixels in Python. Exact equality preserves the encoding rule.
    alpha = np.frombuffer(values, dtype=np.float32)[channels-1::channels]
    if not np.isfinite(alpha).all():
        raise ValueError(f"Non-finite image alpha: {image.name}")
    return {"fully_opaque": bool(np.all(alpha == 1.0)),
            "alpha_min": float(alpha.min()), "alpha_max": float(alpha.max()), "decoded_channels": channels}


def derivative_image(original, tier, size, directory, serial):
    # Packed GLB images can have no external file and image.copy()+unpack loses
    # their lazily-loaded buffer. Load a separate exact packed-byte copy instead.
    if not original.packed_file:
        raise ValueError(f"Expected a packed authoring image: {original.name}")
    encoded = bytes(original.packed_file.data)
    original_suffix = ".png" if encoded.startswith(b"\x89PNG") else ".jpg"
    cache = REPO / "build/materials/packed-inputs"
    cache.mkdir(parents=True, exist_ok=True)
    cached = cache / (hashlib.sha256(encoded).hexdigest() + original_suffix)
    # A content-addressed filename alone does not establish cache integrity.
    # Reconstruct from the packed authoring bytes if an interrupted/manual cache
    # write left different content under the expected name.
    if not cached.is_file() or hashlib.sha256(cached.read_bytes()).digest() != hashlib.sha256(encoded).digest():
        cached.write_bytes(encoded)
    copy = bpy.data.images.load(str(cached), check_existing=False)
    copy.name = f"delivery.{tier}.{serial:03d}"
    copy.colorspace_settings.name = original.colorspace_settings.name
    copy.alpha_mode = original.alpha_mode
    # Force lazy file decoding before changing filepath_raw below; otherwise a
    # same-size delivery copy attempts to load from its not-yet-written output.
    if len(copy.pixels) == 0:
        raise RuntimeError(f"Cannot decode packed image {original.name}: {cached}")
    _ = copy.pixels[0]
    is_data = bool(original.get("pbr_profile")) or original.colorspace_settings.name == "Non-Color"
    opacity = image_opacity(copy) if not is_data else None
    width, height = original.size
    ratio = min(1, size/max(width, height))
    w, h = max(1, round(width*ratio)), max(1, round(height*ratio))
    if (w, h) != (width, height):
        copy.scale(w, h)
    # Check original decoded alpha before resizing: a small transparent feature
    # can disappear into an opaque average at a smaller delivery resolution.
    # Data maps and every alpha-bearing color image must retain lossless PNG.
    use_jpeg = not is_data and opacity["fully_opaque"]
    copy.file_format = "JPEG" if use_jpeg else "PNG"
    suffix = ".jpg" if use_jpeg else ".png"
    path = directory / f"{serial:03d}{suffix}"
    copy.save(filepath=str(path), quality=92, save_copy=True)
    # Export from the encoded derivative, not the still-cached original pixels.
    name = copy.name
    bpy.data.images.remove(copy)
    copy = bpy.data.images.load(str(path), check_existing=False)
    copy.name = name
    copy.colorspace_settings.name = original.colorspace_settings.name
    copy.alpha_mode = original.alpha_mode
    copy.pack()
    return copy, {"image": original.name, "delivery_image": copy.name, "tier": tier,
                  "profile": original.get("pbr_profile"), "channel": original.get("pbr_channel"),
                  "encoding": "JPEG" if use_jpeg else "PNG", "source_opacity": opacity,
                  "width": w, "height": h, "path": path.relative_to(REPO).as_posix(),
                  "encoded_bytes": path.stat().st_size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def export_tiers(mobile_size, desktop_size):
    nodes = image_nodes()
    assignments = [(node, node.image) for node in nodes]
    originals = sorted({image for _, image in assignments}, key=lambda image: image.name)
    exports = []
    enable_all()
    bpy.context.scene.frame_set(30)
    for tier, detail_size in (("mobile", mobile_size), ("desktop", desktop_size)):
        directory = REPO / "build/materials/textures" / tier
        directory.mkdir(parents=True, exist_ok=True)
        replacements, records = {}, []
        for serial, original in enumerate(originals):
            limit = detail_size if original.get("pbr_profile") else 512
            derived, record = derivative_image(original, tier, limit, directory, serial)
            replacements[original] = derived
            records.append(record)
        for node, original in assignments:
            node.image = replacements[original]
        target = REPO / f"build/verify/materials-{tier}.glb"
        print(f"Exporting {tier} material tier...", flush=True)
        with compact_delivery_metadata():
            bpy.ops.export_scene.gltf(filepath=str(target), export_format="GLB", export_extras=True,
                                  export_yup=True, export_apply=False, export_cameras=True, export_lights=True,
                                  use_visible=False, use_renderable=False, export_animations=True,
                                  export_animation_mode="ACTIONS", export_merge_animation="ACTION",
                                  export_current_frame=True, export_force_sampling=True, export_frame_range=False,
                                  export_image_format="AUTO", export_tangents=False)
        exports.append({"tier": tier, "detail_size": detail_size, "basecolor_max_size": 512,
                        "path": target.relative_to(REPO).as_posix(), "bytes": target.stat().st_size,
                        "sha256": hashlib.sha256(target.read_bytes()).hexdigest(), "textures": records})
        for node, original in assignments:
            node.image = original
        for derived in replacements.values():
            bpy.data.images.remove(derived)
    write_json(REPO / "build/materials/delivery-report.json", {"schema_version": 1, "exports": exports,
               "omitted_delivery_only_provenance": ["source_organization_json", "source_matrix_world", "source_material"],
               "provenance_preserved_in": "Packed Blender authoring source and source extraction manifest"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export-only", action="store_true")
    parser.add_argument("--mobile-size", type=int, choices=(128, 256, 512), default=256)
    parser.add_argument("--desktop-size", type=int, choices=(512, 1024), default=1024)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if bpy.app.version[:2] != (5, 3) or not bpy.context.scene.get("scene_prepared"):
        raise RuntimeError("Pinned Blender 5.3 and organized source required")
    if args.export_only:
        if not bpy.context.scene.get("material_upgrade_version"):
            raise RuntimeError("--export-only requires the saved upgraded candidate")
        embedded = bpy.data.texts.get("scene.material-upgrade.json")
        if embedded is None:
            raise RuntimeError("Saved upgraded source is missing its material provenance")
        report = json.loads(embedded.as_string())
        if report.get("source_sha256") != bpy.context.scene.get("source_html_sha256"):
            raise RuntimeError("Embedded material report does not match the source scene")
        # build/ is disposable: a fresh checkout must not depend on reports left
        # by the original authoring run. Recreate the exact saved provenance.
        write_json(REPO / "build/materials/upgrade-plan.json", report["plan"])
        write_json(REPO / "build/materials/upgrade-report.json", report)
        export_tiers(args.mobile_size, args.desktop_size)
        return
    if bpy.context.scene.get("material_upgrade_version"):
        raise RuntimeError("Already upgraded: preserve authored materials; use original organized input or --export-only")
    manifest = json.loads((REPO / "build/extract/manifest.json").read_text(encoding="utf-8"))
    organization = json.loads(bpy.data.texts["scene.organization.json"].as_string())
    plan = build_material_upgrade_plan(manifest, organization)
    write_json(REPO / "build/materials/upgrade-plan.json", plan)
    print(json.dumps(plan["coverage"]), flush=True)
    objects = source_objects()
    before = data_fingerprints(objects)
    baseline = json.loads(bpy.data.texts["scene.data-fingerprints.json"].as_string())
    if before != baseline:
        raise RuntimeError("Input contains changes after the organized baseline; review before applying this scripted first pass")
    materials = {m.get("source_id"): m for m in bpy.data.materials if m.get("source_id")}
    fingerprints = {identity: preserved_shader_fingerprint(mat) for identity, mat in materials.items()}
    files = generate_master_maps(plan["profiles"], REPO)
    images = {(image["pbr_profile"], image["pbr_channel"]): image for image in bpy.data.images if image.get("pbr_profile")}
    for record in plan["materials"]:
        if record["action"] == "microdetail":
            apply_material(materials[record["source_id"]], record, images)
    report = {"schema_version": 1, "source_sha256": manifest["source_sha256"], "recipe_version": RECIPE_VERSION,
              "plan": plan, "materials": plan["materials"], "profiles": plan["profiles"], "files": files,
              "before_upgrade_preserved_shader": fingerprints}
    errors = []
    shader_result = check_material_shaders(report, errors)
    if errors:
        raise RuntimeError(f"Material preservation checks failed: {errors[:12]}")
    write_json(REPO / "build/materials/upgrade-report.json", report)
    embed("scene.material-upgrade.json", report)
    bpy.context.scene["material_upgrade_version"] = RECIPE_VERSION
    bpy.context.scene["material_upgrade_scope"] = "Shared PBR surface normals/roughness; original geometry and albedo preserved"
    configure_layers(manifest)
    candidate = REPO / "build/materials/house-materials.blend"
    candidate.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate), compress=True)
    print(json.dumps({"candidate": str(candidate), "shader_checks": shader_result}), flush=True)
    export_tiers(args.mobile_size, args.desktop_size)


if __name__ == "__main__":
    main()
