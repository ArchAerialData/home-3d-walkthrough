"""Validate the explicitly authorized foliage/branch geometry stage, read-only.

All source objects remain. Only the source-derived 86 foliage mesh datablocks
and ten associated trunk datablocks may change. Retained original mesh data
provides a reversible projection to the immutable preceding detail contract.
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
PREDECESSOR_SHA256 = '4fb2c4cf65f62db9c126fbaa763ecddc9a1f162f432d4bf7a7e56c49e3b2df11'
LEAF_MATERIAL = 'mat.source.000030'
BARK_MATERIAL = 'mat.source.000029'
BOTANICAL_MATERIAL = 'mat.botanical.shared'
BOTANICAL_OBJECT_KEYS = {'botanical_version', 'botanical_kind', 'botanical_triangles', 'botanical_bounds_gltf_json'}
ENVELOPE_TOLERANCE_M = 1e-4
MIN_EXTENT_RATIO = .95
MAX_TRIANGLES = 220000


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def _plain(value):
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    if hasattr(value, 'to_dict'):
        return _plain(value.to_dict())
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    return [_plain(item) for item in value]


def _object_key(obj):
    return obj.get('source_id') or 'helper:' + obj.name


def _mesh_data(mesh):
    attributes = {}
    for attribute in mesh.attributes:
        values = []
        for datum in attribute.data:
            key = next((key for key in ('value', 'vector', 'color') if hasattr(datum, key)), None)
            if key is None:
                raise ValueError(f'Unsupported mesh attribute {attribute.name}')
            values.append(_plain(getattr(datum, key)))
        attributes[attribute.name] = {'type': attribute.data_type, 'domain': attribute.domain, 'values': values}
    return {'vertices': [list(v.co) for v in mesh.vertices], 'edges': [list(e.vertices) for e in mesh.edges],
            'polygons': [[list(p.vertices), p.material_index, p.use_smooth] for p in mesh.polygons],
            'corner_normals': [list(n.vector) for n in mesh.corner_normals], 'attributes': attributes,
            'materials': [m.get('source_id', m.name) if m else None for m in mesh.materials],
            'uvs': [{'name': uv.name, 'values': [list(v.uv) for v in uv.data],
                     'render': uv.active_render, 'clone': uv.active_clone} for uv in mesh.uv_layers],
            'active_uv_index': mesh.uv_layers.active_index}


def capture_botanical_state():
    import bpy
    from check_detail_scene import capture_detail_state
    objects = list(bpy.context.scene.objects)
    return {'detail_state': capture_detail_state(),
            'mesh_bindings': {_object_key(o): o.data.name for o in objects if o.type == 'MESH'},
            'helper_meshes': {_object_key(o): _digest(_mesh_data(o.data)) for o in objects if o.type == 'MESH' and not o.get('source_id')},
            'object_properties': {o.name: {key: _plain(value) for key, value in o.items()} for o in objects},
            'scene_properties': {key: _plain(value) for key, value in bpy.context.scene.items()},
            'detail_text_sha256': hashlib.sha256(bpy.data.texts['scene.detail.json'].as_string().encode()).hexdigest()}


def source_plant_groups(manifest):
    """Derive runs from original inventory, never from the candidate's labels."""
    groups, current = [], None
    for index, node in enumerate(manifest['nodes']):
        if node.get('type') == 'Mesh' and node.get('material_ids') == [LEAF_MATERIAL]:
            if current is None:
                if not index or manifest['nodes'][index - 1].get('material_ids') != [BARK_MATERIAL]:
                    raise ValueError('Original foliage run lacks its immediately preceding bark trunk')
                current = {'trunk_id': manifest['nodes'][index - 1]['source_id'], 'foliage_ids': []}
                groups.append(current)
            current['foliage_ids'].append(node['source_id'])
        else:
            current = None
    if len(groups) != 10 or sum(len(g['foliage_ids']) for g in groups) != 86 or sorted(len(g['foliage_ids']) for g in groups) != [5] + [9] * 9:
        raise ValueError('Original botanical inventory differs from authorized five tree/81 indoor lobes and ten trunks')
    return groups


