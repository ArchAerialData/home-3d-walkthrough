"""Author five shared, phone-friendly bottle props in a separate Blender 5.3 source."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
from caillou_variant import REPO, HOUSE, HOUSE_SHA, sha, write, canonical_matrix, geometry_record, object_bounds
from walkthrough.caillou import bounds, bounds_overlap
from walkthrough.units import FT_TO_M, html_to_blender, blender_to_gltf, blender_to_html

OUT = REPO/'build/caillou'
BLEND = REPO/'source/blender/caillou-bottles.blend'
ART = REPO/'assets/textures/source/caillou-bottles/smirnoff-ice-official.png'
ASSET = OUT/'caillou-bottles.glb'
# Fixed positions make the playful scatter reproducible; y is independently read
# from the actual support surface at build time, never an approximate floating pose.
PLACES = [
    ('side_table', 'source.mesh.000514', [8.5, 7.8], 0.2),
    ('kitchen_counter', 'source.mesh.000774', [15.05, 31.75], 1.7),
    ('entry_ledge', 'source.mesh.000318', [12.65, 1.05], 2.6),
    ('bedroom_3_desk', 'source.mesh.000373', [35.5, -1.65], 3.4),
    ('laundry_shelf', 'source.mesh.000406', [38.6, -20.2], 5.2),
]


def make_material(name, color, roughness, metallic=0, coat=0):
    import bpy
    mat=bpy.data.materials.new('mat.caillou.bottle_'+name); mat.use_nodes=True
    mat['source_id']=mat.name; mat['overlay_material_id']=mat.name
    bsdf=mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value=(*color,1)
    bsdf.inputs['Roughness'].default_value=roughness
    bsdf.inputs['Metallic'].default_value=metallic
    bsdf.inputs['Coat Weight'].default_value=coat
    bsdf.inputs['Coat Roughness'].default_value=.10
    bsdf.inputs['IOR'].default_value=1.45
    return mat


def lathe(name, profile, segments, material, crimp=0):
    import bpy
    vertices=[]; faces=[]
    for radius,z in profile:
        for j in range(segments):
            theta=2*math.pi*j/segments
            r=radius+(crimp if j%2 else 0)
            vertices.append((r*math.cos(theta),r*math.sin(theta),z))
    for k in range(len(profile)-1):
        for j in range(segments):
            a=k*segments+j; b=k*segments+(j+1)%segments
            faces.append((a,b,b+segments,a+segments))
    faces.append(tuple(reversed(range(segments))))
    faces.append(tuple((len(profile)-1)*segments+j for j in range(segments)))
    mesh=bpy.data.meshes.new(name); mesh.from_pydata(vertices,[],faces); mesh.materials.append(material)
    for face in mesh.polygons: face.use_smooth=len(face.vertices)==4 and not crimp
    mesh.update()
    return mesh


def label_mesh(material):
    import bpy
    vertices=[]; faces=[]; uv_faces=[]
    # Curved front and back labels share the original official label image.
    # UV selection alone places a small matching brand strip on the neck.
    for center,z0,z1,r,span,steps,v0,v1 in [
        (-math.pi/2,.025,.147,.03175,2.78,16,0,1),
        (math.pi/2,.025,.147,.03175,2.78,16,0,1),
        (-math.pi/2,.186,.209,.0142,2.9,12,.62,.79),
        (math.pi/2,.186,.209,.0142,2.9,12,.62,.79),
    ]:
        first=len(vertices)
        for z in (z0,z1):
            for j in range(steps+1):
                theta=center-span/2+span*j/steps
                vertices.append((r*math.cos(theta),r*math.sin(theta),z))
        for j in range(steps):
            a=first+j; b=a+1; c=b+steps+1; d=a+steps+1
            faces.append((a,b,c,d)); uv_faces.append([(j/steps,v0),((j+1)/steps,v0),((j+1)/steps,v1),(j/steps,v1)])
    mesh=bpy.data.meshes.new('mesh.caillou.bottle.label'); mesh.from_pydata(vertices,[],faces)
    mesh.materials.append(material); uv=mesh.uv_layers.new(name='UVMap')
    for face,coords in zip(mesh.polygons,uv_faces):
        face.use_smooth=True
        for loop,coord in zip(face.loop_indices,coords): uv.data[loop].uv=coord
    mesh.update(); return mesh


def transform_bounds(box, delta):
    return {key:[box[key][i]+delta[i] for i in range(3)] for key in ('min','max')}


def source_state():
    import bpy
    source={o.get('source_id'):o for o in bpy.context.scene.objects if o.get('source_id')}
    manifest=json.loads((REPO/'build/extract/manifest.json').read_text())
    eligible={n['source_id'] for n in manifest['nodes'] if n['type']=='Mesh' and
              n.get('style_id') in (None,'oxblood_olive') and n.get('effective_visible',True)}
    all_bounds={sid:object_bounds(source[sid]) for sid in eligible}
    placement_path=OUT/'placement.json'
    placement=json.loads(placement_path.read_text())
    if placement.get('passed') is not True: raise RuntimeError('Verified furniture placement is required')
    for override in placement['placementOverrides']:
        # glTF (east,up,south) -> Blender (east,north,up).
        x,y,z=override['translation']; delta=[x,-z,y]
        for sid in override['meshSourceIds']: all_bounds[sid]=transform_bounds(all_bounds[sid],delta)
    return source,all_bounds,placement


def verify_loaded(contract):
    import bpy
    errors=[]; objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
    by_id={o.get('overlay_id'):o for o in objects}
    if set(by_id)!={r['overlay_id'] for r in contract['objects']} or len(objects)!=15:
        errors.append('Exactly fifteen declared bottle parts are required')
    if len({o.data for o in objects})!=3: errors.append('The five bottles must share three meshes')
    for row in contract['objects']:
        obj=by_id.get(row['overlay_id'])
        if not obj: continue
        if 'source_id' in obj or obj.parent or obj.modifiers or obj.constraints or obj.animation_data:
            errors.append('Unexpected source identity/dependency on '+obj.name)
        if geometry_record(obj.data)!=row['geometry_uv_sha256']: errors.append('Geometry/UV changed on '+obj.name)
        if len(obj.data.materials)!=1 or obj.data.materials[0].get('overlay_material_id')!=row['material_id']:
            errors.append('Material identity changed on '+obj.name)
        actual=object_bounds(obj,blender_to_gltf)
        if max(abs(actual[k][i]-row['bounds'][k][i]) for k in ('min','max') for i in range(3))>1e-6:
            errors.append('Bottle placement changed on '+obj.name)
    images=[i for i in bpy.data.images if i.get('bottle_label')]
    if len(images)!=1 or not images[0].packed_file or hashlib.sha256(images[0].packed_file.data).hexdigest()!=contract['artwork']['sha256']:
        errors.append('Packed official label bytes differ')
    for key,row in contract['protected_artifacts'].items():
        if sha(REPO/row['path'])!=row['sha256']:errors.append('Protected artifact changed: '+key)
    if contract['placement_sha256']!=sha(OUT/'placement.json'): errors.append('Furniture placement changed; rebuild bottle supplement')
    return {'passed':not errors,'errors':errors,'mesh_count':len(objects),'triangles':contract['triangles'],
            'house_sha256':sha(HOUSE),'objects':contract['objects'],'bottles':contract['bottles']}


def build():
    import bpy
    from mathutils import Vector
    if bpy.app.version[:2]!=(5,3): raise RuntimeError('Blender 5.3 required')
    if sha(HOUSE)!=HOUSE_SHA: raise RuntimeError('Unexpected production house bytes')
    protected={k:{'path':p.relative_to(REPO).as_posix(),'sha256':sha(p)} for k,p in
        [('house',HOUSE),('tv_blend',REPO/'source/blender/caillou-tv.blend'),('tv_glb',OUT/'caillou-tv.glb')]}
    bpy.ops.wm.open_mainfile(filepath=str(HOUSE))
    source,source_boxes,placement=source_state()
    scene=bpy.data.scenes.new('caillou.bottles'); scene.unit_settings.system='METRIC'; scene.unit_settings.scale_length=1
    body=make_material('frosted_glass',(.78,.84,.85),.17,coat=.65)
    cap=make_material('cap',(.48,.009,.012),.25,metallic=.5,coat=.2)
    label=make_material('label',(1,1,1),.32)
    image=bpy.data.images.load(str(ART),check_existing=False); image.colorspace_settings.name='sRGB'; image['bottle_label']=True; image.pack()
    node=label.node_tree.nodes.new('ShaderNodeTexImage'); node.image=image
    label.node_tree.links.new(node.outputs['Color'],label.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
    template={
        'body':lathe('mesh.caillou.bottle.body',[(.024,0),(.029,.002),(.031,.006),(.0315,.013),(.0315,.143),(.0305,.153),(.027,.163),(.021,.174),(.015,.184),(.0136,.190),(.0136,.220),(.015,.222),(.015,.226)],32,body),
        'cap':lathe('mesh.caillou.bottle.cap',[(.0157,.221),(.0157,.224),(.0153,.231),(.0146,.233)],48,cap,crimp=.00065),
        'label':label_mesh(label),
    }
    rows=[]; locations=[]
    hidden={'source.mesh.000516',*placement.get('hideSourceIds',[])}
    for number,(location,support_id,xz,angle) in enumerate(PLACES,1):
        support=source_boxes[support_id]; top=support['max'][2]
        px,py,_=html_to_blender((xz[0],0,xz[1])); point=(px,py,top)
        bottle=[]
        for role,mesh in template.items():
            obj=bpy.data.objects.new(f'deco.{location}.smirnoff_ice.{role}',mesh)
            scene.collection.objects.link(obj); obj.location=point; obj.rotation_euler[2]=angle
            obj['overlay_id']=f'caillou.bottle.{number:02d}.{role}'; obj['presentation_id']='caillou'; obj['bottle_id']=f'caillou.bottle.{number:02d}'
            obj['semantic_name']=obj.name
            bottle.append(obj)
            rows.append({'overlay_id':obj['overlay_id'],'name':obj.name,'material_id':mesh.materials[0].name,
                         'geometry_uv_sha256':geometry_record(mesh),'bounds':object_bounds(obj,blender_to_gltf),
                         'triangles':sum(len(p.vertices)-2 for p in mesh.polygons)})
        box=bounds(p for obj in bottle for p in (object_bounds(obj)['min'],object_bounds(obj)['max']))
        # A full footprint containment check and a vertical ray prove true support;
        # conservative AABB disjointness proves no other source content is clipped.
        footprint_contained=all(support['min'][i]+.002<box['min'][i] and box['max'][i]<support['max'][i]-.002 for i in (0,1))
        delta=Vector((0,0,0))
        for ov in placement['placementOverrides']:
            if support_id in ov['meshSourceIds']:
                x,y,z=ov['translation'];delta=Vector((x,-z,y))
        original=source[support_id]; inv=canonical_matrix(original).inverted()
        ray_origin=inv@(Vector((px,py,top+.02))-delta); ray_direction=inv.to_3x3()@Vector((0,0,-1))
        hit,hit_point,_,_=original.ray_cast(ray_origin,ray_direction)
        actual_hit=canonical_matrix(original)@hit_point+delta if hit else None
        supported=bool(hit and abs(actual_hit.z-top)<1e-6 and footprint_contained)
        overlap=[]
        for sid,other in source_boxes.items():
            if sid==support_id or sid in hidden:continue
            if bounds_overlap(box,other,tolerance=1e-6): overlap.append(sid)
        if not supported or overlap:
            raise RuntimeError(f'Unsafe bottle {location}: supported={supported}, intersecting={overlap}')
        locations.append({'id':f'caillou.bottle.{number:02d}','location':location,'support_source_id':support_id,
            'foot_html_ft':list(blender_to_html(point)),'foot_gltf_m':list(blender_to_gltf(point)),
            'bounds':bounds(p for obj in bottle for p in (object_bounds(obj,blender_to_gltf)['min'],object_bounds(obj,blender_to_gltf)['max'])),
            'support_passed':supported,'intersecting_source_ids':overlap,'source_meshes_checked':len(source_boxes)})
    bpy.context.window.scene=scene
    for other in list(bpy.data.scenes):
        if other!=scene:bpy.data.scenes.remove(other)
    for obj in list(bpy.data.objects):
        if obj.name not in scene.objects:bpy.data.objects.remove(obj,do_unlink=True)
    # The production house retains old material/mesh datablocks with fake users
    # for provenance. They belong to house.blend, not this small isolated source.
    retained=set(template.values())|{body,cap,label,image}
    unused=[item for collection in (bpy.data.meshes,bpy.data.materials,bpy.data.images,bpy.data.texts,
            bpy.data.actions,bpy.data.worlds,bpy.data.cameras,bpy.data.lights)
            for item in collection if item not in retained]
    bpy.data.batch_remove(ids=unused)
    bpy.data.orphans_purge(do_recursive=True)
    contract={'schema_version':1,'house_sha256':sha(HOUSE),'protected_artifacts':protected,
        'placement_sha256':sha(OUT/'placement.json'),'artwork':{'path':ART.relative_to(REPO).as_posix(),'sha256':sha(ART),'size':list(image.size)},
        'objects':rows,'bottles':locations,'triangles':sum(r['triangles'] for r in rows),'bottle_count':5,
        'height_m':.233,'shared_meshes':3,'shared_materials':3,
        'clearance':{'passed':True,'support_checks':5,'source_meshes_checked_per_bottle':len(source_boxes),'intersecting_source_ids':[]},
        'render_strategy':'Three shared meshes/materials; opaque frosted body with coat, metal cap, curved label. No transmission or alpha blend.'}
    contract.update(verify_loaded(contract))
    if not contract['passed']:raise RuntimeError(contract['errors'])
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    bpy.ops.export_scene.gltf(filepath=str(ASSET),export_format='GLB',export_extras=True,export_yup=True,
        export_apply=False,export_cameras=False,export_lights=False,export_animations=False,
        use_visible=False,use_renderable=False,export_image_format='AUTO',export_tangents=False)
    contract['blend']={'path':BLEND.relative_to(REPO).as_posix(),'sha256':sha(BLEND),'bytes':BLEND.stat().st_size}
    contract['asset']={'path':ASSET.relative_to(REPO).as_posix(),'sha256':sha(ASSET),'bytes':ASSET.stat().st_size}
    write(OUT/'bottles.json',contract)
    print(json.dumps({'passed':True,'bottles':5,'triangles':contract['triangles'],'asset':contract['asset']}))


def main():
    import bpy
    parser=argparse.ArgumentParser(); parser.add_argument('--verify',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if not args.verify:return build()
    contract=json.loads((OUT/'bottles.json').read_text()); bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    report=verify_loaded(contract); report['blend_sha256']=sha(BLEND); report['asset']=contract['asset']
    if sha(ASSET)!=contract['asset']['sha256'] or sha(BLEND)!=contract['blend']['sha256']:
        report['errors'].append('Saved/exported supplement hash differs');report['passed']=False
    write(OUT/'bottles-saved-report.json',report)
    if not report['passed']:raise RuntimeError(report['errors'])
    print(json.dumps({'passed':True,'reopened':True,'mesh_count':report['mesh_count']}))


if __name__=='__main__':main()
