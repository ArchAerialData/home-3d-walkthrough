"""Derive a small Caillou overlay from the saved patio; never save over source."""
import json
import sys
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from patio_photo import ROOT,OUT,BLEND,digest,write,REPLACED

before=digest(BLEND)
proof=json.loads((OUT/'report.json').read_text())
assert before==proof['blend_sha256']
bpy.ops.wm.open_mainfile(filepath=str(BLEND))
authored_yard=json.loads(bpy.context.scene['backyard_footprint'])
authored_light=json.loads(bpy.context.scene['soft_daylight'])
collection=bpy.data.collections['site.patio.photos']
for obj in list(collection.objects):
    bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.separate(type='MATERIAL');bpy.ops.object.mode_set(mode='OBJECT')
for material in bpy.data.materials:
    identity=material.name.replace('mat.patio.','mat.caillou.patio.')
    material['source_id']=identity;material['overlay_material_id']=identity
for image in bpy.data.images:
    if image.type!='IMAGE':continue
    maximum=512 if 'table_photo' in image.name else 256
    if max(image.size)>maximum:
        scale=maximum/max(image.size);image.scale(round(image.size[0]*scale),round(image.size[1]*scale))
        image.pack()
group=bpy.data.objects.new('caillou.patio.door',None);collection.objects.link(group)
group['overlay_group_id']=group.name;group['source_parent_id']='door.dining.1.pivot';group['door_id']='door.dining.1'
records=[];totals={};door_ids=[]
for obj in sorted(collection.objects,key=lambda o:o.name):
    if obj.type!='MESH':continue
    asset=obj['patio_id'];obj['overlay_id']='caillou.patio.'+obj.name.removeprefix('site.patio.')
    obj['overlay_cast_shadow']=asset not in ('site.patio.orange_glazed_door','site.patio.clear_shell_chair')
    if asset=='site.patio.orange_glazed_door':obj.parent=group;door_ids.append(obj['overlay_id'])
    obj.data.calc_loop_triangles();triangles=len(obj.data.loop_triangles)
    totals[asset]=totals.get(asset,0)+triangles
    points=[obj.matrix_world @ v.co for v in obj.data.vertices]
    bounds=[[min(p[i] for p in points) for i in range(3)],[max(p[i] for p in points) for i in range(3)]]
    records.append({'id':obj['overlay_id'],'asset':asset,'triangles':triangles,'bounds_blender':bounds,'roof':asset=='site.patio.canopy'})
assert totals=={r['id']:r['triangles'] for r in proof['objects']}
bpy.ops.object.select_all(action='DESELECT')
for obj in collection.objects:obj.select_set(True)
asset=OUT/'patio-delivery.glb'
bpy.ops.export_scene.gltf(filepath=str(asset),export_format='GLB',use_selection=True,export_extras=True,export_animations=False,export_yup=True)
assert digest(BLEND)==before
write(OUT/'environment-authoring.json',{'source_sha256':before,'backyard':authored_yard,'lighting':authored_light})
write(OUT/'delivery.json',{'passed':True,'source_sha256':before,'asset_sha256':digest(asset),'bytes':asset.stat().st_size,'objects':records,'source_objects':proof['objects'],'replaced':REPLACED,'triangles':sum(totals.values()),'rigs':[{'groupId':group.name,'doorId':'door.dining.1','parentSourceId':'door.dining.1.pivot','meshIds':door_ids,'worldMatrix':[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]}]})