def envelope_metrics(original, replacement, *, require_coverage=True):
    """Absolute world-envelope containment and relative span coverage."""
    old_min, old_max, new_min, new_max = (b[k] for b, k in ((original, 'min'), (original, 'max'), (replacement, 'min'), (replacement, 'max')))
    if any(len(a) != 3 or any(not math.isfinite(v) for v in a) for a in (old_min, old_max, new_min, new_max)):
        raise ValueError('Bounds must contain three finite coordinates')
    if any(old_min[i] > old_max[i] or new_min[i] > new_max[i] for i in range(3)):
        raise ValueError('Bounds are inverted')
    expansion = max(0, *(old_min[i] - new_min[i] for i in range(3)), *(new_max[i] - old_max[i] for i in range(3)))
    ratios = [(new_max[i] - new_min[i]) / (old_max[i] - old_min[i]) if old_max[i] > old_min[i] else 1 for i in range(3)]
    coverage = all((new_max[i] - new_min[i]) + ENVELOPE_TOLERANCE_M >= MIN_EXTENT_RATIO * (old_max[i] - old_min[i]) for i in range(3))
    return {'passed': expansion <= ENVELOPE_TOLERANCE_M and (coverage or not require_coverage),
            'max_expansion_m': expansion, 'extent_ratios': ratios, 'coverage_required': require_coverage}


def _strip_additions(state, material_ids, image_names):
    result = json.loads(json.dumps(state))
    for key in material_ids:
        for records in (result['fixed_state']['materials'], result['material_graphs'], result['data_fingerprints']['materials']):
            records.pop(key, None)
    for name in image_names:
        result['images'].pop(name, None)
    return result


def validate_transition(before, expected, changes, groups, added_material_ids, added_image_names):
    """An expected snapshot cannot authorize changes outside the finite scope."""
    errors = []
    allowed = {identity for g in groups for identity in [g['trunk_id'], *g['foliage_ids']]}
    by_id = {record['source_id']: record for record in changes}
    if len(by_id) != len(changes) or set(by_id) != allowed:
        errors.append('Changed mesh inventory differs from the 96 authorized source IDs')
    if added_material_ids != [BOTANICAL_MATERIAL] or len(added_image_names) != 3 or len(set(added_image_names)) != 3 or any(not name.startswith('botanical.') for name in added_image_names):
        errors.append('Only one botanical material and three explicitly named botanical images may be added')
    old = before['detail_state']; new = expected['detail_state']
    if set(new['material_graphs']) - set(old['material_graphs']) != set(added_material_ids) or set(new['images']) - set(old['images']) != set(added_image_names):
        errors.append('Actual material/image additions differ from declared botanical additions')
    for name in added_image_names:
        image = new['images'].get(name, {})
        if not image.get('packed_sha256') or any(image.get(key) is not None for key in ('source_image_id', 'pbr_profile', 'refinement_kind')):
            errors.append(f'{name}: botanical image is unpacked or impersonates a protected source image')
    projected = _strip_additions(new, added_material_ids, added_image_names)
    for key in old:
        if key in ('mesh_guards', 'data_fingerprints'):
            continue
        if old[key] != projected.get(key):
            errors.append(f'Protected detail_state.{key} changed')
    if old['data_fingerprints']['materials'] != projected['data_fingerprints']['materials']:
        errors.append('Original material fingerprints changed')
    for key in ('mesh_guards',):
        if set(old[key]) != set(new[key]):
            errors.append('Source mesh inventory changed')
        for identity, record in old[key].items():
            if identity not in allowed and record != new[key].get(identity):
                errors.append(f'{identity}: protected mesh/UV/normals changed')
    if set(old['data_fingerprints']['meshes']) != set(new['data_fingerprints']['meshes']):
        errors.append('Source geometry fingerprint inventory changed')
    for identity, fingerprint in old['data_fingerprints']['meshes'].items():
        if identity not in allowed and fingerprint != new['data_fingerprints']['meshes'].get(identity):
            errors.append(f'{identity}: protected geometry/material assignment changed')
    if before['helper_meshes'] != expected['helper_meshes'] or before['detail_text_sha256'] != expected['detail_text_sha256']:
        errors.append('Protected helper geometry or embedded detail contract changed')
    if set(before['mesh_bindings']) != set(expected['mesh_bindings']):
        errors.append('Mesh object binding inventory changed')
    for identity, binding in before['mesh_bindings'].items():
        if identity in allowed:
            record = by_id.get(identity, {})
            if record.get('original_mesh_name') != binding or record.get('replacement_mesh_name') != expected['mesh_bindings'].get(identity) or binding == expected['mesh_bindings'].get(identity):
                errors.append(f'{identity}: original/replacement datablock bindings differ from declaration')
        elif expected['mesh_bindings'].get(identity) != binding:
            errors.append(f'{identity}: protected mesh datablock binding changed')
    names_to_id = {name: item.get('source_id') for name, item in old['fixed_state']['objects'].items()}
    if set(before['object_properties']) != set(expected['object_properties']):
        errors.append('Object property inventory changed')
    for name, props in before['object_properties'].items():
        after = dict(expected['object_properties'].get(name, {}))
        if names_to_id.get(name) in allowed:
            for key in BOTANICAL_OBJECT_KEYS:
                after.pop(key, None)
        if props != after:
            errors.append(f'{name}: original object metadata changed')
    scene = dict(expected['scene_properties']); scene.pop('botanical_version', None)
    if before['scene_properties'] != scene:
        errors.append('Original scene metadata changed')
    return errors


