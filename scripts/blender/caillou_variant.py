"""Build or reopen-check the two-mesh Caillou TV overlay; never save house.blend.

Blender 5.3 --background --python scripts/blender/caillou_variant.py
Blender 5.3 --background --python scripts/blender/caillou_variant.py -- --verify
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / 'core'))
from walkthrough.caillou import (REPLACED_SOURCE_IDS, SCALE, BOTTOM_FT,
    CENTER_EAST_FT, FORWARD_FT, bounds, bounds_overlap, triangle_box_overlap)
from walkthrough.units import FT_TO_M, blender_to_gltf, blender_to_html, html_to_blender

HOUSE_SHA = '3f6f8f43280ed83db627ab1504c4d1e6f838756828565292fb80560cdaa52be1'
ART_SHA = '3e744811be7e96e74b543335f9b918907da219f6d8f13bbf018d00fb823cccd4'
HOUSE = REPO / 'source/blender/house.blend'
BLEND = REPO / 'source/blender/caillou-tv.blend'
DIRECTORY = REPO / 'build/caillou'
ART = REPO / 'assets/textures/source/caillou-tv/gta-vi-tv-1024.jpg'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def canonical_matrix(obj, cache=None):
    cache = {} if cache is None else cache
    if obj.name not in cache:
        cache[obj.name] = (canonical_matrix(obj.parent, cache) @ obj.matrix_parent_inverse @ obj.matrix_basis
                           if obj.parent else obj.matrix_basis.copy())
    return cache[obj.name]


def geometry_record(mesh, include_uv=True):
    record = {'vertices':[list(v.co) for v in mesh.vertices],
              'polygons':[list(p.vertices) for p in mesh.polygons],
              'normals':[list(n.vector) for n in mesh.corner_normals]}
    if include_uv:
        record['uv'] = [[list(d.uv) for d in uv.data] for uv in mesh.uv_layers]
    return hashlib.sha256(json.dumps(record, sort_keys=True, separators=(',',':')).encode()).hexdigest()


def object_bounds(obj, convert=lambda x:x):
    matrix = canonical_matrix(obj)
    return bounds(convert(matrix @ vertex.co) for vertex in obj.data.vertices)


def verify_loaded(contract):
    import bpy
    errors = []
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if len(bpy.context.scene.objects) != 2 or len(meshes) != 2:
        errors.append('Overlay must contain only two mesh objects, with no lights/cameras/helpers')
    by_id = {obj.get('overlay_id'):obj for obj in meshes}
    for row in contract['objects']:
        obj = by_id.get(row['overlay_id'])
        if obj is None:
            errors.append('Missing '+row['overlay_id']); continue
        if 'source_id' in obj or obj.get('replaces_source_id') != row['replaces_source_id']:
            errors.append('Overlay identity incorrectly reuses or loses source identity')
        if obj.parent or obj.animation_data or obj.constraints or obj.modifiers:
            errors.append('Unexpected transform dependencies on '+obj.name)
        actual = object_bounds(obj, blender_to_gltf)
        if max(abs(actual[k][i]-row['bounds_gltf_m'][k][i]) for k in ('min','max') for i in range(3)) > 1e-6:
            errors.append('Overlay bounds changed on '+obj.name)
        if geometry_record(obj.data, include_uv=False) != row['original_geometry_sha256']:
            errors.append('Overlay local positions/topology/normals changed on '+obj.name)
        if geometry_record(obj.data) != row['overlay_geometry_uv_sha256']:
            errors.append('Overlay geometry/UV differs on '+obj.name)
        if (len(obj.data.materials) != 1 or obj.data.materials[0].get('overlay_material_id') != row['material_id']
                or obj.data.materials[0].get('source_id') != row['material_id']):
            errors.append('Overlay material assignment changed on '+obj.name)
    images = [i for i in bpy.data.images if i.get('overlay_artwork')]
    if len(images) != 1 or not images[0].packed_file or hashlib.sha256(images[0].packed_file.data).hexdigest() != ART_SHA:
        errors.append('Packed artwork does not match approved image bytes')
    elif list(images[0].size) != [1024,576] or images[0].colorspace_settings.name != 'sRGB':
        errors.append('Artwork dimensions/color space differ')
    if sha(HOUSE) != HOUSE_SHA or sha(ART) != ART_SHA:
        errors.append('House or source artwork bytes changed')
    return {'passed':not errors,'errors':errors,'mesh_count':len(meshes),
            'triangles':sum(len(o.data.polygons) for o in meshes),
            'house_sha256':sha(HOUSE),'objects':contract['objects']}


def export_delivery():
    import bpy
    sys.path.insert(0,str(Path(__file__).parent))
    from upgrade_materials import derivative_image
    directory=DIRECTORY/'textures'; directory.mkdir(parents=True,exist_ok=True)
    assignments=[]; derivatives={}; records=[]
    try:
        for material in bpy.data.materials:
            for node in material.node_tree.nodes if material.use_nodes else []:
                if node.type!='TEX_IMAGE' or not node.image or node.image.get('overlay_artwork'): continue
                original=node.image
                if original not in derivatives:
                    derived,record=derivative_image(original,'mobile',128,directory,len(derivatives))
                    derivatives[original]=derived; records.append(record)
                assignments.append((node,original)); node.image=derivatives[original]
        target=DIRECTORY/'caillou-tv.glb'
        bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',export_extras=True,
            export_yup=True,export_apply=False,export_cameras=False,export_lights=False,
            export_animations=False,use_visible=False,use_renderable=False,
            export_image_format='AUTO',export_tangents=False)
        return {'path':target.relative_to(REPO).as_posix(),'sha256':sha(target),
                'bytes':target.stat().st_size,'derived_frame_images':records}
    finally:
        for node,original in assignments: node.image=original
        for image in derivatives.values(): bpy.data.images.remove(image)


def build():
    import bpy
    from mathutils import Matrix, Vector
    if bpy.app.version[:2] != (5,3):
        raise RuntimeError('Blender 5.3 is required')
    if sha(HOUSE) != HOUSE_SHA or sha(ART) != ART_SHA:
        raise RuntimeError('Source/artwork differs from approved immutable input')
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(HOUSE))
    source = {obj.get('source_id'):obj for obj in bpy.context.scene.objects if obj.get('source_id')}
    manifest = json.loads((REPO/'build/extract/manifest.json').read_text())
    eligible = {n['source_id'] for n in manifest['nodes'] if n['type']=='Mesh' and
                n.get('style_id') in (None,'oxblood_olive') and n.get('visible',True)}
    scene = bpy.data.scenes.new('caillou.tv.overlay')
    scene.unit_settings.system = 'METRIC'; scene.unit_settings.scale_length = 1
    affine = Matrix.Diagonal((SCALE,1,SCALE,1))
    affine.translation = Vector(((1-SCALE)*CENTER_EAST_FT*FT_TO_M,
                                  -FORWARD_FT*FT_TO_M,(1-SCALE)*BOTTOM_FT*FT_TO_M))
    objects = []; rows = []
    for original_id, role in zip(REPLACED_SOURCE_IDS, ('frame','screen')):
        original = source[original_id]
        obj = original.copy(); obj.data = original.data.copy(); obj.animation_data_clear()
        obj.parent = None; obj.matrix_world = affine @ canonical_matrix(original)
        for key in list(obj.keys()): del obj[key]
        obj.name = 'fix.living.caillou_tv_'+role
        obj.data.name = 'mesh.caillou.tv.'+role
        obj['overlay_id'] = 'caillou.tv.'+role
        obj['replaces_source_id'] = original_id
        obj['presentation_id'] = 'caillou'; obj['semantic_name'] = obj.name
        scene.collection.objects.link(obj)
        mat = original.data.materials[0].copy(); mat.name = 'mat.caillou.tv_'+role
        for key in list(mat.keys()): del mat[key]
        mat['overlay_material_id'] = mat.name
        # A new, unique material identity lets the shared runtime material audit
        # verify this overlay without aliasing any original house material.
        mat['source_id'] = mat.name
        obj.data.materials.clear(); obj.data.materials.append(mat)
        row = {'overlay_id':obj['overlay_id'],'replaces_source_id':original_id,
               'name':obj.name,'material_id':mat.name,
               'original_geometry_sha256':geometry_record(original.data,include_uv=False),
               'original_geometry_uv_sha256':geometry_record(original.data),
               'original_bounds_html_ft':object_bounds(original,blender_to_html),
               'bounds_blender_m':object_bounds(obj),'bounds_html_ft':object_bounds(obj,blender_to_html),
               'bounds_gltf_m':object_bounds(obj,blender_to_gltf),
               'matrix_world_blender_row_major':[list(row) for row in obj.matrix_world],
               'triangles':sum(len(p.vertices)-2 for p in obj.data.polygons)}
        objects.append(obj); rows.append(row)

    # Use source UV0 topology with a front-facing, upright crop for the artwork.
    screen = objects[1]; screen.data.materials[0].use_nodes = True
    mat = screen.data.materials[0]; nodes = mat.node_tree.nodes; nodes.clear()
    output = nodes.new('ShaderNodeOutputMaterial'); shader = nodes.new('ShaderNodeBsdfPrincipled')
    shader.inputs['Base Color'].default_value = (0,0,0,1)
    shader.inputs['Metallic'].default_value = 0
    shader.inputs['Roughness'].default_value = 0.6
    shader.inputs['Emission Strength'].default_value = 1.0
    tex = nodes.new('ShaderNodeTexImage'); tex.name='caillou.artwork'
    tex.image=bpy.data.images.load(str(ART),check_existing=False)
    tex.image.name='caillou.gta_vi.artwork'; tex.image.colorspace_settings.name='sRGB'
    tex.image['overlay_artwork']=True; tex.image.pack()
    tex.interpolation='Linear'; tex.extension='EXTEND'
    mat.node_tree.links.new(tex.outputs['Color'],shader.inputs['Emission Color'])
    mat.node_tree.links.new(shader.outputs['BSDF'],output.inputs['Surface'])
    bb=rows[1]['bounds_blender_m']; matrix=canonical_matrix(screen)
    aspect=(bb['max'][0]-bb['min'][0])/(bb['max'][2]-bb['min'][2])
    v_span=(1024/576)/aspect; v_offset=(1-v_span)/2
    uv=screen.data.uv_layers[0]
    for loop in screen.data.loops:
        p=matrix @ screen.data.vertices[loop.vertex_index].co
        u=(p.x-bb['min'][0])/(bb['max'][0]-bb['min'][0])
        v=(p.z-bb['min'][2])/(bb['max'][2]-bb['min'][2])
        uv.data[loop.index].uv=(u,v_offset+v*v_span)
    for obj,row in zip(objects,rows): row['overlay_geometry_uv_sha256']=geometry_record(obj.data)

    # Exact transformed triangles, not just broad sloped-ceiling bounding boxes.
    intersections=[]; candidates=[]; tested=0
    for sid in sorted(eligible-set(REPLACED_SOURCE_IDS)):
        obj=source[sid]; matrix=canonical_matrix(obj)
        points=[tuple(matrix @ v.co) for v in obj.data.vertices]; bb=bounds(points); tested+=1
        matched=[r for r in rows if bounds_overlap(bb,r['bounds_blender_m'])]
        if not matched: continue
        obj.data.calc_loop_triangles(); hits=[]
        for row in matched:
            if any(triangle_box_overlap([points[i] for i in tri.vertices],row['bounds_blender_m'])
                   for tri in obj.data.loop_triangles): hits.append(row['overlay_id'])
        candidates.append({'source_id':sid,'name':obj.name,'intersects':hits})
        intersections.extend({'source_id':sid,'overlay_id':hit} for hit in hits)
    beams=[]
    for sid in ('source.mesh.000010','source.mesh.000012'):
        bb=object_bounds(source[sid]); gap=bb['min'][2]-rows[0]['bounds_blender_m']['max'][2]
        beams.append({'source_id':sid,'clearance_m':gap})
    if intersections or min(r['clearance_m'] for r in beams)<.014:
        raise RuntimeError('TV placement fails physical clearance: '+json.dumps(intersections))
    contract={'schema_version':1,'presentation_id':'caillou','label':'Caillou’s Plan',
        'base_style_id':'oxblood_olive','house_sha256':HOUSE_SHA,
        'replaces_source_ids':list(REPLACED_SOURCE_IDS),'coordinate_frame':'gltf_meters_east_up_south',
        'objects':rows,'placement':{'width_height_scale':SCALE,'bottom_html_ft':BOTTOM_FT,
            'center_east_html_ft':CENTER_EAST_FT,'forward_html_ft':FORWARD_FT,'depth_scale':1},
        'artwork':{'path':ART.relative_to(REPO).as_posix(),'sha256':ART_SHA,'width':1024,'height':576,
            'emission_strength':1,'uv_u':[0,1],'uv_v':[v_offset,v_offset+v_span],
            'front_direction_html':[-1,0,0],'right_direction_html':[0,0,1]},
        'clearance':{'passed':True,'source_meshes_checked':tested,'triangle_box_intersections':intersections,
            'broadphase_candidates':candidates,'ceiling_beams':beams},
        'scope':'Only a supplemental frame and screen. The source house and all three source layouts remain byte-identical.'}
    # Discard other in-memory scene data. The loaded house is never saved.
    bpy.context.window.scene=scene
    for old in list(bpy.data.scenes):
        if old!=scene: bpy.data.scenes.remove(old)
    for old in list(bpy.data.objects):
        if old not in objects: bpy.data.objects.remove(old,do_unlink=True)
    for text in list(bpy.data.texts): bpy.data.texts.remove(text)
    for collection in (bpy.data.meshes,bpy.data.materials,bpy.data.images,bpy.data.actions,bpy.data.worlds):
        for data in collection: data.use_fake_user=False
    bpy.data.orphans_purge(do_recursive=True)
    text=bpy.data.texts.new('scene.caillou.json'); text.write(json.dumps(contract,sort_keys=True))
    scene['presentation_id']='caillou'; scene['source_house_sha256']=HOUSE_SHA
    scene.render.fps=30; scene.frame_set(30); scene.world=None
    bpy.context.view_layer.update()
    verification=verify_loaded(contract)
    if not verification['passed']: raise RuntimeError(json.dumps(verification['errors']))
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND),check_existing=False,compress=True)
    asset=export_delivery()
    if sha(HOUSE)!=HOUSE_SHA: raise RuntimeError('House changed during overlay build')
    receipt={**contract,'passed':True,'errors':[],
        'blend':{'path':BLEND.relative_to(REPO).as_posix(),'sha256':sha(BLEND),'bytes':BLEND.stat().st_size},
        'asset':asset}
    write(DIRECTORY/'overlay.json',receipt)
    print(json.dumps({'passed':True,'asset':receipt['asset'],'blend':receipt['blend'],'beams':beams}),flush=True)


def main():
    import bpy
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--verify',action='store_true')
    parser.add_argument('--export-only',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if not (args.verify or args.export_only): build(); return
    receipt=json.loads((DIRECTORY/'overlay.json').read_text())
    if sha(BLEND)!=receipt['blend']['sha256']: raise RuntimeError('Saved overlay bytes differ')
    asset_path=REPO/receipt['asset']['path']
    if sha(asset_path)!=receipt['asset']['sha256'] or asset_path.stat().st_size!=receipt['asset']['bytes']:
        raise RuntimeError('Exported overlay bytes differ from receipt')
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    contract=json.loads(bpy.data.texts['scene.caillou.json'].as_string())
    if contract != {k:v for k,v in receipt.items() if k not in ('passed','errors','blend','asset')}:
        raise RuntimeError('Embedded/external overlay contract differs')
    report=verify_loaded(contract); report.update(blend_sha256=sha(BLEND),asset=receipt['asset'])
    if args.export_only:
        if not report['passed']: raise RuntimeError(json.dumps(report['errors']))
        receipt['asset']=export_delivery(); write(DIRECTORY/'overlay.json',receipt)
        if sha(BLEND)!=receipt['blend']['sha256'] or sha(HOUSE)!=HOUSE_SHA:
            raise RuntimeError('Authoring bytes changed during export')
        print(json.dumps({'passed':True,'asset':receipt['asset']}),flush=True); return
    write(DIRECTORY/'saved-report.json',report)
    print(json.dumps({'passed':report['passed'],'errors':report['errors'],'blend_sha256':report['blend_sha256']}),flush=True)
    if not report['passed']: raise RuntimeError('Reopened overlay validation failed')


if __name__=='__main__': main()
