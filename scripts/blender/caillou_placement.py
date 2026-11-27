"""Author/reopen-check Caillou-only furniture placements; export transforms, no GLB."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys

DIRECTORY = Path(__file__).resolve().parent
sys.path.insert(0, str(DIRECTORY))
from caillou_variant import REPO, HOUSE, HOUSE_SHA, sha, write, canonical_matrix, geometry_record, object_bounds
from walkthrough.caillou import (CHAIR_ROOT_SOURCE_ID, CHAIR_SOURCE_IDS, TABLE_SOURCE_IDS, LAMP_SOURCE_IDS,
    REMOVED_FURNITURE_SOURCE_IDS, furniture_translation_plan_html, bounds, bounds_overlap)
from walkthrough.units import html_to_blender, blender_to_gltf, blender_to_html

OUT = REPO / 'build/caillou'
BLEND = REPO / 'source/blender/caillou-placement.blend'
TV_BLEND = REPO / 'source/blender/caillou-tv.blend'
TV_GLB = OUT / 'caillou-tv.glb'


def union_boxes(boxes):
    return bounds(p for box in boxes for p in (box['min'], box['max']))


def digest_value(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def material_record(material):
    from check_refined_scene import _node_tree_state
    return digest_value({'name': material.name, 'source_id': material.get('source_id'),
        'diffuse_color': list(material.diffuse_color), 'use_backface_culling': material.use_backface_culling,
        'graph': _node_tree_state(material.node_tree)})


def verify_loaded(contract):
    import bpy
    errors = []
    source = {o.get('source_id'): o for o in bpy.context.scene.objects}
    expected = {sid for plan in contract['placementOverrides'] for sid in [plan['rootSourceId'], *plan['meshSourceIds']]}
    if set(source) != expected:
        errors.append('Placement scene inventory differs from the six authorized roots and fifteen mesh components')
    for row in contract['meshes']:
        obj = source.get(row['source_id'])
        if obj is None:
            errors.append('Missing ' + row['source_id']); continue
        if (obj.parent.get('source_id') if obj.parent else None) != row['placement_parent_id']:
            errors.append('Placement component hierarchy changed: ' + obj.name)
        if geometry_record(obj.data) != row['geometry_uv_sha256']:
            errors.append('Mesh/normal/UV changed: ' + obj.name)
        if [list(v) for v in obj.matrix_basis] != row['matrix_basis']:
            errors.append('Saved local transform changed: ' + obj.name)
        if [m.get('source_id') for m in obj.data.materials] != row['material_ids']:
            errors.append('Material slots changed: ' + obj.name)
        actual = object_bounds(obj, blender_to_gltf)
        if max(abs(actual[k][i] - row['bounds'][k][i]) for k in ('min', 'max') for i in range(3)) > 1e-6:
            errors.append('Placed bounds changed: ' + obj.name)
    for row in contract['roots']:
        obj = source.get(row['source_id'])
        if obj is None or [list(v) for v in canonical_matrix(obj)] != row['matrix_world']:
            errors.append('Authored root transform changed: ' + row['source_id'])
    materials = {m.get('source_id'): m for obj in source.values() if obj.type == 'MESH' for m in obj.data.materials}
    if {sid: material_record(m) for sid, m in materials.items()} != contract['materials']:
        errors.append('Shader/packed image data changed')
    for key, path in [('house', HOUSE), ('tv_blend', TV_BLEND), ('tv_glb', TV_GLB)]:
        if sha(path) != contract['protected_artifacts'][key]['sha256']:
            errors.append('Protected artifact changed: ' + key)
    return {'passed': not errors, 'errors': errors, 'source_meshes': len(contract['meshes']),
        'geometry_materials_unchanged': not errors, 'placementOverrides': contract['placementOverrides'],
        'removedSourceIds': contract['removedSourceIds'], 'house_sha256': sha(HOUSE),
        'console_centering': contract['console_centering'], 'clearance': contract['clearance'],
        'bottle_support': contract['bottle_support']}


def build():
    import bpy
    from mathutils import Vector
    if bpy.app.version[:2] != (5, 3):
        raise RuntimeError('Blender 5.3 required')
    if sha(HOUSE) != HOUSE_SHA:
        raise RuntimeError('Unexpected source house')
    protected = {key: {'path': path.relative_to(REPO).as_posix(), 'sha256': sha(path)}
                 for key, path in [('house', HOUSE), ('tv_blend', TV_BLEND), ('tv_glb', TV_GLB)]}
    bpy.ops.wm.open_mainfile(filepath=str(HOUSE))
    source = {o.get('source_id'): o for o in bpy.context.scene.objects if o.get('source_id')}
    if {o.get('source_id') for o in source[CHAIR_ROOT_SOURCE_ID].children_recursive} != set(CHAIR_SOURCE_IDS):
        raise RuntimeError('Chair descendant inventory differs')
    manifest = json.loads((REPO / 'build/extract/manifest.json').read_text())
    group = next(n for n in manifest['nodes'] if n['source_id'] == CHAIR_ROOT_SOURCE_ID)
    if group['position'] != [9.6, 0, 7.4]:
        raise RuntimeError('Original chair anchor differs')
    scene = bpy.data.scenes.new('caillou.furniture.placement')
    scene.unit_settings.scale_length = 1
    placed = {}; rows = []; materials = {}; overrides = []; roots = []
    for plan in furniture_translation_plan_html():
        root_id = plan['rootSourceId']; original_root = source[root_id]
        root = original_root.copy(); root.parent = None
        before = canonical_matrix(original_root).copy(); after = before.copy()
        desired = Vector(html_to_blender(plan['translation_html_ft']))
        after.translation += desired; root.matrix_world = after
        root['presentation_id'] = 'caillou'; scene.collection.objects.link(root)
        if root.type == 'MESH':
            root.data = original_root.data.copy()
        placed[root_id] = root
        delta = canonical_matrix(root).translation - before.translation
        if max(abs(delta[i] - desired[i]) for i in range(3)) > 1e-6:
            raise RuntimeError('Authored translation differs from the requested furniture recipe')
        if max(abs(canonical_matrix(root)[i][j] - before[i][j]) for i in range(3) for j in range(3)) > 1e-7:
            raise RuntimeError('Root rotation/scale changed')
        roots.append({'source_id': root_id, 'original_matrix_world': [list(v) for v in before],
                      'matrix_world': [list(v) for v in canonical_matrix(root)],
                      'requested_translation_html_ft': plan['translation_html_ft']})
        plan_rows = []
        for sid in plan['meshSourceIds']:
            original = source[sid]
            if sid == root_id:
                obj = root
            else:
                obj = original.copy(); obj.data = original.data.copy(); obj.parent = root
                obj.matrix_parent_inverse = original.matrix_parent_inverse.copy()
                # Preserve exact transform RNA; decomposing the pillow matrix introduces an ULP.
                scene.collection.objects.link(obj); obj['presentation_id'] = 'caillou'
            placed[sid] = obj
            for material in original.data.materials:
                materials[material.get('source_id')] = material_record(material)
            row = {'source_id': sid, 'geometry_uv_sha256': geometry_record(original.data),
                   'original_matrix_basis': [list(v) for v in original.matrix_basis],
                   'matrix_basis': [list(v) for v in obj.matrix_basis],
                   'placement_parent_id': obj.parent.get('source_id') if obj.parent else None,
                   'material_ids': [m.get('source_id') for m in original.data.materials],
                   'originalBounds': object_bounds(original, blender_to_gltf),
                   'bounds': object_bounds(obj, blender_to_gltf)}
            rows.append(row); plan_rows.append(row)
        old_box = union_boxes([r['originalBounds'] for r in plan_rows])
        new_box = union_boxes([r['bounds'] for r in plan_rows])
        html_box = union_boxes([object_bounds(placed[sid], blender_to_html) for sid in plan['meshSourceIds']])
        delta_gltf = list(blender_to_gltf(delta))
        for row in plan_rows:
            if max(abs(row['bounds'][k][i] - row['originalBounds'][k][i] - delta_gltf[i])
                   for k in ('min', 'max') for i in range(3)) > 1e-6:
                raise RuntimeError('A component did not move by its declared translation')
        additional = []
        if plan['collider_id']:
            additional = [{'id': plan['collider_id'], 'bounds': [html_box['min'][0], html_box['max'][0],
                           html_box['min'][2], html_box['max'][2]], 'style_mask': 1}]
        overrides.append({'rootSourceId': root_id, 'meshSourceIds': plan['meshSourceIds'],
                          'translation': delta_gltf, 'originalBounds': old_box, 'bounds': new_box,
                          'colliderOverrides': [], 'additionalColliders': additional})

    # Check the three final furniture assemblies jointly against every visible
    # protected mesh. Whole-assembly AABBs make this proof conservative.
    assemblies = {'chair': CHAIR_SOURCE_IDS, 'table': TABLE_SOURCE_IDS, 'lamp': LAMP_SOURCE_IDS}
    boxes = {key: union_boxes([object_bounds(placed[sid]) for sid in ids]) for key, ids in assemblies.items()}
    moving = {sid for ids in assemblies.values() for sid in ids}
    active = {n['source_id'] for n in manifest['nodes'] if n['type'] == 'Mesh'
              and n.get('style_id') in (None, 'oxblood_olive') and n.get('visible', True)}
    protected_active = active - moving - set(REMOVED_FURNITURE_SOURCE_IDS)
    overlaps = []; supports = []
    for name, box in boxes.items():
        for sid in sorted(protected_active):
            if bounds_overlap(box, object_bounds(source[sid]), tolerance=1e-7):
                if sid == 'source.mesh.000114':
                    supports.append({'assembly': name, 'source_id': sid})
                else:
                    overlaps.append({'assembly': name, 'source_id': sid})
    for index, name in enumerate(boxes):
        for other in list(boxes)[index + 1:]:
            if bounds_overlap(boxes[name], boxes[other], tolerance=1e-7):
                overlaps.append({'assembly': name, 'other_assembly': other})
    if overlaps:
        raise RuntimeError('Furniture overlaps protected or moved bounds: ' + str(overlaps))
    def gap(a, b):
        return sum(max(0, b['min'][i] - a['max'][i], a['min'][i] - b['max'][i]) ** 2 for i in range(3)) ** .5
    bench = union_boxes([object_bounds(source[f'source.mesh.{n:06d}']) for n in range(551, 557)])
    sofa = union_boxes([object_bounds(source[f'source.mesh.{n:06d}']) for n in range(478, 497)])
    side_stand = union_boxes([object_bounds(source[f'source.mesh.{n:06d}']) for n in range(533, 536)])
    gaps = {'chair_window_bench_m': gap(boxes['chair'], bench), 'chair_sofa_m': gap(boxes['chair'], sofa),
            'chair_existing_end_table_m': gap(boxes['chair'], side_stand),
            'chair_floor_lamp_m': gap(boxes['chair'], boxes['lamp']),
            'chair_side_table_m': gap(boxes['chair'], boxes['table']), 'lamp_side_table_m': gap(boxes['lamp'], boxes['table'])}
    if min(gaps.values()) < .075:
        raise RuntimeError('Furniture clearance less than 75 mm: ' + str(gaps))
    console = object_bounds(source['source.mesh.000520'], blender_to_html)
    tv = object_bounds(source['source.mesh.000531'], blender_to_html)
    console_center = (console['min'][2] + console['max'][2]) / 2
    tv_center = (tv['min'][2] + tv['max'][2]) / 2
    if abs(console_center - tv_center) > 1e-5:
        raise RuntimeError('Console is not centered below the TV')
    top = object_bounds(placed[TABLE_SOURCE_IDS[0]], blender_to_html)
    bottle_support = {'source_id': TABLE_SOURCE_IDS[0], 'replaces_source_id': 'source.mesh.000516',
                      'position_html_ft': [(top['min'][0] + top['max'][0]) / 2, top['max'][1],
                                           (top['min'][2] + top['max'][2]) / 2], 'table_bounds_html_ft': top}
    removals = [{'source_id': sid, 'geometry_uv_sha256': geometry_record(source[sid].data),
                 'bounds_gltf_m': object_bounds(source[sid], blender_to_gltf),
                 'reason': 'Remove the green ottoman' if sid.endswith('502') else 'Replace the cup with a bottle'}
                for sid in REMOVED_FURNITURE_SOURCE_IDS]
    contract = {'schema_version': 2, 'presentation_id': 'caillou', 'base_style_id': 'oxblood_olive',
                'house_sha256': HOUSE_SHA, 'protected_artifacts': protected, 'placementOverrides': overrides,
                'removedSourceIds': list(REMOVED_FURNITURE_SOURCE_IDS), 'removed_objects': removals,
                'roots': roots, 'meshes': rows, 'materials': materials, 'bottle_support': bottle_support,
                'console_centering': {'source_ids': [f'source.mesh.{n:06d}' for n in range(520, 528)],
                    'console_center_html_ft': console_center, 'tv_center_html_ft': tv_center,
                    'center_error_ft': abs(console_center - tv_center), 'translation': [0, 0, 0], 'already_centered': True},
                'clearance': {'passed': True, 'non_support_aabb_overlaps': overlaps,
                    'source_meshes_checked_per_assembly': len(protected_active), 'assembly_count': len(assemblies),
                    'unchanged_floor_contacts': supports, 'minimum_gaps': gaps},
                'collision_note': 'Only the geometry-derived Caillou armchair collider moves. Original meshes being removed or moved have no source colliders. Preserve all original lists.',
                'scope': 'Caillou only: fifteen source mesh translations (chair/lamp/table) and removal of ottoman/cup. Reuse runtime geometry/materials; original layouts restore source state. No GLB is produced.'}
    bpy.context.window.scene = scene
    for old in list(bpy.data.scenes):
        if old != scene:
            bpy.data.scenes.remove(old)
    keep = set(placed.values())
    for old in list(bpy.data.objects):
        if old not in keep:
            bpy.data.objects.remove(old, do_unlink=True)
    for text in list(bpy.data.texts):
        bpy.data.texts.remove(text)
    for collection in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.actions, bpy.data.worlds):
        for data in collection:
            data.use_fake_user = False
    bpy.data.orphans_purge(do_recursive=True)
    bpy.data.texts.new('scene.caillou.placement.json').write(json.dumps(contract, sort_keys=True))
    scene['presentation_id'] = 'caillou'; scene['source_house_sha256'] = HOUSE_SHA
    scene.world = None; bpy.context.view_layer.update()
    validation = verify_loaded(contract)
    if not validation['passed']:
        raise RuntimeError(json.dumps(validation['errors']))
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), check_existing=False, compress=True)
    report = {**contract, 'passed': True, 'errors': [], 'blend': {'path': BLEND.relative_to(REPO).as_posix(),
              'sha256': sha(BLEND), 'bytes': BLEND.stat().st_size}}
    write(OUT / 'placement.json', report)
    print(json.dumps({'passed': True, 'blend': report['blend'], 'placementOverrides': overrides,
                      'removedSourceIds': contract['removedSourceIds'], 'clearance': contract['clearance'],
                      'bottle_support': bottle_support}), flush=True)


def main():
    import bpy
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if not args.verify:
        build(); return
    report = json.loads((OUT / 'placement.json').read_text())
    if sha(BLEND) != report['blend']['sha256']:
        raise RuntimeError('Saved placement bytes changed')
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    contract = json.loads(bpy.data.texts['scene.caillou.placement.json'].as_string())
    if contract != {k: v for k, v in report.items() if k not in ('passed', 'errors', 'blend')}:
        raise RuntimeError('Saved/external placement contract differs')
    result = verify_loaded(contract); result['blend_sha256'] = sha(BLEND)
    write(OUT / 'placement-saved-report.json', result)
    print(json.dumps({'passed': result['passed'], 'errors': result['errors'], 'blend_sha256': result['blend_sha256']}), flush=True)
    if not result['passed']:
        raise RuntimeError('Reopened placement validation failed')


if __name__ == '__main__':
    main()
