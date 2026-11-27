"""Non-destructive rig for the user's supplied 2012 RX350; no rendering."""
import bpy,json,sys,hashlib,math,struct
from pathlib import Path
from mathutils import Vector
from array import array
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'build/imported-lexus';OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/models/source/lexus-2012/original.glb'))
bpy.context.view_layer.update()
def points(ob):return [ob.matrix_world@v.co for v in ob.data.vertices]
def bounds(ob):
 ps=points(ob);return [[min(p[i] for p in ps) for i in range(3)],[max(p[i] for p in ps) for i in range(3)]]
rows=[]
for name in ['door_dside_f3.001','door_dside_r3.001','door_pside_f3.001','door_pside_r3.001']:
 ob=bpy.data.objects[name];ps=points(ob);lo,hi=bounds(ob)
 edge=sorted([p for p in ps if lo[2]+.5<p.z<lo[2]+2.7],key=lambda p:p.y)[:15]
 rows.append({'name':name,'bounds':[lo,hi],'front_lower_edge':[list(p) for p in edge]})
(OUT/'native-inspection.json').write_text(json.dumps(rows,indent=2))

def mesh_digest(ob):
    m=ob.data;h=hashlib.sha256()
    for items,prop,size,kind in [(m.vertices,'co',3,'f'),(m.loops,'vertex_index',1,'i'),(m.polygons,'loop_total',1,'i'),(m.polygons,'material_index',1,'i'),(m.corner_normals,'vector',3,'f')]:
        values=array(kind,[0])*(len(items)*size);items.foreach_get(prop,values);h.update(values.tobytes())
    for layer in m.uv_layers:
        values=array('f',[0])*(len(layer.data)*2);layer.data.foreach_get('uv',values);h.update(values.tobytes())
    h.update(json.dumps([mat.name for mat in m.materials]).encode());return h.hexdigest()
def material_digest():
    records=[]
    for mat in bpy.data.materials:
        nodes=[]
        for node in mat.node_tree.nodes:
            inputs=[]
            for socket in node.inputs:
                if not hasattr(socket,'default_value'):continue
                val=socket.default_value
                if not isinstance(val,(int,float,str,bool)):
                    try:val=list(val)
                    except TypeError:val=str(val)
                inputs.append((socket.name,val))
            nodes.append((node.name,node.type,inputs,getattr(getattr(node,'image',None),'name',None)))
        records.append((mat.name,nodes,[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in mat.node_tree.links]))
    return hashlib.sha256(json.dumps(records,sort_keys=True).encode()).hexdigest()
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
baseline={o.name:mesh_digest(o) for o in meshes};materials_before=material_digest()
world_before={o.name:o.matrix_world.copy() for o in meshes}
archive=bpy.data.collections.new('_work.imported_stray_wheel');bpy.context.scene.collection.children.link(archive)
stray=['wheel.032','wheel.033']
for name in stray:
    ob=bpy.data.objects[name]
    for collection in list(ob.users_collection):collection.objects.unlink(ob)
    archive.objects.link(ob);ob.hide_render=True;ob.hide_set(True)
archive.hide_render=True
specs=[]
for root_name,label,location,angle in [('fl door','left.1',(10.54,-3.95,4.3),-60),('fr door','right.1',(3.235,-3.95,4.3),60),('rl door','left.2',(10.54,.71,4.3),-60),('rr door','right.2',(3.235,.71,4.3),60)]:
    root=bpy.data.objects[root_name];closed=root.matrix_world.copy()
    pivot=bpy.data.objects.new('door.rx2012_'+label+'.pivot',None);bpy.context.scene.collection.objects.link(pivot)
    pivot.location=location;pivot.rotation_mode='XYZ';pivot.empty_display_size=.2
    bpy.context.view_layer.update()
    root.parent=pivot;root.matrix_world=closed
    descendants=[o.name for o in root.children_recursive if o.type=='MESH']
    for frame,rotation in [(0,0),(30,math.radians(angle))]:
        pivot.rotation_euler.z=rotation;pivot.keyframe_insert('rotation_euler',index=2,frame=frame)
    pivot.animation_data.action.name='door.rx2012_'+label+'.open'
    for layer in pivot.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:key.interpolation='LINEAR'
    specs.append({'root':root_name,'pivot':pivot.name,'clip':pivot.animation_data.action.name,'angle_degrees':angle,'components':descendants})
scene=bpy.context.scene;scene.render.fps=30;scene.frame_start=0;scene.frame_end=30;scene.frame_set(0);bpy.context.view_layer.update()
def matrix_error(a,b):return max(abs(a[i][j]-b[i][j]) for i in range(4) for j in range(4))
closed_error=max(matrix_error(o.matrix_world,world_before[o.name]) for o in meshes)
assert closed_error<2e-5,closed_error
assert all(mesh_digest(o)==baseline[o.name] for o in meshes)
assert material_digest()==materials_before
scene['rig_notes']='User supplied 2012 RX350 by DogeAvalon2006 on Sketchfab (e4274b9fa36d4589b8221fe499121f4e), Free Standard license. Original description credits an unspecified GTA 3 model author. All imported mesh/UV/normal/material data preserved. Four rigid door hinges; hidden stray wheel retained in _work.'
scene['door_rig_manifest']=json.dumps(specs)
for image in bpy.data.images:
    if image.source=='FILE' and not image.packed_file:image.pack()
source=ROOT/'source/blender/lexus-2012-rigged.blend'
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(source),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene
assert all(mesh_digest(bpy.data.objects[name])==digest for name,digest in baseline.items())
assert material_digest()==materials_before
scene.frame_set(0);bpy.context.view_layer.update()
reopened_error=max(matrix_error(bpy.data.objects[name].matrix_world,matrix) for name,matrix in world_before.items());assert reopened_error<2e-5
checks=[]
for frame in (0,15,30):
    scene.frame_set(frame);bpy.context.view_layer.update()
    for spec in specs:
        pivot=bpy.data.objects[spec['pivot']];assert abs(pivot.rotation_euler.z-math.radians(spec['angle_degrees'])*frame/30)<1e-6
        for name in spec['components']:
            assert mesh_digest(bpy.data.objects[name])==baseline[name]
        checks.append({'door':spec['root'],'frame':frame,'angle_degrees':math.degrees(pivot.rotation_euler.z)})
    moving={name for spec in specs for name in spec['components']}
    assert all(matrix_error(bpy.data.objects[name].matrix_world,matrix)<2e-5 for name,matrix in world_before.items() if name not in moving)
scene.frame_set(0);bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT')
for ob in scene.objects:
    if ob.name not in stray:ob.select_set(True)
target=OUT/'lexus-2012-rigged.glb'
bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',use_selection=True,export_extras=True,export_yup=True,export_animations=True,export_animation_mode='ACTIONS',export_merge_animation='ACTION',export_current_frame=True)
report={'passed':True,'imported_meshes':len(baseline),'retained_meshes':len(baseline)-len(stray),'unchanged_mesh_uv_normal_material_hashes':baseline,'materials_hash':materials_before,'closed_matrix_error':closed_error,'reopened_matrix_error':reopened_error,'hidden_stray_meshes':stray,'doors':specs,'pose_checks':checks,'source':str(source.relative_to(ROOT)),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'export_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'export_bytes':target.stat().st_size,'license_status':'Sketchfab API: Free Standard; DogeAvalon2006; see assets/models/source/lexus-2012/SOURCE.md','rendered':False}
(OUT/'rig-verification.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:report[k] for k in ['passed','imported_meshes','retained_meshes','closed_matrix_error','reopened_matrix_error','export_bytes']}))
