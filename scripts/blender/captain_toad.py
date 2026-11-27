"""Import the supplied rig; author three portable, in-place skeletal clips."""
from pathlib import Path
import bpy, math, json, hashlib
from mathutils import Vector, Quaternion
ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'assets/models/captain-toad'
OUT=ROOT/'build/captain-toad';OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(SRC/'Captain Toad.fbx'))
scene=bpy.context.scene;scene.unit_settings.scale_length=1;scene.render.fps=30
rig=next(o for o in scene.objects if o.type=='ARMATURE');rig.name='site.captain_toad.rig'
body=next(o for o in scene.objects if o.type=='MESH');body.name='site.captain_toad.body'
bpy.context.view_layer.update()
pts=[body.matrix_world@Vector(p) for p in body.bound_box]
height=max(p.z for p in pts)-min(p.z for p in pts)
root=bpy.data.objects.new('site.captain_toad',None);scene.collection.objects.link(root)
rig.parent=root;root.scale=(.9/height,)*3;root.location.z=-min(p.z for p in pts)*root.scale.z
for material in body.data.materials:
    eye='Eye' in material.name;prefix='T_KinopioBrigade_'+('Eye' if eye else 'Body')
    material.use_nodes=True;nodes=material.node_tree.nodes;nodes.clear();links=material.node_tree.links
    bs=nodes.new('ShaderNodeBsdfPrincipled');out=nodes.new('ShaderNodeOutputMaterial');links.new(bs.outputs['BSDF'],out.inputs['Surface'])
    bs.inputs['Roughness'].default_value=.72
    for suffix,socket in [('Alb.0.png' if eye else 'Alb.png','Base Color'),('Nrm.png','Normal')]:
        tex=nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(SRC/'Textures'/f'{prefix}_{suffix}'),check_existing=True);tex.image.pack()
        if socket=='Normal':
            tex.image.colorspace_settings.name='Non-Color';normal=nodes.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=.45;links.new(tex.outputs['Color'],normal.inputs['Color']);links.new(normal.outputs['Normal'],bs.inputs[socket])
        else:links.new(tex.outputs['Color'],bs.inputs[socket])
    material.diffuse_color=(1,1,1,1)
for p in body.data.polygons:p.use_smooth=True
rig.animation_data_clear()
for action in list(bpy.data.actions):bpy.data.actions.remove(action)
rig.animation_data_create()
for name,frames,amplitude in [('idle',60,0),('walk',30,.40),('run',20,.67)]:
    action=bpy.data.actions.new('captain_toad.'+name);action.use_fake_user=True;rig.animation_data.action=action
    for frame in range(frames+1):
        phase=math.tau*frame/frames
        for b in rig.pose.bones:
            b.rotation_mode='QUATERNION';b.rotation_quaternion=Quaternion();b.location=(0,0,0)
            q=b.bone.matrix_local.to_quaternion();delta=Quaternion()
            side=1 if b.name.endswith('L') else -1;wave=math.sin(phase)*side
            if b.name in ['ArmL','ArmR']:
                delta=Quaternion((1,0,0),-wave*amplitude*.65)@Quaternion((0,0,1),-side*1.15)
            elif b.name in ['LegL','LegR']:delta=Quaternion((1,0,0),wave*amplitude)
            elif b.name in ['KneeL','KneeR']:delta=Quaternion((1,0,0),-max(0,-wave)*amplitude*.7)
            elif b.name=='Head':delta=Quaternion((0,0,1),math.sin(phase)*(.025 if amplitude else .04))
            elif b.name=='Spine1':delta=Quaternion((0,0,1),math.sin(phase)*.025)
            b.rotation_quaternion=q.inverted()@delta@q
            if b.name=='Skl_Root':b.location=q.inverted()@Vector((0,(1-math.cos(phase*2))*(.012 if amplitude else .002),0))
            b.keyframe_insert('rotation_quaternion',frame=frame,group=b.name);b.keyframe_insert('location',frame=frame,group=b.name)
rig.animation_data.action=bpy.data.actions['captain_toad.idle'];scene.frame_set(0)
scene.frame_end=60
source=ROOT/'source/blender/captain-toad.blend';bpy.ops.wm.save_as_mainfile(filepath=str(source))
bpy.ops.wm.open_mainfile(filepath=str(source))
asset=OUT/'captain-toad.glb'
bpy.ops.export_scene.gltf(filepath=str(asset),export_format='GLB',export_animations=True,export_animation_mode='ACTIONS',export_merge_animation='ACTION',export_extras=True,export_cameras=False,export_lights=False)
b=asset.read_bytes();g=json.loads(b[20:20+int.from_bytes(b[12:16],'little')]);clips=[a['name'] for a in g['animations']]
assert sorted(clips)==['captain_toad.idle','captain_toad.run','captain_toad.walk'],clips
assert g.get('skins') and len(b)<1000000
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
report=dict(passed=True,bytes=len(b),asset_sha256=sha(asset),source_sha256=sha(source),clips=clips,heightMeters=.9,bones=len(g['skins'][0]['joints']),triangles=sum(g['accessors'][p['indices']]['count']//3 for m in g['meshes'] for p in m['primitives']))
(OUT/'verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
