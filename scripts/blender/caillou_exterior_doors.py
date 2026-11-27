"""Build three genuinely glazed exterior leaves as an isolated Blender supplement.

The production house and its nine original door animations are read-only. The
web viewer attaches these three identity-transform groups to the existing hinge
pivots at their original open pose. No new opening or animation is introduced.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
from caillou_variant import REPO, HOUSE, HOUSE_SHA, sha, write, geometry_record, object_bounds
from walkthrough.units import FT_TO_M, html_to_blender, blender_to_gltf
from walkthrough.doors import build_door_inventory

OUT = REPO/'build/caillou'
BLEND = REPO/'source/blender/caillou-exterior-doors.blend'
ASSET = OUT/'caillou-exterior-doors.glb'
DEFINITIONS = [('entry_1','source.mesh.000131','source.mesh.000132'),
               ('entry_2','source.mesh.000133','source.mesh.000134'),
               ('patio','source.mesh.000178',None)]


def box_mesh(boxes, material):
    import bpy
    vertices=[]; faces=[]; coordinates=[]
    for bounds, horizontal in boxes:
        mn,mx=bounds['min'],bounds['max']
        first=len(vertices)
        vertices.extend([(mn[0],mn[1],mn[2]),(mx[0],mn[1],mn[2]),(mx[0],mx[1],mn[2]),(mn[0],mx[1],mn[2]),
                         (mn[0],mn[1],mx[2]),(mx[0],mn[1],mx[2]),(mx[0],mx[1],mx[2]),(mn[0],mx[1],mx[2])])
        for face in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            faces.append(tuple(first+i for i in face))
            # Wood grain follows the long axis of each stile/rail. The same
            # existing honey-wood image is shared by every exterior leaf.
            long_axis=0 if horizontal else 2
            short_axis=next(axis for axis in range(3) if axis!=long_axis and
                            max(vertices[first+i][axis] for i in face)>min(vertices[first+i][axis] for i in face))
            coordinates.append([((vertices[first+i][short_axis]-mn[short_axis])/(mx[short_axis]-mn[short_axis]),
                                 (vertices[first+i][long_axis]-mn[long_axis])/(mx[long_axis]-mn[long_axis])) for i in face])
    mesh=bpy.data.meshes.new('mesh.caillou.exterior.wood');mesh.from_pydata(vertices,[],faces);mesh.materials.append(material)
    uv=mesh.uv_layers.new(name='UVMap')
    for polygon,coords in zip(mesh.polygons,coordinates):
        for loop,coord in zip(polygon.loop_indices,coords):uv.data[loop].uv=coord
    mesh.update();return mesh


def new_material(name):
    import bpy
    mat=bpy.data.materials.new('mat.caillou.exterior_'+name);mat.use_nodes=True
    mat['source_id']=mat.name;mat['overlay_material_id']=mat.name
    return mat,mat.node_tree.nodes.get('Principled BSDF')


def materials():
    import bpy
    original=next(m for m in bpy.data.materials if m.get('source_id')=='mat.source.000038')
    images={n.name:n.image for n in original.node_tree.nodes if n.type=='TEX_IMAGE'}
    wood,bsdf=new_material('wood');bsdf.inputs['Roughness'].default_value=.44
    color=wood.node_tree.nodes.new('ShaderNodeTexImage');color.image=images['Image Texture']
    normal=wood.node_tree.nodes.new('ShaderNodeTexImage');normal.image=images['pbr.normal']
    orm=wood.node_tree.nodes.new('ShaderNodeTexImage');orm.image=images['pbr.orm']
    normalmap=wood.node_tree.nodes.new('ShaderNodeNormalMap');normalmap.inputs['Strength'].default_value=.25
    channels=wood.node_tree.nodes.new('ShaderNodeSeparateColor')
    links=wood.node_tree.links
    links.new(color.outputs['Color'],bsdf.inputs['Base Color'])
    links.new(normal.outputs['Color'],normalmap.inputs['Color']);links.new(normalmap.outputs['Normal'],bsdf.inputs['Normal'])
    links.new(orm.outputs['Color'],channels.inputs['Color']);links.new(channels.outputs['Green'],bsdf.inputs['Roughness'])
    wood['material_source_id']='mat.source.000038'
    glass,bsdf=new_material('glass')
    bsdf.inputs['Base Color'].default_value=(.86,.94,.97,1)
    bsdf.inputs['Alpha'].default_value=.16;bsdf.inputs['Roughness'].default_value=.06
    bsdf.inputs['Metallic'].default_value=.08;bsdf.inputs['IOR'].default_value=1.45
    glass.surface_render_method='BLENDED';glass.use_backface_culling=False
    glass['viewer_depth_write']=False;glass['viewer_cast_shadow']=False
    glass['viewer_force_single_pass']=True
    return wood,glass,set(images.values())


def convert_box(box):
    points=[html_to_blender(tuple(box[key])) for key in ('min','max')]
    return {'min':list(points[0]),'max':list(points[1])}


def verify_loaded(contract):
    import bpy
    from mathutils import Vector
    errors=[];meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    groups=[o for o in bpy.context.scene.objects if o.type=='EMPTY']
    by_id={o.get('overlay_id'):o for o in meshes}
    if len(meshes)!=6 or set(by_id)!={r['overlay_id'] for r in contract['objects']}:errors.append('Exterior mesh inventory differs')
    if len(groups)!=3 or len(bpy.context.scene.objects)!=9:errors.append('Exactly three hinge groups and six meshes required')
    by_group={o.get('overlay_group_id'):o for o in groups}
    for row in contract['objects']:
        obj=by_id.get(row['overlay_id'])
        if obj is None:continue
        if 'source_id' in obj or obj.constraints or obj.modifiers or obj.animation_data:errors.append('Unexpected identity/dependency '+obj.name)
        if not obj.parent or obj.parent.get('overlay_group_id')!=row['group_id']:errors.append('Hinge group differs '+obj.name)
        if geometry_record(obj.data)!=row['geometry_uv_sha256']:errors.append('Geometry/UV differs '+obj.name)
        if len(obj.data.materials)!=1 or obj.data.materials[0].get('overlay_material_id')!=row['material_id']:errors.append('Material differs '+obj.name)
        actual=object_bounds(obj,blender_to_gltf)
        if max(abs(actual[k][i]-row['bounds'][k][i]) for k in ('min','max') for i in range(3))>1e-6:errors.append('Bounds differ '+obj.name)
    aperture_checks=[]
    for row in contract['doors']:
        group=by_group.get(row['group_id'])
        if group is None or group.parent or group.get('door_id')!=row['door_id'] or group.get('source_parent_id')!=row['source_parent_id']:
            errors.append('Door binding differs '+row['door_id']);continue
        if max(abs(group.matrix_world[i][j]-(1 if i==j else 0)) for i in range(4) for j in range(4))>1e-8:errors.append('Group reference world matrix differs')
        wood=by_id[row['mesh_ids'][0]];pane=by_id[row['mesh_ids'][1]]
        actual=object_bounds(wood)
        if max(abs(actual[k][i]-row['leaf_bounds_blender_m'][k][i]) for k in ('min','max') for i in range(3))>1e-6:errors.append('Source exterior leaf envelope changed')
        aperture=row['aperture_blender_m'];center=[sum(aperture[k][i] for k in ('min','max'))/2 for i in range(3)]
        clear=True;glass_hit=True
        # Nine distributed rays through both sides prove there is no opaque
        # backing, including off-centre areas of the centre glazing aperture.
        for ex in (.1,.5,.9):
            for up in (.1,.5,.9):
                for side in (-1,1):
                    origin=Vector((aperture['min'][0]+ex*(aperture['max'][0]-aperture['min'][0]),center[1]+side*.2,
                                   aperture['min'][2]+up*(aperture['max'][2]-aperture['min'][2])))
                    direction=Vector((0,-side,0))
                    clear=clear and not wood.ray_cast(origin,direction)[0]
                    glass_hit=glass_hit and pane.ray_cast(origin,direction)[0]
        if not clear or not glass_hit:errors.append('Glazing aperture obstructed or absent '+row['door_id'])
        aperture_checks.append({'door_id':row['door_id'],'rays':18,'no_opaque_backing':clear,'glass_hit':glass_hit})
    glass=bpy.data.materials.get('mat.caillou.exterior_glass')
    if not glass or abs(glass.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value-.16)>1e-6:errors.append('Glazing transparency differs')
    for row in contract['images']:
        image=bpy.data.images.get(row['name'])
        if not image or not image.packed_file or hashlib.sha256(image.packed_file.data).hexdigest()!=row['sha256']:errors.append('Packed wood image differs')
    for row in contract['protected_artifacts'].values():
        if sha(REPO/row['path'])!=row['sha256']:errors.append('Protected original artifact changed')
    return {'passed':not errors,'errors':errors,'mesh_count':len(meshes),'group_count':len(groups),
            'aperture_checks':aperture_checks,'house_sha256':sha(HOUSE)}


def export_delivery():
    import bpy
    from upgrade_materials import derivative_image
    directory=OUT/'exterior-door-textures';directory.mkdir(parents=True,exist_ok=True)
    originals=[];derived={};records=[]
    try:
        for mat in bpy.data.materials:
            for node in mat.node_tree.nodes if mat.use_nodes else []:
                if node.type!='TEX_IMAGE' or not node.image:continue
                original=node.image;originals.append((node,original))
                if original not in derived:
                    limit=128 if original.colorspace_settings.name=='Non-Color' else 1024
                    image,record=derivative_image(original,'mobile',limit,directory,len(derived))
                    derived[original]=image;records.append(record)
                node.image=derived[original]
        bpy.ops.export_scene.gltf(filepath=str(ASSET),export_format='GLB',export_extras=True,export_yup=True,
            export_apply=False,export_cameras=False,export_lights=False,export_animations=False,
            use_visible=False,use_renderable=False,export_image_format='AUTO',export_tangents=False)
    finally:
        for node,original in originals:node.image=original
        for image in derived.values():bpy.data.images.remove(image)
    if ASSET.stat().st_size>500000:raise RuntimeError('Exterior supplement exceeds 500KB budget')
    return records


def build():
    import bpy
    if bpy.app.version[:2]!=(5,3):raise RuntimeError('Blender 5.3 required')
    if sha(HOUSE)!=HOUSE_SHA:raise RuntimeError('Protected house differs')
    manifest=json.loads((REPO/'build/extract/manifest.json').read_text());nodes={n['source_id']:n for n in manifest['nodes']}
    inventory=build_door_inventory(manifest)
    protected={key:{'path':path.relative_to(REPO).as_posix(),'sha256':sha(path)} for key,path in [
        ('house',HOUSE),('original_html',REPO/'reference/original-walkthrough/index.html'),
        ('tv',REPO/'source/blender/caillou-tv.blend'),('bottles',REPO/'source/blender/caillou-bottles.blend')]}
    bpy.ops.wm.open_mainfile(filepath=str(HOUSE));bpy.context.scene.frame_set(30)
    source={o.get('source_id'):o for o in bpy.data.objects if o.get('source_id')}
    scene=bpy.data.scenes.new('caillou.exterior_doors');scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
    wood,glass,images=materials();rows=[];doors=[]
    for label,leaf_id,glass_id in DEFINITIONS:
        native=source[leaf_id];spec=next(d for d in inventory['doors'] if d['components'][0]['source_id']==leaf_id)
        leaf=convert_box(nodes[leaf_id]['bounds_world']);mn,mx=leaf['min'],leaf['max']
        if glass_id:aperture=convert_box(nodes[glass_id]['bounds_world'])
        else:
            aperture={'min':[mn[0]+.5*FT_TO_M,mn[1],.9*FT_TO_M],
                      'max':[mx[0]-.5*FT_TO_M,mx[1],6.1*FT_TO_M]}
        # Thin center pane is inset within the authoritative slab thickness.
        middle=(mn[1]+mx[1])/2;aperture['min'][1]=aperture['max'][1]=middle
        x0,x1=aperture['min'][0],aperture['max'][0];z0,z1=aperture['min'][2],aperture['max'][2]
        pieces=[({'min':mn,'max':[x0,mx[1],mx[2]]},False),
                ({'min':[x1,mn[1],mn[2]],'max':mx},False),
                ({'min':[x0,mn[1],mn[2]],'max':[x1,mx[1],z0]},True),
                ({'min':[x0,mn[1],z1],'max':[x1,mx[1],mx[2]]},True)]
        group=bpy.data.objects.new('caillou.exterior.'+label,None);scene.collection.objects.link(group)
        group['overlay_group_id']=group.name;group['source_parent_id']=native.parent.name;group['door_id']=spec['id']
        group['reference_pose']='original_open_frame_30';group['presentation_id']='caillou'
        frame=bpy.data.objects.new(group.name+'.wood',box_mesh(pieces,wood));scene.collection.objects.link(frame)
        frame.parent=group
        bpy.context.window.scene=scene;bpy.context.view_layer.objects.active=frame;frame.select_set(True)
        bevel=frame.modifiers.new('small_joinery_edge','BEVEL');bevel.width=.0008;bevel.segments=2
        bpy.ops.object.modifier_apply(modifier=bevel.name);frame.select_set(False)
        pane_mesh=bpy.data.meshes.new('mesh.'+group.name+'.glass')
        pane_mesh.from_pydata([(x0,middle,z0),(x1,middle,z0),(x1,middle,z1),(x0,middle,z1)],[],[(0,1,2,3)])
        pane_mesh.materials.append(glass);pane_mesh.update()
        pane=bpy.data.objects.new(group.name+'.glass',pane_mesh);scene.collection.objects.link(pane);pane.parent=group
        for role,obj in [('wood',frame),('glass',pane)]:
            obj['overlay_id']=group.name+'.'+role;obj['presentation_id']='caillou';obj['door_id']=spec['id']
            obj['door_component']='leaf' if role=='wood' else 'glass';obj['semantic_name']=obj.name
            obj['overlay_cast_shadow']=role=='wood'
            rows.append({'overlay_id':obj['overlay_id'],'group_id':group.name,'door_id':spec['id'],
                         'material_id':obj.data.materials[0].name,'geometry_uv_sha256':geometry_record(obj.data),
                         'bounds':object_bounds(obj,blender_to_gltf),'triangles':sum(len(p.vertices)-2 for p in obj.data.polygons)})
        doors.append({'group_id':group.name,'door_id':spec['id'],'source_parent_id':native.parent.name,
                      'replaces_source_ids':[leaf_id]+([glass_id] if glass_id else []),'mesh_ids':[frame.name,pane.name],
                      'group_world_matrix_gltf':[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],
                      'leaf_bounds_blender_m':leaf,'aperture_blender_m':aperture,
                      'hinge_html_ft':spec['hinge_html'],'clip_name':spec['clip_name'],
                      'source_open_deg':spec['open_deg'],'source_closed_clearances_ft':spec['closed_clearances_ft']})
    for other in list(bpy.data.scenes):
        if other!=scene:bpy.data.scenes.remove(other)
    for obj in list(bpy.data.objects):
        if obj.name not in scene.objects:bpy.data.objects.remove(obj,do_unlink=True)
    retained={wood,glass,*images,*[o.data for o in scene.objects if o.type=='MESH']}
    unused=[item for collection in (bpy.data.meshes,bpy.data.materials,bpy.data.images,bpy.data.texts,bpy.data.actions,bpy.data.worlds,bpy.data.cameras,bpy.data.lights)
            for item in collection if item not in retained]
    bpy.data.batch_remove(ids=unused);bpy.data.orphans_purge(do_recursive=True)
    contract={'schema_version':1,'house_sha256':sha(HOUSE),'source_sha256':manifest['source_sha256'],
              'protected_artifacts':protected,'objects':rows,'doors':doors,'triangles':sum(r['triangles'] for r in rows),
              'images':[{'name':i.name,'sha256':hashlib.sha256(i.packed_file.data).hexdigest(),'size':list(i.size)} for i in images],
              'hide_source_ids':[sid for d in doors for sid in d['replaces_source_ids']],
              'replaces_source_ids':[sid for d in doors for sid in d['replaces_source_ids']],
              'added_overlay_ids':[r['overlay_id'] for r in rows],
              'rigs':[{'groupId':d['group_id'],'doorId':d['door_id'],'parentSourceId':d['source_parent_id'],
                       'meshIds':d['mesh_ids'],'worldMatrix':d['group_world_matrix_gltf']} for d in doors],
              'glass':{'alpha':.16,'roughness':.06,'double_sided':True,'depth_write':False,'cast_shadow':False,'transmission_pass':False},
              'scope':'Caillou only: two French entry leaves and patio leaf. Retain original frames, all source layouts, hinges, clips and collisions. Glass centre removes opaque backing; original French glass XY footprint preserved; thin pane inset into slab.'}
    contract.update(verify_loaded(contract))
    if not contract['passed']:raise RuntimeError(contract['errors'])
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND));contract['delivery_textures']=export_delivery()
    contract['blend']={'path':BLEND.relative_to(REPO).as_posix(),'sha256':sha(BLEND),'bytes':BLEND.stat().st_size}
    contract['asset']={'path':ASSET.relative_to(REPO).as_posix(),'sha256':sha(ASSET),'bytes':ASSET.stat().st_size}
    write(OUT/'exterior-doors.json',contract)
    print(json.dumps({'passed':True,'triangles':contract['triangles'],'asset':contract['asset']}))


def main():
    import bpy
    parser=argparse.ArgumentParser();parser.add_argument('--verify',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if not args.verify:return build()
    contract=json.loads((OUT/'exterior-doors.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    report=verify_loaded(contract);report['blend_sha256']=sha(BLEND);report['asset']=contract['asset']
    if sha(BLEND)!=contract['blend']['sha256'] or sha(ASSET)!=contract['asset']['sha256']:
        report['errors'].append('Supplement artifact identity differs');report['passed']=False
    write(OUT/'exterior-doors-saved-report.json',report)
    if not report['passed']:raise RuntimeError(report['errors'])
    print(json.dumps({'passed':True,'reopened':True,'apertures':report['aperture_checks']}))


if __name__=='__main__':main()
