"""Read-only validation of an allowlisted material/secondary-UV detail stage.

The actual detailed state is checked first. Only recorded additions/edits are
then projected back in memory to run the immutable preceding refinement check.
The opened detailed state is restored even when a predecessor check raises.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / 'core'), str(Path(__file__).parent)]
ALLOWED_NODES = {'ShaderNodeTexImage', 'ShaderNodeNormalMap', 'ShaderNodeUVMap',
                 'ShaderNodeTexCoord', 'ShaderNodeMapping', 'ShaderNodeSeparateColor',
                 'ShaderNodeSeparateRGB', 'ShaderNodeMath', 'ShaderNodeVectorMath',
                 'ShaderNodeMixRGB', 'ShaderNodeMix', 'ShaderNodeRGB', 'ShaderNodeValue'}
ALLOWED_INPUTS = {'Base Color', 'Roughness', 'Metallic', 'Normal'}
PREDECESSOR_TEXTS = ('scene.refinement.json', 'scene.material-upgrade.json',
                    'scene.data-fingerprints.json', 'scene.organization.json', 'scene.doors.json')


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def state_differences(expected, actual, limit=40):
    """Bounded field-level diagnostics; equality remains exact."""
    differences = []
    def visit(left, right, location):
        if left == right or len(differences) >= limit:
            return
        if isinstance(left, dict) and isinstance(right, dict):
            for key in sorted(set(left) | set(right)):
                visit(left.get(key, '<missing>'), right.get(key, '<missing>'), location + '/' + str(key))
        elif isinstance(left, list) and isinstance(right, list) and len(left) == len(right):
            for index, (a, b) in enumerate(zip(left, right)):
                visit(a, b, location + '/' + str(index))
        else:
            differences.append({'path': location, 'expected': left, 'actual': right})
    visit(expected, actual, '')
    return differences


def validate_predecessor_proof(proof, candidate_sha256, source_sha256):
    """Reuse only the completed predecessor portion of this exact failure."""
    if proof.get('blend_sha256') != candidate_sha256 or proof.get('source_sha256') != source_sha256:
        raise ValueError('Reused predecessor proof does not bind these exact candidate/source bytes')
    if proof.get('passed') is not False or proof.get('errors') != ['Validation failed to restore the detailed in-memory state']:
        raise ValueError('Predecessor reuse requires the sole documented restoration failure')
    previous = proof.get('previous_refinement_contract', {})
    if previous.get('passed') is not True or previous.get('errors') != [] or previous.get('source_sha256') != source_sha256:
        raise ValueError('Reused predecessor contract did not pass completely')
    if previous.get('previous_material_contract', {}).get('passed') is not True:
        raise ValueError('Reused predecessor material/geometry contract did not pass')
    return json.loads(json.dumps(previous))


def _socket(node, identifier, direction='INPUT'):
    sockets = node.outputs if direction == 'OUTPUT' else node.inputs
    found = [socket for socket in sockets if socket.identifier == identifier]
    if len(found) != 1:
        raise ValueError(f'Missing/ambiguous socket {node.name}/{direction}/{identifier}')
    return found[0]


def _layer_state():
    import bpy
    def descend(item, prefix=''):
        name = prefix + '/' + item.name
        yield {'path': name, 'exclude': item.exclude, 'hide_viewport': item.hide_viewport}
        for child in item.children:
            yield from descend(child, name)
    return {layer.name: {'use': layer.use, 'collections': list(descend(layer.layer_collection))}
            for layer in bpy.context.scene.view_layers}


def _restore_layers(state):
    import bpy
    def descend(item, prefix=''):
        name = prefix + '/' + item.name
        yield name, item
        for child in item.children:
            yield from descend(child, name)
    for layer in bpy.context.scene.view_layers:
        saved = state[layer.name]
        layer.use = saved['use']
        records = {r['path']: r for r in saved['collections']}
        for name, item in descend(layer.layer_collection):
            item.exclude = records[name]['exclude']
            item.hide_viewport = records[name]['hide_viewport']
    bpy.context.view_layer.update()


def capture_detail_state():
    import bpy
    from prepare_scene import source_objects, data_fingerprints
    from check_refined_scene import capture_fixed_state, capture_lighting_state, _node_tree_state, _plain
    from door_rigs import _action_curves
    objects = source_objects()
    meshes = {}
    for identity, obj in objects.items():
        if obj.type != 'MESH':
            continue
        mesh = obj.data
        uv_names = {uv.name for uv in mesh.uv_layers}
        attributes = {}
        for attribute in mesh.attributes:
            if attribute.name in uv_names or attribute.name.startswith(('.vs.', '.es.', '.pn.')):
                continue
            values = []
            for datum in attribute.data:
                field = next((key for key in ('value', 'vector', 'color') if hasattr(datum, key)), None)
                if field is None:
                    raise ValueError(f'Unsupported protected mesh attribute: {attribute.name}')
                values.append(_plain(getattr(datum, field)))
            attributes[attribute.name] = {'type': attribute.data_type, 'domain': attribute.domain, 'values': values}
        geometry = {'vertices': [list(v.co) for v in mesh.vertices],
                    'edges': [list(e.vertices) for e in mesh.edges],
                    'polygons': [[list(p.vertices), p.material_index, p.use_smooth] for p in mesh.polygons],
                    'corner_normals': [list(n.vector) for n in mesh.corner_normals],
                    'attributes': attributes,
                    'materials': [m.get('source_id', '') if m else None for m in mesh.materials]}
        uvs = []
        for uv in mesh.uv_layers:
            values = [list(item.uv) for item in uv.data]
            if any(not math.isfinite(v) for pair in values for v in pair):
                raise ValueError(f'Nonfinite UV coordinate: {identity}/{uv.name}')
            uvs.append({'name': uv.name, 'sha256': _digest(values), 'count': len(values),
                        'active_render': uv.active_render, 'active_clone': uv.active_clone})
        meshes[identity] = {'geometry_without_uv_sha256': _digest(geometry),
                            'active_uv_index': mesh.uv_layers.active_index, 'uv_layers': uvs}
    materials, image_cache = {}, {}
    for material in bpy.data.materials:
        identity = material.get('source_id', material.name)
        if identity in materials:
            raise ValueError(f'Duplicate material identity: {identity}')
        graph = _node_tree_state(material.node_tree, image_cache)
        if graph:
            for record in graph['nodes']:
                node = material.node_tree.nodes[record['name']]
                record['outputs'] = {s.identifier: _plain(getattr(s, 'default_value', None)) for s in node.outputs}
                record['parent'] = node.parent.name if node.parent else None
            graph['has_animation'] = bool(material.animation_data or material.node_tree.animation_data)
        materials[identity] = graph
    images = {}
    for image in bpy.data.images:
        if image.type in {'RENDER_RESULT', 'COMPOSITING'}:
            continue
        images[image.name] = {'size': list(image.size), 'colorspace': image.colorspace_settings.name,
            'alpha_mode': image.alpha_mode, 'source': image.source,
            'packed_sha256': hashlib.sha256(bytes(image.packed_file.data)).hexdigest() if image.packed_file else None,
            'source_image_id': image.get('source_image_id'), 'pbr_profile': image.get('pbr_profile'),
            'refinement_kind': image.get('refinement_kind')}
    animations = {}
    for action in bpy.data.actions:
        animations[action.name] = [{'path': curve.data_path, 'index': curve.array_index,
            'keys': [{'co': list(key.co), 'left': list(key.handle_left), 'right': list(key.handle_right),
                      'interpolation': key.interpolation, 'easing': key.easing} for key in curve.keyframe_points]}
            for curve in _action_curves(action)]
    return {'fixed_state': capture_fixed_state(), 'lighting_state': capture_lighting_state(),
            'data_fingerprints': data_fingerprints(objects), 'mesh_guards': meshes,
            'material_graphs': materials, 'images': images, 'animations': animations,
            'layer_state': _layer_state(),
            'predecessor_text_hashes': {name: hashlib.sha256(bpy.data.texts[name].as_string().encode()).hexdigest()
                                        for name in PREDECESSOR_TEXTS}}


def validate_transition(before, expected, changes, added_uv_layers):
    """Pure allowlist validation; an expected snapshot cannot approve extra edits."""
    errors = []
    for key in ('lighting_state', 'animations', 'layer_state', 'predecessor_text_hashes'):
        if before[key] != expected[key]:
            errors.append(f'Protected {key} changed')
    for key in set(before['fixed_state']) | set(expected['fixed_state']):
        if key != 'materials' and before['fixed_state'].get(key) != expected['fixed_state'].get(key):
            errors.append(f'Protected fixed_state.{key} changed')
    change_map = {c['source_id']: c for c in changes}
    if len(change_map) != len(changes):
        errors.append('Duplicate material change record')
    if set(before['material_graphs']) != set(expected['material_graphs']):
        errors.append('Material identity inventory changed')
    if set(change_map) - set(before['material_graphs']):
        errors.append('Change record targets an unknown source material')
    for identity, old_graph in before['material_graphs'].items():
        new_graph = expected['material_graphs'].get(identity)
        old_fixed = before['fixed_state']['materials'].get(identity)
        new_fixed = expected['fixed_state']['materials'].get(identity)
        if identity not in change_map:
            if old_graph != new_graph or old_fixed != new_fixed:
                errors.append(f'{identity}: undeclared material change')
            continue
        record = change_map[identity]
        if not old_graph or not new_graph:
            errors.append(f'{identity}: node graph missing'); continue
        if old_fixed['name'] != new_fixed['name'] or old_fixed['properties'] != new_fixed['properties']:
            errors.append(f'{identity}: protected material properties changed')
        old_nodes = {n['name']: n for n in old_graph['nodes']}
        new_nodes = {n['name']: n for n in new_graph['nodes']}
        additions = record['added_node_names']
        if len(set(additions)) != len(additions) or set(new_nodes) - set(old_nodes) != set(additions) or set(old_nodes) - set(new_nodes):
            errors.append(f'{identity}: node additions/removals differ from allowlist')
        for name in additions:
            node = new_nodes.get(name, {})
            if not name.startswith('detail.') or node.get('type') not in ALLOWED_NODES or node.get('parent'):
                errors.append(f'{identity}/{name}: forbidden detail node type/name/parent')
        if old_graph.get('has_animation') != new_graph.get('has_animation'):
            errors.append(f'{identity}: material animation changed')
        if sorted(record['original_links']) != old_graph['links']:
            errors.append(f'{identity}: original_links do not equal frozen predecessor graph')
        defaults = {}
        for item in record.get('original_defaults', []):
            key = (item['node_name'], item.get('direction', 'INPUT'), item['socket_identifier'])
            if key in defaults:
                errors.append(f'{identity}: duplicate original default record')
            node = old_nodes.get(key[0], {})
            if key[1] != 'INPUT' or node.get('type') != 'ShaderNodeBsdfPrincipled' or key[2] not in ALLOWED_INPUTS or key[2] not in node.get('inputs', {}):
                errors.append(f'{identity}: default edit targets a protected or unknown socket')
            defaults[key] = item['value']
        image_changes = {item['node_name']: item['image_name'] for item in record.get('original_images', [])}
        if len(image_changes) != len(record.get('original_images', [])):
            errors.append(f'{identity}: duplicate original image record')
        for name in image_changes:
            if name not in old_nodes or old_nodes[name]['type'] != 'ShaderNodeTexImage':
                errors.append(f'{identity}: image edit targets an unknown/non-image node')
        # A retained color texture may also drive opacity or emission. Following
        # all protected inputs backwards prevents a declared image replacement
        # from silently changing those branches through shared nodes.
        protected = set()
        pending = [link[0] for link in old_graph['links'] if
                   (old_nodes[link[2]]['type'] == 'ShaderNodeBsdfPrincipled' and link[3] not in ALLOWED_INPUTS)
                   or (old_nodes[link[2]]['type'] == 'ShaderNodeOutputMaterial' and link[3] != 'Surface')]
        while pending:
            name = pending.pop()
            if name in protected:
                continue
            protected.add(name)
            pending.extend(link[0] for link in old_graph['links'] if link[2] == name)
        if protected.intersection(image_changes):
            errors.append(f'{identity}: image replacement also affects opacity, emission or displacement')
        for name, old_node in old_nodes.items():
            new_node = new_nodes.get(name)
            if new_node is None:
                continue
            projected = json.loads(json.dumps(new_node))
            for (node_name, direction, identifier), value in defaults.items():
                if node_name != name:
                    continue
                field = 'outputs' if direction == 'OUTPUT' else 'inputs'
                if old_node.get(field, {}).get(identifier) != value:
                    errors.append(f'{identity}/{name}: original socket value differs from predecessor')
                projected[field][identifier] = value
            if name in image_changes:
                if not old_node.get('image') or old_node['image']['name'] != image_changes[name]:
                    errors.append(f'{identity}/{name}: original image differs from predecessor')
                projected['image'] = old_node.get('image')
            if projected != old_node:
                errors.append(f'{identity}/{name}: undeclared retained-node change')
        for link in new_graph['links']:
            if link[2] in old_nodes and link not in old_graph['links']:
                node = old_nodes[link[2]]
                if node['type'] != 'ShaderNodeBsdfPrincipled' or link[3] not in ALLOWED_INPUTS:
                    errors.append(f'{identity}: new link enters a protected predecessor branch')
        for link in old_graph['links']:
            if link not in new_graph['links']:
                node = old_nodes[link[2]]
                if node['type'] != 'ShaderNodeBsdfPrincipled' or link[3] not in ALLOWED_INPUTS:
                    errors.append(f'{identity}: protected predecessor link removed')
    additions = {(r['source_id'], r['name']) for r in added_uv_layers}
    if len(additions) != len(added_uv_layers):
        errors.append('Duplicate added UV layer record')
    if set(before['mesh_guards']) != set(expected['mesh_guards']):
        errors.append('Source mesh inventory changed')
    actual_added = set()
    for identity, old in before['mesh_guards'].items():
        new = expected['mesh_guards'].get(identity)
        if new is None:
            continue
        if old['geometry_without_uv_sha256'] != new['geometry_without_uv_sha256']:
            errors.append(f'{identity}: geometry, normals, attributes or slots changed')
        if old['active_uv_index'] != new['active_uv_index']:
            errors.append(f'{identity}: original active UV changed')
        if new['uv_layers'][:len(old['uv_layers'])] != old['uv_layers']:
            errors.append(f'{identity}: original UV values/order/render flags changed')
        for uv in new['uv_layers'][len(old['uv_layers']):]:
            actual_added.add((identity, uv['name']))
            if uv['active_render'] or uv['active_clone'] or len(old['uv_layers']) != 1 or len(new['uv_layers']) != 2:
                errors.append(f'{identity}: additional map must be UV1 and cannot replace active UV0')
    if actual_added != additions:
        errors.append('Added UV layer inventory differs from allowlist')
    for name, image in before['images'].items():
        if expected['images'].get(name) != image:
            errors.append(f'{name}: retained predecessor image changed or removed')
    for name in set(expected['images']) - set(before['images']):
        image = expected['images'][name]
        if not name.startswith('detail.') or not image['packed_sha256'] or any(image.get(k) is not None for k in ('source_image_id', 'pbr_profile', 'refinement_kind')):
            errors.append(f'{name}: new image is unpacked or impersonates a predecessor image')
    return errors


def _material(identity):
    import bpy
    found = [m for m in bpy.data.materials if m.get('source_id', m.name) == identity]
    if len(found) != 1:
        raise ValueError(f'Missing/duplicate material: {identity}')
    return found[0]


def _links(tree, links):
    tree.links.clear()
    for source, output, target, input_id in links:
        tree.links.new(_socket(tree.nodes[source], output, 'OUTPUT'), _socket(tree.nodes[target], input_id))


def natural_palette_metrics(rgba, original_rgba=None, original_linear_color=None):
    """Compare average reflected linear RGB; reject any new opacity pixels."""
    import numpy as np
    def linear(rgb):
        return np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4)
    values = np.asarray(rgba, dtype=np.float64)
    if values.ndim != 3 or values.shape[2] != 4 or not np.isfinite(values).all() or values.min() < 0 or values.max() > 1:
        raise ValueError('Natural color image must contain finite unit-range RGBA')
    if original_rgba is not None:
        original = np.asarray(original_rgba, dtype=np.float64)
        target = linear(original[:, :, :3]).mean((0, 1))
        original_opaque = bool(np.all(original[:, :, 3] == 1))
    else:
        target = np.asarray(original_linear_color, dtype=np.float64)
        original_opaque = True
    actual = linear(values[:, :, :3]).mean((0, 1))
    delta = np.abs(target - actual)
    opaque = bool(np.all(values[:, :, 3] == 1))
    return {'passed': bool(opaque and original_opaque and np.all(delta < .002)),
            'target_linear_mean': target.tolist(), 'actual_linear_mean': actual.tolist(),
            'absolute_mean_error': delta.tolist(), 'max_absolute_mean_error': float(delta.max()),
            'linear_mean_error_limit': .002, 'original_opaque': original_opaque, 'new_opaque': opaque}


def validate_plan(manifest, report, actual, errors):
    """Bind the declared additions to the deterministic source-derived plan."""
    import bpy
    from walkthrough.detail import build_detail_plan, vegetation_uv_scale
    from check_material_scene import _principled
    sources = json.loads((REPO / 'config/natural-detail-sources.json').read_text())
    material_plan = json.loads(bpy.data.texts['scene.material-upgrade.json'].as_string())['plan']
    plan = build_detail_plan(manifest, material_plan, sources)
    if report['plan'] != plan:
        errors.append('Detail plan differs from deterministic source-derived plan')
    intended = {r['source_id']: r for r in plan['materials']}
    changes = {c['source_id']: c for c in report['changes']}
    if set(intended) != set(changes):
        errors.append('Changed material inventory differs from detail plan')
    source_nodes = {n['source_id']: n for n in manifest['nodes']}
    expected_uvs = {(identity, record['uv_layer']): vegetation_uv_scale(record['role'], source_nodes[identity]['bounds_world'], sources[record['role']]['tile_m'])
                   for record in plan['materials'] if record['uv_layer'] for identity in record['source_node_ids']}
    if set(expected_uvs) != {(r['source_id'], r['name']) for r in report['added_uv_layers']}:
        errors.append('Added UV1 inventory differs from vegetation plan')
    for record in report['added_uv_layers']:
        scale = expected_uvs.get((record['source_id'], record['name']))
        if scale is None or record.get('scale') != scale or record.get('offset') != [0, 0]:
            errors.append(f'{record["source_id"]}: UV1 scale/offset differs from independent physical-scale plan')
    files = {(item['role'], item['channel']): item for item in report['files']}
    wanted = {(r['role'], c) for r in intended.values()
              for c in (('color', 'normal', 'orm') if r['kind'] == 'natural' else ('normal', 'orm'))}
    if len(files) != len(report['files']) or set(files) != wanted:
        errors.append('Detail image role/channel inventory differs from plan')
    new_images = set(actual['images']) - set(report['before']['images'])
    if {item['image_name'] for item in files.values()} != new_images:
        errors.append('New packed image inventory differs from declared detail files')
    for (role, channel), item in files.items():
        image = bpy.data.images.get(item['image_name'])
        if image is None:
            errors.append(f'{role}/{channel}: declared packed image missing'); continue
        sha = hashlib.sha256(bytes(image.packed_file.data)).hexdigest() if image.packed_file else None
        if sha != item['sha256'] or list(image.size) != item['size']:
            errors.append(f'{role}/{channel}: packed master differs from declared image bytes/dimensions')
        if image.colorspace_settings.name != ('sRGB' if channel == 'color' else 'Non-Color'):
            errors.append(f'{role}/{channel}: incorrect image color space')
        if image.get('detail_role') != role or image.get('detail_channel') != channel:
            errors.append(f'{role}/{channel}: image role metadata differs')
        for tier in ('mobile', 'desktop'):
            if image.get('detail_' + tier + '_size') != item[tier + '_size']:
                errors.append(f'{role}/{channel}: {tier} delivery size metadata differs')
        path = (REPO / item['path']).resolve()
        if not path.is_relative_to((REPO / 'assets/textures/baked/natural_detail').resolve()) or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != sha:
            errors.append(f'{role}/{channel}: packed image differs from retained baked file')

    def input_node(socket, kind, output=None):
        if len(socket.links) != 1:
            return None
        link = socket.links[0]
        return link.from_node if link.from_node.bl_idname == kind and (output is None or link.from_socket.name == output) else None

    palette = []
    for identity, record in intended.items():
        material = _material(identity); shader = _principled(material)
        change = changes.get(identity, {})
        allowed_defaults = {'Roughness', 'Base Color'} if record['role'] in {'bark', 'foliage'} else {'Roughness'}
        if any(item['socket_identifier'] not in allowed_defaults for item in change.get('original_defaults', [])):
            errors.append(f'{identity}: declared default changes exceed this material role')
        if change.get('original_images') and record['role'] != 'grass':
            errors.append(f'{identity}: only the grass source color image may be replaced')
        old_graph = report['before']['material_graphs'][identity]
        new_graph = actual['material_graphs'][identity]
        branches = {'Normal', 'Roughness'} | ({'Base Color'} if record['kind'] == 'natural' else set())
        old_links = [link for link in old_graph['links'] if link[2] == shader.name and link[3] not in branches]
        new_links = [link for link in new_graph['links'] if link[2] == shader.name and link[3] not in branches]
        if old_links != new_links:
            errors.append(f'{identity}: protected shader input links differ for this material role')
        normal = input_node(shader.inputs['Normal'], 'ShaderNodeNormalMap', 'Normal')
        tex = input_node(normal.inputs['Color'], 'ShaderNodeTexImage', 'Color') if normal else None
        expected_image = files.get((record['role'], 'normal'), {}).get('image_name')
        if not normal or not tex or not tex.image or tex.image.name != expected_image or normal.space != 'TANGENT' or normal.uv_map != (record['uv_layer'] or ''):
            errors.append(f'{identity}: normal branch image/UV/tangent-space differs from plan')
        if normal and abs(normal.inputs['Strength'].default_value - record['normal_strength']) > 1e-6:
            errors.append(f'{identity}: normal strength differs from plan')
        split = input_node(shader.inputs['Roughness'], 'ShaderNodeSeparateColor', 'Green')
        orm = input_node(split.inputs['Color'], 'ShaderNodeTexImage', 'Color') if split else None
        if not split or split.mode != 'RGB' or not orm or not orm.image or orm.image.name != files.get((record['role'], 'orm'), {}).get('image_name'):
            errors.append(f'{identity}: roughness branch/channel/image differs from plan')
        if abs(shader.inputs['Roughness'].default_value - record['roughness_factor']) > 1e-6 or abs(shader.inputs['Metallic'].default_value - record['metallic_factor']) > 1e-6:
            errors.append(f'{identity}: roughness/metallic factor differs from plan')
        if tex and orm:
            a, b = tex.inputs['Vector'], orm.inputs['Vector']
            def vector_binding(socket):
                return [(link.from_node.name, link.from_socket.identifier) for link in socket.links]
            if vector_binding(a) != vector_binding(b) or not a.links:
                errors.append(f'{identity}: normal and ORM vector inputs differ or are implicit')
            if record['uv_layer']:
                uv = input_node(a, 'ShaderNodeUVMap', 'UV')
                if not uv or uv.uv_map != record['uv_layer']:
                    errors.append(f'{identity}: detail maps do not use the planned UV1')
            else:
                color_node = input_node(shader.inputs['Base Color'], 'ShaderNodeTexImage', 'Color')
                source_binding = vector_binding(color_node.inputs['Vector']) if color_node else None
                explicit_uv0 = input_node(a, 'ShaderNodeTexCoord', 'UV')
                if not color_node or (source_binding and vector_binding(a) != source_binding) or (not source_binding and (not explicit_uv0 or explicit_uv0.from_instancer)):
                    errors.append(f'{identity}: detail maps differ from the retained base-color UV0 mapping')
        if record['kind'] == 'natural':
            color = input_node(shader.inputs['Base Color'], 'ShaderNodeTexImage', 'Color')
            if not color or not color.image or color.image.name != files.get((record['role'], 'color'), {}).get('image_name'):
                errors.append(f'{identity}: natural color image binding differs from plan')
            else:
                from refined_maps import pixels
                old_shader = next(n for n in old_graph['nodes'] if n['name'] == shader.name)
                original_image = change.get('original_images', [])
                old_pixels = pixels(bpy.data.images[original_image[0]['image_name']]) if original_image else None
                metric = natural_palette_metrics(pixels(color.image), old_pixels, old_shader['inputs']['Base Color'][:3])
                palette.append({'source_id': identity, 'role': record['role'], 'image_name': color.image.name,
                                'packed_sha256': actual['images'][color.image.name]['packed_sha256'], **metric})
                if not metric['passed']:
                    errors.append(f'{identity}: natural color palette or opacity differs from source')
    return palette


@contextmanager
def predecessor_projection(report, actual):
    import bpy
    from prepare_scene import source_objects
    saved_layers, saved_frame = _layer_state(), bpy.context.scene.frame_current
    uv_backups, modified_materials, node_ui, node_orders, active_nodes = [], [], {}, {}, {}
    try:
        for record in report['changes']:
            identity = record['source_id']; tree = _material(identity).node_tree
            modified_materials.append(identity)
            node_orders[identity] = [node.name for node in tree.nodes]
            active_nodes[identity] = tree.nodes.active.name if tree.nodes.active else None
            for name in record['added_node_names']:
                node = tree.nodes[name]
                node_ui[(identity, name)] = {'label': node.label, 'location': tuple(node.location),
                    'width': node.width, 'hide': node.hide, 'select': node.select,
                    'use_custom_color': node.use_custom_color, 'color': tuple(node.color),
                    'custom': dict(node.items())}
                tree.nodes.remove(node)
            for item in record.get('original_defaults', []):
                _socket(tree.nodes[item['node_name']], item['socket_identifier'], item.get('direction', 'INPUT')).default_value = item['value']
            for item in record.get('original_images', []):
                tree.nodes[item['node_name']].image = bpy.data.images[item['image_name']]
            _links(tree, record['original_links'])
        objects = source_objects(); seen = set()
        for record in report['added_uv_layers']:
            mesh = objects[record['source_id']].data; key = (mesh.as_pointer(), record['name'])
            if key in seen:
                continue
            seen.add(key)
            layer = mesh.uv_layers[record['name']]
            uv_backups.append((mesh, record['name'], [list(v.uv) for v in layer.data], mesh.uv_layers.active_index,
                               [(uv.name, uv.active_render, uv.active_clone) for uv in mesh.uv_layers]))
            mesh.uv_layers.remove(layer)
        yield
    finally:
        for mesh, name, values, index, flags in uv_backups:
            layer = mesh.uv_layers.new(name=name)
            for item, value in zip(layer.data, values):
                item.uv = value
            for label, render, clone in flags:
                mesh.uv_layers[label].active_render = render; mesh.uv_layers[label].active_clone = clone
            mesh.uv_layers.active_index = index
        for identity in modified_materials:
            tree = _material(identity).node_tree; graph = actual['material_graphs'][identity]
            records = {record['name']: record for record in graph['nodes']}
            # The legacy data fingerprint intentionally retains insertion order.
            # Recreate the appended detail nodes in their actual original order,
            # not the alphabetical order of the diagnostic graph snapshot.
            for name in node_orders[identity]:
                record = records[name]
                node = tree.nodes.get(record['name'])
                if node is None:
                    node = tree.nodes.new(record['type']); node.name = record['name']
                    for key, value in record['properties'].items():
                        if not node.bl_rna.properties[key].is_readonly:
                            setattr(node, key, value)
                    ui = node_ui[(identity, record['name'])]
                    for key, value in ui.items():
                        if key != 'custom':
                            setattr(node, key, value)
                    for key, value in ui['custom'].items():
                        node[key] = value
                if record.get('image'):
                    node.image = bpy.data.images[record['image']['name']]
                for direction, field in (('INPUT', 'inputs'), ('OUTPUT', 'outputs')):
                    for identifier, value in record[field].items():
                        socket = _socket(node, identifier, direction)
                        if value is not None and hasattr(socket, 'default_value'):
                            socket.default_value = value
            _links(tree, graph['links'])
            tree.nodes.active = tree.nodes.get(active_nodes[identity]) if active_nodes[identity] else None
        bpy.context.scene.frame_set(saved_frame); _restore_layers(saved_layers)


def check(manifest, report=None, predecessor_proof=None):
    import bpy
    from check_refined_scene import check as check_previous
    from check_prepared_scene import check_style_membership
    embedded = json.loads(bpy.data.texts['scene.detail.json'].as_string())
    if report is not None and report != embedded:
        raise ValueError('Supplied detail report differs from embedded stage')
    report = embedded
    if report.get('source_sha256') != manifest['source_sha256']:
        raise ValueError('Detail source HTML hash differs')
    reused_previous = None
    if predecessor_proof is not None:
        candidate_sha = hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
        reused_previous = validate_predecessor_proof(predecessor_proof, candidate_sha, manifest['source_sha256'])
    actual = capture_detail_state(); errors = []
    if actual != report['expected']:
        errors.extend(f'Reopened detailed {key} differs from expected saved state' for key in set(actual) | set(report['expected']) if actual.get(key) != report['expected'].get(key))
    errors.extend(validate_transition(report['before'], report['expected'], report['changes'], report['added_uv_layers']))
    palette = validate_plan(manifest, report, actual, errors)
    membership = check_style_membership(manifest, errors)
    objects = {o.get('source_id'): o for o in bpy.context.scene.objects if o.get('source_id')}
    for record in report['added_uv_layers']:
        obj = objects[record['source_id']]; layer = obj.data.uv_layers[record['name']]
        if 'scale' in record:
            scale, offset = record['scale'], record.get('offset', [0, 0])
            for base, detail in zip(obj.data.uv_layers[0].data, layer.data):
                if any(abs(detail.uv[i] - (base.uv[i] * scale[i] + offset[i])) > 2e-5 for i in range(2)):
                    errors.append(f'{record["source_id"]}: UV1 differs from declared UV0 affine mapping'); break
    for change in report['changes']:
        material = _material(change['source_id'])
        users = [o for o in objects.values() if o.type == 'MESH' and material in list(o.data.materials)]
        for name in change['added_node_names']:
            node = material.node_tree.nodes[name]
            if node.bl_idname == 'ShaderNodeUVMap' and any(node.uv_map not in o.data.uv_layers for o in users):
                errors.append(f'{change["source_id"]}: detail UVMap is missing from a shared material user')
    previous = None
    if not errors:
        try:
            with predecessor_projection(report, actual):
                projected = capture_detail_state()
                # New packed images remain retained but disconnected during projection.
                projected['images'] = {name: projected['images'][name] for name in report['before']['images']}
                if projected != report['before']:
                    errors.extend(f'Projected {key} differs from immutable predecessor' for key in projected if projected[key] != report['before'].get(key))
                if not errors:
                    previous = reused_previous if reused_previous is not None else check_previous(manifest)
                    errors.extend(previous['errors'])
        except Exception as error:
            errors.append(f'Predecessor projection/check raised {type(error).__name__}: {error}')
        restored = capture_detail_state()
        restoration_differences = state_differences(actual, restored)
        if restoration_differences:
            errors.append('Validation failed to restore the detailed in-memory state')
    return {'schema_version': 1, 'passed': not errors, 'errors': errors, 'source_sha256': manifest['source_sha256'],
            'changed_materials': len(report['changes']), 'added_uv_layers': len(report['added_uv_layers']),
            'style_membership': membership, 'previous_refinement_contract': previous,
            'natural_palette': palette,
            'restoration_differences': locals().get('restoration_differences', []),
            'reused_predecessor_contract': reused_previous is not None,
            'scope': 'Exact saved detailed state; allowlisted material/UV1 changes; unchanged source geometry, UV0, slots, images, lights, styles and animations; predecessor checked through reversible in-memory projection.'}


def main():
    import bpy
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', default='build/extract/manifest.json')
    parser.add_argument('--detail-report')
    parser.add_argument('--reuse-predecessor-report', help='Exact-candidate report whose only failure was the fixed node-order restoration; old full predecessor must have passed')
    parser.add_argument('--report', '--output', dest='report', default='build/verify/detail-saved-report.json')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    path = Path(bpy.data.filepath); before = hashlib.sha256(path.read_bytes()).hexdigest()
    output = (REPO / args.report).resolve()
    if not output.is_relative_to((REPO / 'build').resolve()):
        raise ValueError('Detail validation output must remain under build/')
    proof_path = (REPO / args.reuse_predecessor_report).resolve() if args.reuse_predecessor_report else None
    if proof_path == output:
        raise ValueError('Preserve the predecessor evidence at a separate report path')
    proof_bytes = proof_path.read_bytes() if proof_path else None
    try:
        report = check(json.loads((REPO / args.manifest).read_text()), json.loads((REPO / args.detail_report).read_text()) if args.detail_report else None,
                       json.loads(proof_bytes) if proof_bytes else None)
    except Exception as error:
        report = {'passed': False, 'errors': [f'{type(error).__name__}: {error}']}
    report['blend_sha256'] = before
    if proof_path:
        report['predecessor_evidence'] = {'path': proof_path.relative_to(REPO).as_posix(),
            'sha256': hashlib.sha256(proof_bytes).hexdigest(), 'blend_sha256': before}
        if proof_path.read_bytes() != proof_bytes:
            report['passed'] = False; report['errors'].append('Predecessor evidence changed during verification')
    if hashlib.sha256(path.read_bytes()).hexdigest() != before:
        report['passed'] = False; report['errors'].append('Saved candidate bytes changed during read-only verification')
    output.parent.mkdir(parents=True, exist_ok=True); output.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({'passed': report['passed'], 'errors': report['errors'][:15], 'report': str(output)}), flush=True)
    if not report['passed']:
        raise RuntimeError('Saved detail scene validation failed')


if __name__ == '__main__':
    main()
