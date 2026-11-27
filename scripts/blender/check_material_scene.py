"""Read-only validation of an organized scene with approved PBR shader upgrades.

Writes its report only under build/. Geometry, UVs, material assignments, source
images, scene helpers, style layers and door clips remain subject to the existing
prepared-scene checks. Only planned shader changes are permitted.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "core"), str(Path(__file__).parent)]


def _plain(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    try:
        return [_plain(item) for item in value]
    except TypeError:
        return str(value)


def _image_state(image):
    if image is None:
        return None
    packed = image.packed_file
    return {"name": image.name, "source": image.source, "size": list(image.size),
            "colorspace": image.colorspace_settings.name, "alpha_mode": image.alpha_mode,
            "source_image_id": image.get("source_image_id"),
            "packed_sha256": hashlib.sha256(bytes(packed.data)).hexdigest() if packed else None}


def _principled(material):
    if not material.use_nodes or material.node_tree is None:
        raise ValueError(f"{material.name}: node-based material required")
    outputs = [node for node in material.node_tree.nodes
               if node.bl_idname == "ShaderNodeOutputMaterial" and node.is_active_output]
    if len(outputs) != 1 or len(outputs[0].inputs["Surface"].links) != 1:
        raise ValueError(f"{material.name}: exactly one active Surface shader is required")
    shader = outputs[0].inputs["Surface"].links[0].from_node
    if shader.bl_idname != "ShaderNodeBsdfPrincipled":
        raise ValueError(f"{material.name}: active Surface must use Principled BSDF directly")
    return shader


def preserved_shader_fingerprint(material):
    """Hash every Principled branch except approved roughness/metallic/normal edits.

    Capture before authoring and compare after save/reopen. Traverses upstream
    image, mapping, UV and multiplier nodes, including packed image bytes and
    color spaces. Node/material custom metadata does not affect this fingerprint.
    """
    shader = _principled(material)
    # Blender 5.3 exposes dynamic sockets (for example Weight) that can be
    # iterated but not resolved again through inputs[socket.name]. Keep their
    # references and stable identifiers instead of doing a second lookup.
    branches = [socket for socket in shader.inputs if socket.name not in {"Roughness", "Metallic", "Normal"}]
    records = {}

    def node_record(node):
        if node.name in records:
            return
        record = {"name": node.name, "type": node.bl_idname,
                  "inputs": {}, "image": _image_state(getattr(node, "image", None))}
        records[node.name] = record
        for attribute in ("operation", "blend_type", "data_type", "vector_type", "uv_map", "space",
                          "interpolation", "extension", "projection", "projection_blend", "attribute_name",
                          "from_instancer", "invert"):
            if hasattr(node, attribute):
                record[attribute] = _plain(getattr(node, attribute))
        for socket in node.inputs:
            record["inputs"][socket.identifier] = socket_record(socket)

    def socket_record(socket):
        links = []
        for link in socket.links:
            links.append([link.from_node.name, link.from_socket.identifier])
            node_record(link.from_node)
        return {"value": _plain(getattr(socket, "default_value", None)), "links": sorted(links)}

    payload = {"schema_version": 1, "branches": {socket.identifier: socket_record(socket) for socket in branches},
               "nodes": records}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _upstream_nodes(socket):
    result = []
    seen = set()
    pending = [link.from_node for link in socket.links]
    while pending:
        node = pending.pop()
        if node.as_pointer() in seen:
            continue
        seen.add(node.as_pointer())
        result.append(node)
        pending.extend(link.from_node for input_socket in node.inputs for link in input_socket.links)
    return result


def _number_equal(actual, expected):
    return math.isfinite(float(actual)) and math.isclose(float(actual), float(expected), rel_tol=1e-6, abs_tol=1e-7)


def _texture_images(socket):
    return [node.image for node in _upstream_nodes(socket)
            if node.bl_idname == "ShaderNodeTexImage" and node.image is not None]


def _profile_images(images, profile, channel):
    return [image for image in images if image.get("pbr_profile") == profile
            and image.get("pbr_channel") == channel and image.get("pbr_tier") == "master"]


def _check_scalar_or_orm(socket, expected_factor, channel, profile, errors, label):
    if not socket.is_linked:
        if not _number_equal(socket.default_value, expected_factor):
            errors.append(f"{label}: scalar differs from approved factor")
        return
    # Accept exactly the exportable channel * scalar graph, rather than merely
    # finding an approved image/factor somewhere in an arbitrary upstream graph.
    link = socket.links[0]
    factor_node = link.from_node
    if len(socket.links) != 1 or factor_node.bl_idname != "ShaderNodeMath" or factor_node.operation != "MULTIPLY" or factor_node.use_clamp:
        errors.append(f"{label}: expected an unclamped ORM channel/scalar multiplier")
        return
    linked = [item for item in factor_node.inputs[:2] if item.is_linked]
    scalar = [item for item in factor_node.inputs[:2] if not item.is_linked]
    if len(linked) != 1 or len(scalar) != 1 or not _number_equal(scalar[0].default_value, expected_factor):
        errors.append(f"{label}: approved ORM multiplier differs")
        return
    channel_link = linked[0].links[0]
    channel_names = {"G": {"G", "Green"}, "B": {"B", "Blue"}}[channel]
    separate = channel_link.from_node
    if separate.bl_idname not in {"ShaderNodeSeparateColor", "ShaderNodeSeparateRGB"} or channel_link.from_socket.name not in channel_names:
        errors.append(f"{label}: approved ORM {channel} channel is not directly connected")
        return
    if separate.bl_idname == "ShaderNodeSeparateColor" and separate.mode != "RGB":
        errors.append(f"{label}: ORM channels must use RGB separation")
    color = separate.inputs[0]
    if len(color.links) != 1 or color.links[0].from_node.bl_idname != "ShaderNodeTexImage" or color.links[0].from_socket.name != "Color":
        errors.append(f"{label}: ORM image Color must connect directly to channel separation")
        return
    image = color.links[0].from_node.image
    if image is None or not _profile_images([image], profile, "orm"):
        errors.append(f"{label}: approved ORM image differs")


def check_detail_mapping(material, record, errors):
    """Check Blender UV evaluation against the two-stage plan at basis probes.

    The exporter only traverses one Mapping node. A correct-looking Blender
    graph with chained source/detail Mapping nodes would silently export the
    wrong repeat, so both the graph shape and composed transform are checked.
    """
    label = record["source_id"]
    mapping_plan = record["detail_mapping"]
    if mapping_plan["coordinate_set"] != "existing_uv0" or not mapping_plan["flip_y"]:
        errors.append(f"{label}: unexpected source UV convention")
    if mapping_plan["offset"] != [0, 0] or mapping_plan["center"] != [0, 0] or mapping_plan["rotation"] != 0:
        errors.append(f"{label}: rotated/offset source mapping needs an explicit conversion")
        return
    images = [node for node in material.node_tree.nodes if node.bl_idname == "ShaderNodeTexImage"
              and node.image and node.image.get("pbr_profile") == record["profile_id"]]
    channels = {channel: [node for node in images if node.image.get("pbr_channel") == channel]
                for channel in ("normal", "orm")}
    if any(len(nodes) != 1 for nodes in channels.values()):
        errors.append(f"{label}: exactly one normal and one ORM image node are required")
        return
    vectors = [nodes[0].inputs["Vector"] for nodes in channels.values()]
    if any(len(socket.links) != 1 for socket in vectors) or vectors[0].links[0].from_socket != vectors[1].links[0].from_socket:
        errors.append(f"{label}: normal and ORM must share the composed detail UV transform")
        return
    mapping = vectors[0].links[0].from_node
    if mapping.bl_idname != "ShaderNodeMapping" or mapping.vector_type != "POINT":
        errors.append(f"{label}: one POINT Mapping node is required for detail export")
        return
    if len(mapping.inputs["Vector"].links) != 1:
        errors.append(f"{label}: detail Mapping must use original UV0")
        return
    source = mapping.inputs["Vector"].links[0]
    if source.from_node.bl_idname != "ShaderNodeTexCoord" or source.from_socket.name != "UV":
        errors.append(f"{label}: Mapping must connect directly to UV0; chained Mapping is not glTF-exportable")
    if any(mapping.inputs[name].is_linked for name in ("Location", "Rotation", "Scale")):
        errors.append(f"{label}: detail Mapping parameters must be static")
        return
    location, rotation, scale = (mapping.inputs[name].default_value for name in ("Location", "Rotation", "Scale"))
    if not _number_equal(rotation.x, 0) or not _number_equal(rotation.y, 0) or not _number_equal(location.z, 0) or not _number_equal(scale.z, 1):
        errors.append(f"{label}: detail UV mapping must remain two-dimensional")
    expected_angle = mapping_plan["detail_rotation"]
    repeat, detail = mapping_plan["repeat"], mapping_plan["detail_repeat"]
    for u, v in ((0, 0), (1, 0), (0, 1), (.23, -.76)):
        # Independently evaluate the source convention first, then new detail.
        source_u, source_v = repeat[0] * u, 1 - repeat[1] * (1 - v)
        du, dv = source_u * detail[0], source_v * detail[1]
        expected = (math.cos(expected_angle)*du - math.sin(expected_angle)*dv,
                    math.sin(expected_angle)*du + math.cos(expected_angle)*dv)
        actual = (location.x + math.cos(rotation.z)*scale.x*u - math.sin(rotation.z)*scale.y*v,
                  location.y + math.sin(rotation.z)*scale.x*u + math.cos(rotation.z)*scale.y*v)
        if any(not math.isfinite(a) or not math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-5) for a, b in zip(actual, expected)):
            errors.append(f"{label}: composed detail UV differs from plan at {(u, v)}")
            break


def check_material_shaders(upgrade, errors):
    from prepare_scene import data_fingerprints, source_objects

    baseline = json.loads(bpy.data.texts["scene.data-fingerprints.json"].as_string())
    current = data_fingerprints(source_objects())
    if current["meshes"] != baseline["meshes"]:
        errors.append("Source geometry, UVs or material-slot source IDs changed")
    changed = {source_id for source_id, fingerprint in current["materials"].items()
               if baseline["materials"].get(source_id) != fingerprint}
    if set(current["materials"]) != set(baseline["materials"]):
        errors.append("Source material ID inventory differs from the organized baseline")
    records = upgrade["materials"]
    record_map = {record["source_id"]: record for record in records}
    if len(record_map) != len(records):
        errors.append("Material upgrade report contains duplicate source material IDs")
    actual = defaultdict(list)
    for material in bpy.data.materials:
        if material.get("source_id"):
            actual[material["source_id"]].append(material)
    expected_changed = {source_id for source_id, record in record_map.items()
                        if record["action"] == "microdetail" and source_id in actual}
    if changed != expected_changed:
        errors.append(f"Shader changes differ from plan; unexpected={sorted(changed - expected_changed)}, "
                      f"missing={sorted(expected_changed - changed)}")
    preserved = upgrade["before_upgrade_preserved_shader"]
    for source_id, materials in actual.items():
        if len(materials) != 1:
            errors.append(f"Duplicate Blender source material ID: {source_id}")
        material = materials[0]
        record = record_map.get(source_id)
        if record is None:
            errors.append(f"Source material absent from upgrade plan: {source_id}")
            continue
        try:
            if preserved.get(source_id) != preserved_shader_fingerprint(material):
                errors.append(f"{source_id}: Base Color/alpha/emission image or mapping branch changed")
            shader = _principled(material)
            for output in (node for node in material.node_tree.nodes if node.bl_idname == "ShaderNodeOutputMaterial"):
                if output.inputs["Displacement"].is_linked:
                    errors.append(f"{source_id}: material displacement is outside the geometry-preserving upgrade")
            if record["action"] == "preserve":
                continue
            if record["action"] != "microdetail":
                errors.append(f"{source_id}: unknown upgrade action {record['action']}")
                continue
            profile = record["profile_id"]
            parameters = record["parameters"]
            check_detail_mapping(material, record, errors)
            if material.get("material_upgrade_version") != 1 or material.get("material_profile") != profile:
                errors.append(f"{source_id}: upgrade provenance metadata differs")
            normals = [node for node in _upstream_nodes(shader.inputs["Normal"])
                       if node.bl_idname == "ShaderNodeNormalMap"]
            if len(normals) != 1 or normals[0].space != "TANGENT":
                errors.append(f"{source_id}: one tangent-space Normal Map node is required")
            else:
                normal = normals[0]
                if normal.inputs["Strength"].is_linked or not _number_equal(normal.inputs["Strength"].default_value, parameters["normal_strength"]):
                    errors.append(f"{source_id}: normal strength differs from approved parameter")
                if len(_profile_images(_texture_images(normal.inputs["Color"]), profile, "normal")) != 1:
                    errors.append(f"{source_id}: approved normal image is not connected")
            _check_scalar_or_orm(shader.inputs["Roughness"], parameters["roughness_factor"], "G", profile, errors, source_id + " roughness")
            if not shader.inputs["Roughness"].is_linked:
                errors.append(f"{source_id}: planned ORM roughness texture is missing")
            _check_scalar_or_orm(shader.inputs["Metallic"], parameters["metallic_factor"], "B", profile, errors, source_id + " metallic")
        except (ValueError, KeyError, TypeError) as error:
            errors.append(f"{source_id}: shader validation error: {error}")
    return {"source_materials": len(actual), "planned_changed_materials": len(expected_changed),
            "actual_changed_materials": len(changed), "changed_source_ids": sorted(changed),
            "source_geometry_uv_and_slots_unchanged": current["meshes"] == baseline["meshes"]}


def check_generated_images(upgrade, errors):
    profiles = {profile["id"]: profile for profile in upgrade["profiles"]}
    tagged = defaultdict(list)
    for image in bpy.data.images:
        if image.get("pbr_profile"):
            tagged[(image["pbr_profile"], image.get("pbr_channel"), image.get("pbr_tier"))].append(image)
    expected_master = set()
    disk_files = packed_images = 0
    gpu_rgba8_bytes_with_mips = 0
    for record in upgrade["files"]:
        key = (record["profile_id"], record["channel"], record["tier"])
        profile = profiles.get(record["profile_id"])
        if profile is None or record["channel"] not in {"normal", "orm"} or record["tier"] not in {"master", "desktop", "mobile"}:
            errors.append(f"Unplanned generated texture profile/channel/tier: {key}")
            continue
        expected_size = profile[record["tier"] + "_size"]
        if (record["width"], record["height"]) != (expected_size, expected_size):
            errors.append(f"Generated texture dimensions differ from profile plan: {key}")
        path = (REPO / record["path"]).resolve()
        if not path.is_relative_to(REPO):
            errors.append(f"Generated texture path escapes repository: {record['path']}")
            continue
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
            errors.append(f"Generated texture missing or hash differs: {record['path']}")
        else:
            disk_files += 1
        if record["tier"] != "master":
            continue
        if key in expected_master:
            errors.append(f"Duplicate generated master texture record: {key}")
        expected_master.add(key)
        images = tagged.get(key, [])
        if len(images) != 1:
            errors.append(f"Expected one packed generated image for {key}, found {len(images)}")
        for image in images:
            if tuple(image.size) != (record["width"], record["height"]):
                errors.append(f"Generated image dimensions differ: {key}")
            if image.colorspace_settings.name != "Non-Color":
                errors.append(f"Generated normal/ORM image must use Non-Color: {key}")
            if image.packed_file is None:
                errors.append(f"Generated image is not packed: {key}")
            elif hashlib.sha256(bytes(image.packed_file.data)).hexdigest() != record["sha256"]:
                errors.append(f"Packed generated image hash differs: {key}")
            else:
                packed_images += 1
            gpu_rgba8_bytes_with_mips += record["width"] * record["height"] * 4 * 4 / 3
    if set(tagged) != expected_master:
        errors.append(f"Packed generated texture inventory differs: {sorted(set(tagged) ^ expected_master)}")
    required_master = {(profile, channel, "master") for profile in profiles for channel in ("normal", "orm")}
    if expected_master != required_master:
        errors.append(f"Master texture records do not cover all approved profiles: {sorted(expected_master ^ required_master)}")
    return {"generated_files_verified": disk_files, "packed_master_images_verified": packed_images,
            "master_rgba8_gpu_estimate_bytes_with_mips": math.ceil(gpu_rgba8_bytes_with_mips),
            "gpu_estimate_scope": "Generated master maps only; excludes original albedo, other images, geometry and render targets. Not measured device memory."}


def check(manifest, upgrade_path=None):
    from check_prepared_scene import check as check_prepared

    report = check_prepared(manifest, allow_material_upgrade=True)
    errors = report["errors"]
    text = bpy.data.texts.get("scene.material-upgrade.json")
    if text is None:
        errors.append("Embedded scene.material-upgrade.json is missing")
    else:
        upgrade = json.loads(text.as_string())
        if upgrade_path is not None and upgrade != json.loads(upgrade_path.read_text(encoding="utf-8")):
            errors.append("Embedded material upgrade metadata differs from the supplied report")
        if upgrade.get("source_sha256") != manifest["source_sha256"]:
            errors.append("Material upgrade source hash differs")
        from walkthrough.materials import build_material_upgrade_plan
        organization = json.loads(bpy.data.texts["scene.organization.json"].as_string())
        if upgrade.get("plan") != build_material_upgrade_plan(manifest, organization):
            errors.append("Embedded material upgrade plan differs from the deterministic source/organization plan")
        if upgrade.get("materials") != upgrade.get("plan", {}).get("materials"):
            errors.append("Applied material records differ from approved plan")
        if upgrade.get("profiles") != upgrade.get("plan", {}).get("profiles"):
            errors.append("Applied material profiles differ from approved plan")
        report["materials"] = check_material_shaders(upgrade, errors)
        report["generated_images"] = check_generated_images(upgrade, errors)
    report["passed"] = not errors
    report["limitations"] = ["Shader/asset validation does not establish perceived realism or actual mobile GPU performance.",
                              "Exported glTF normal/ORM bindings and visual material quality require the browser checks."]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default="build/extract/manifest.json")
    parser.add_argument("--upgrade-report", help="Optional report to compare with embedded upgrade metadata")
    parser.add_argument("--report", default="build/verify/material-saved-report.json")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    output = (REPO / args.report).resolve()
    if not output.is_relative_to((REPO / "build").resolve()):
        raise ValueError("Material validation report must remain under build/")
    try:
        manifest = json.loads((REPO / args.manifest).read_text(encoding="utf-8"))
        report = check(manifest, (REPO / args.upgrade_report).resolve() if args.upgrade_report else None)
    except Exception as error:
        report = {"schema_version": 1, "passed": False, "blend_file": bpy.data.filepath,
                  "errors": [f"material verification error: {type(error).__name__}: {error}"]}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": report["passed"], "errors": report["errors"][:15], "report": str(output),
                      "materials": report.get("materials"), "generated_images": report.get("generated_images")}), flush=True)
    if not report["passed"]:
        raise RuntimeError("Saved material candidate verification failed")


if __name__ == "__main__":
    main()
