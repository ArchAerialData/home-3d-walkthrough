"""Save reversible wheel pivots in a separate native rig; no geometry/render changes."""
import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
source=ROOT/'source/blender/caillou-lexus-2012.blend'
before=hashlib.sha256(source.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
groups={}
for ob in list(bpy.context.scene.objects):
    if ob.type!='MESH' or not ob.name.startswith('wheel.') or 'overlay_id' not in ob:continue
    points=[ob.matrix_world@Vector(v) for v in ob.bound_box]
    center=sum(points,Vector())/8
    key=(center.x<-12.89304,center.y<.3048)
    groups.setdefault(key,[]).append((ob,points))
assert len(groups)==4
records=[]
for (front,left),members in groups.items():
    points=[p for _,ps in members for p in ps]
    center=Vector([(min(p[i] for p in points)+max(p[i] for p in points))/2 for i in range(3)])
    pivot=bpy.data.objects.new('rig.rx350.wheel.'+('front' if front else 'rear')+('.left' if left else '.right'),None)
    bpy.context.scene.collection.objects.link(pivot);pivot.location=center
    for ob,_ in members:
        matrix=ob.matrix_world.copy();ob.parent=pivot;ob.matrix_world=matrix
    records.append(dict(front=front,left=left,center=[center.x,center.z,-center.y],ids=[ob['overlay_id'] for ob,_ in members]))
assert sum(len(r['ids']) for r in records)==12
# Bind the original fitted inner lamp surfaces; never add external blocks.
signal_bindings=[]
for name,role in [('boot5.001','brake'),('boot9','brake'),('boot8','reverse')]:
    ob=bpy.data.objects[name]
    ob['vehicle_signal_role']=role
    signal_bindings.append(dict(id=ob['overlay_id'],role=role))
target=ROOT/'source/blender/lexus-driving-rig.blend'
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
assert hashlib.sha256(source.read_bytes()).hexdigest()==before
out=ROOT/'config/lexus-driving-rig.json';out.write_text(json.dumps(dict(source_sha256=before,rig_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),wheels=records,driverEye=[-13.02,1.38,.10],signalBindings=signal_bindings),indent=2)+'\n')