@contextmanager
def original_mesh_projection(report):
    import bpy
    objects = {o.get('source_id'): o for o in bpy.context.scene.objects if o.get('source_id')}
    changed = []
    try:
        for record in report['changes']:
            obj = objects[record['source_id']]
            changed.append((obj, obj.data))
            obj.data = bpy.data.meshes[record['original_mesh_name']]
        bpy.context.view_layer.update()
        yield
    finally:
        for obj, data in changed:
            obj.data = data
        bpy.context.view_layer.update()


def _bounds(points):
    values = list(points)
    if not values:
        raise ValueError('Mesh must contain vertices')
    return {'min': [min(point[i] for point in values) for i in range(3)],
            'max': [max(point[i] for point in values) for i in range(3)]}


def _union(bounds):
    return {'min': [min(item['min'][i] for item in bounds) for i in range(3)],
            'max': [max(item['max'][i] for item in bounds) for i in range(3)]}


def _bounds_error(a, b):
    return max(abs(a[key][i] - b[key][i]) for key in ('min', 'max') for i in range(3))


def canonical_matrix(obj, cache=None):
    """Use stored local transforms, independent of inactive view-layer caches."""
    cache = {} if cache is None else cache
    if obj.name not in cache:
        cache[obj.name] = (canonical_matrix(obj.parent, cache) @ obj.matrix_parent_inverse @ obj.matrix_basis
                           if obj.parent else obj.matrix_basis.copy())
    return cache[obj.name]


def _trunk_prefix_errors(original, replacement):
    errors = []
    old, new = _mesh_data(original), _mesh_data(replacement)
    for key in ('vertices', 'polygons', 'corner_normals'):
        if new[key][:len(old[key])] != old[key]:
            errors.append(f'Original trunk {key} no longer form an exact retained prefix')
    if old['materials'] != new['materials'] or new['materials'] != [BARK_MATERIAL]:
        errors.append('Trunk material slots differ from original bark')
    if len(old['uvs']) != len(new['uvs']) or old['active_uv_index'] != new['active_uv_index']:
        errors.append('Trunk UV layer inventory/active index changed')
    for a, b in zip(old['uvs'], new['uvs']):
        if {k:v for k,v in a.items() if k != 'values'} != {k:v for k,v in b.items() if k != 'values'} or b['values'][:len(a['values'])] != a['values']:
            errors.append(f'Original trunk UV loops changed: {a["name"]}')
    # Existing color/custom attributes must retain their original domain prefix.
    for name, a in old['attributes'].items():
        b = new['attributes'].get(name, {})
        if a['type'] != b.get('type') or a['domain'] != b.get('domain') or b.get('values', [])[:len(a['values'])] != a['values']:
            errors.append(f'Original trunk attribute changed: {name}')
    return errors


def check(manifest, report=None):
    import bpy
    from check_detail_scene import capture_detail_state, state_differences
    from check_prepared_scene import check_style_membership
    from walkthrough.units import html_to_blender, blender_to_gltf
    embedded = json.loads(bpy.data.texts['scene.botanical.json'].as_string())
    if report is not None and report != embedded:
        raise ValueError('Supplied botanical report differs from embedded contract')
    report = embedded; errors = []
    if bpy.app.version[:2] != (5, 3) or bpy.context.scene.unit_settings.scale_length != 1:
        errors.append('Pinned Blender version or meter unit scale differs')
    if report['predecessor_blend_sha256'] != PREDECESSOR_SHA256 or report['source_sha256'] != manifest['source_sha256']:
        raise ValueError('Botanical predecessor/source identity differs from verified production')
    groups = source_plant_groups(manifest)
    actual = capture_botanical_state()
    differences = state_differences(report['expected'], actual)
    if differences:
        errors.append('Reopened botanical state differs from frozen expected state')
    errors += validate_transition(report['before'], report['expected'], report['changes'], groups,
                                  report['added_material_ids'], report['added_image_names'])
    immutable_detail = json.loads(bpy.data.texts['scene.detail.json'].as_string())
    if report['before']['detail_state'] != immutable_detail['expected']:
        errors.append('Botanical input state differs from immutable predecessor detail state')
    membership = check_style_membership(manifest, errors)
    files = {item['image_name']: item for item in report['files']}
    if len(files) != 3 or len(files) != len(report['files']) or set(files) != set(report['added_image_names']) or {item['channel'] for item in files.values()} != {'color', 'normal', 'orm'}:
        errors.append('Botanical master file/channel inventory differs')
    for name, item in files.items():
        image = bpy.data.images.get(name)
        if image is None or not image.packed_file:
            errors.append(f'{name}: packed botanical master missing'); continue
        packed_sha = hashlib.sha256(bytes(image.packed_file.data)).hexdigest()
        path = (REPO / item['path']).resolve()
        if packed_sha != item['sha256'] or list(image.size) != item['size']:
            errors.append(f'{name}: packed master hash/dimensions differ from declaration')
        if not path.is_relative_to((REPO / 'assets/textures/baked/botanical').resolve()) or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != packed_sha:
            errors.append(f'{name}: retained baked file differs from packed master')
        if image.colorspace_settings.name != ('sRGB' if item['channel'] == 'color' else 'Non-Color'):
            errors.append(f'{name}: botanical map color space differs')
    objects = {o.get('source_id'): o for o in bpy.context.scene.objects if o.get('source_id')}
    source_nodes = {n['source_id']: n for n in manifest['nodes']}
    changed = {r['source_id']: r for r in report['changes']}
    if {g['trunk_id']: g['foliage_ids'] for g in report['plant_groups']} != {g['trunk_id']: g['foliage_ids'] for g in groups}:
        errors.append('Declared whole-plant groups differ from original inventory')
    old_bounds, new_bounds, rows, matrix_cache = {}, {}, [], {}
    total_triangles = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objects.values() if o.type == 'MESH')
    all_triangles = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.context.scene.objects if o.type == 'MESH')
    if len([o for o in objects.values() if o.type == 'MESH']) != 1786 or all_triangles >= MAX_TRIANGLES:
        errors.append('Source mesh count or botanical triangle budget differs')
    for identity, record in changed.items():
        obj = objects[identity]; original = bpy.data.meshes.get(record['original_mesh_name'])
        if original is None or original == obj.data:
            errors.append(f'{identity}: distinct retained original mesh is missing'); continue
        world = canonical_matrix(obj, matrix_cache)
        old_bounds[identity] = _bounds(world @ v.co for v in original.vertices)
        new_bounds[identity] = _bounds(world @ v.co for v in obj.data.vertices)
        source = source_nodes[identity]['bounds_world']
        baseline = _bounds(html_to_blender(point) for point in (source['min'], source['max']))
        if _bounds_error(old_bounds[identity], baseline) > ENVELOPE_TOLERANCE_M:
            errors.append(f'{identity}: retained mesh envelope differs from authoritative source')
        if _bounds_error(old_bounds[identity], record['original_bounds_world_m']) > 1e-7 or _bounds_error(new_bounds[identity], record['new_bounds_world_m']) > 1e-7:
            errors.append(f'{identity}: declared world bounds do not match actual vertices')
        triangles = sum(len(p.vertices) - 2 for p in obj.data.polygons)
        if triangles != record['triangles'] or obj.get('botanical_triangles') != triangles:
            errors.append(f'{identity}: declared triangle count differs')
        expected_kind = 'trunk' if any(g['trunk_id'] == identity for g in groups) else 'tree' if source_nodes[identity]['style_id'] is None else 'indoor'
        if record['kind'] != expected_kind or obj.get('botanical_kind') != expected_kind or obj.get('botanical_version') != 1:
            errors.append(f'{identity}: botanical kind/version differs')
        mats = [m.get('source_id', m.name) if m else None for m in obj.data.materials]
        desired = [BARK_MATERIAL] if expected_kind == 'trunk' else [BOTANICAL_MATERIAL]
        if mats != desired or record['material_ids'] != desired or any(p.material_index != 0 for p in obj.data.polygons):
            errors.append(f'{identity}: botanical material assignments differ')
        if expected_kind == 'trunk':
            errors += [f'{identity}: {e}' for e in _trunk_prefix_errors(original, obj.data)]
        else:
            metric = envelope_metrics(old_bounds[identity], new_bounds[identity])
            if not metric['passed']:
                errors.append(f'{identity}: foliage envelope expands or shrinks beyond allowance')
        gltf_bounds = _bounds(blender_to_gltf(point) for point in (new_bounds[identity]['min'], new_bounds[identity]['max']))
        if _bounds_error(gltf_bounds, json.loads(obj['botanical_bounds_gltf_json'])) > 1e-7:
            errors.append(f'{identity}: runtime glTF bounds metadata differs')
        if not all(math.isfinite(v) for vertex in obj.data.vertices for v in vertex.co) or any(len(p.vertices) != 3 for p in obj.data.polygons):
            errors.append(f'{identity}: replacement must contain finite triangle geometry')
        rows.append({'source_id': identity, 'kind': expected_kind, 'original_bounds_world_m': old_bounds[identity],
                     'new_bounds_world_m': new_bounds[identity], 'triangles': triangles})
    group_rows = []
    for group in groups:
        ids = [group['trunk_id'], *group['foliage_ids']]
        if any(identity not in old_bounds for identity in ids):
            continue
        old = _union([old_bounds[i] for i in ids]); new = _union([new_bounds[i] for i in ids])
        declared = next(g for g in report['plant_groups'] if g['trunk_id'] == group['trunk_id'])
        if _bounds_error(old, declared['original_bounds_world_m']) > 1e-7:
            errors.append(f'{group["trunk_id"]}: declared whole-plant source envelope differs')
        metric = envelope_metrics(old, new)
        if not metric['passed'] or not envelope_metrics(old, new_bounds[group['trunk_id']], require_coverage=False)['passed']:
            errors.append(f'{group["trunk_id"]}: whole-plant/branch envelope exceeds allowance')
        group_rows.append({**group, 'original_bounds_world_m': old, 'new_bounds_world_m': new, **metric})
    for mat in bpy.data.materials:
        if mat.get('source_id', mat.name) in report['added_material_ids']:
            users = {o.get('source_id') for o in bpy.context.scene.objects if o.type == 'MESH' and mat in list(o.data.materials)}
            wanted = {i for g in groups for i in g['foliage_ids']}
            if users != wanted:
                errors.append('New botanical material is assigned outside the 86 foliage replacements')
            from check_material_scene import _principled
            shader = _principled(mat)
            output = next(n for n in mat.node_tree.nodes if n.bl_idname == 'ShaderNodeOutputMaterial' and n.is_active_output)
            if output.inputs['Displacement'].is_linked:
                errors.append('Botanical material must not add undisclosed displacement')
    projection_differences, restoration_differences = [], []
    if not errors:
        with original_mesh_projection(report):
            projected = _strip_additions(capture_detail_state(), report['added_material_ids'], report['added_image_names'])
            projection_differences = state_differences(immutable_detail['expected'], projected)
            if projection_differences:
                errors.append('Retained original mesh projection differs from immutable predecessor')
        restoration_differences = state_differences(actual, capture_botanical_state())
        if restoration_differences:
            errors.append('Botanical validator did not restore the complete in-memory state')
    return {'schema_version': 1, 'passed': not errors, 'errors': errors, 'source_sha256': manifest['source_sha256'],
            'predecessor_blend_sha256': PREDECESSOR_SHA256, 'style_membership': membership,
            'expected_state_differences': differences, 'projection_differences': projection_differences,
            'restoration_differences': restoration_differences, 'source_meshes': 1786,
            'source_triangles': total_triangles, 'all_mesh_triangles': all_triangles, 'protected_source_meshes': 1690,
            'botanical': {'version': 1, 'modified_source_ids': sorted(changed), 'objects': rows, 'plant_groups': group_rows},
            'limits': {'max_expansion_m': ENVELOPE_TOLERANCE_M, 'minimum_extent_ratio': MIN_EXTENT_RATIO, 'all_mesh_triangle_ceiling_exclusive': MAX_TRIANGLES}}


def main():
    import bpy
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', default='build/extract/manifest.json')
    parser.add_argument('--botanical-report')
    parser.add_argument('--report', '--output', dest='report', default='build/verify/botanical-saved-report.json')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    saved = Path(bpy.data.filepath); before = hashlib.sha256(saved.read_bytes()).hexdigest()
    output = (REPO / args.report).resolve()
    if not output.is_relative_to((REPO / 'build').resolve()):
        raise ValueError('Validation report must remain under build/')
    try:
        result = check(json.loads((REPO / args.manifest).read_text()), json.loads((REPO / args.botanical_report).read_text()) if args.botanical_report else None)
    except Exception as error:
        result = {'passed': False, 'errors': [f'{type(error).__name__}: {error}']}
    result['blend_sha256'] = before
    if hashlib.sha256(saved.read_bytes()).hexdigest() != before:
        result['passed'] = False; result['errors'].append('Read-only botanical check changed saved bytes')
    output.parent.mkdir(parents=True, exist_ok=True); output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'passed': result['passed'], 'errors': result['errors'][:20], 'report': str(output)}), flush=True)
    if not result['passed']:
        raise RuntimeError('Botanical scene validation failed')


if __name__ == '__main__':
    main()
