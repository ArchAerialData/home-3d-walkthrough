"""Project-authored lightweight RX350 approximation; no rendering or downloaded mesh."""
import sys, math, json, hashlib
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(Path(__file__).parent))
import patio_photo as p
from walkthrough.units import FT_TO_M as K
OUT=ROOT/'build/lexus';OUT.mkdir(parents=True,exist_ok=True)
SOURCE=ROOT/'source/blender/caillou-lexus.blend'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
p.world=lambda v:(-42.3*K-v[1],1*K-v[0],v[2]-.06*K)
def finish(a,name,pivot=None):
    result=[]
    for mi,material in enumerate(p.M.values()):
        faces=[(f,sm) for f,idx,sm in zip(a.f,a.mi,a.smooth) if idx==mi]
        if not faces:continue
        ids=sorted({i for f,_ in faces for i in f});remap={v:i for i,v in enumerate(ids)}
        origin=pivot.location if pivot else Vector((0,0,0))
        mesh=bpy.data.meshes.new(name+'.'+material.name.split('.')[-1])
        mesh.from_pydata([Vector(a.v[i])-origin for i in ids],[],[[remap[i] for i in f] for f,_ in faces]);mesh.materials.append(material)
        for face,(_,smooth) in zip(mesh.polygons,faces):face.use_smooth=smooth
        ob=bpy.data.objects.new(mesh.name,mesh);bpy.context.scene.collection.objects.link(ob)
        ob['overlay_id']=mesh.name
        if pivot:
            ob.parent=pivot;ob['door_id']=pivot['door_id']
            if material==p.M['white']:ob['door_component']='leaf'
        result.append(ob)
    return result
def panel(a,points,m):a.add(points,[tuple(range(len(points)))],m)
def ring(a,points,r,m):
    for x,y in zip(points,points[1:]+points[:1]):a.rod(x,y,r,m,n=8)
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
    scene.render.fps=30;scene.frame_start=0;scene.frame_end=30
    for name,color,rough,metal in [('white',(.86,.87,.85),.24,.3),('black',(.012,.015,.019),.5,0),('chrome',(.62,.66,.69),.23,.85),('glass',(.035,.075,.095),.14,.3),('leather',(.075,.06,.047),.72,0),('light',(.85,.93,1),.2,.1),('red',(.5,.009,.014),.22,.2),('tire',(.022,.024,.026),.9,0)]:
        p.mat(name,color,rough,metal);mat=p.M[name];mat.name='mat.caillou.lexus.'+name;mat['source_id']=mat.name;mat['overlay_material_id']=mat.name
    from lexus_detail import build_geometry
    detail=build_geometry(p,finish,panel,ring)
    scene.frame_set(0);scene['model_basis']='User-approved lightweight 2021 Lexus RX350 approximation; manufacturer dimensions, authored geometry'
    scene['detail_revision']=json.dumps(detail)
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene=bpy.context.scene;meshes=[o for o in scene.objects if o.type=='MESH'];pivots=[o for o in scene.objects if o.animation_data]
    assert len(pivots)==4
    for frame,frac in [(0,0),(15,.5),(30,1)]:
        scene.frame_set(frame)
        for o in pivots:assert abs(abs(o.rotation_euler.z)-math.radians(62)*frac)<1e-5
    scene.frame_set(0);bpy.context.view_layer.update()
    detail=json.loads(scene['detail_revision'])
    assert detail['driver_side']=='left' and detail['steering_local'][0]>0
    from mathutils.bvhtree import BVHTree
    def bvh(objects):
        verts=[];faces=[]
        for ob in objects:
            offset=len(verts);verts.extend(ob.matrix_world@v.co for v in ob.data.vertices)
            faces.extend(tuple(offset+i for i in f.vertices) for f in ob.data.polygons)
        return BVHTree.FromPolygons(verts,faces)
    fixed=[o for o in meshes if o.name=='caillou.lexus.body.white' or o.name.startswith('caillou.lexus.wheels.')]
    static=bvh(fixed);clearances=[]
    for frame in (0,8,15,23,30):
        scene.frame_set(frame);bpy.context.view_layer.update()
        for pivot in pivots:
            panels=[o for o in meshes if o.parent==pivot and o.name.endswith('.white')]
            overlaps=len(bvh(panels).overlap(static));clearances.append({'door':pivot['door_id'],'frame':frame,'panel_body_wheel_intersections':overlaps})
    detail['clearance_checks']=clearances
    assert all(c['panel_body_wheel_intersections']==0 for c in clearances),clearances
    scene.frame_set(0);bpy.context.view_layer.update()
    # Export compact geometry for a CPU-only shape diagram (no Blender renderer).
    diagram=[]
    for o in meshes:
        color=list(o.data.materials[0].node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value)
        diagram.append({'id':o.name,'vertices':[list(o.matrix_world@v.co) for v in o.data.vertices],'faces':[list(f.vertices) for f in o.data.polygons],'color':color})
    (OUT/'shape-geometry.json').write_text(json.dumps(diagram))
    coords=[o.matrix_world@v.co for o in meshes for v in o.data.vertices]
    lo=[min(v[i] for v in coords) for i in range(3)];hi=[max(v[i] for v in coords) for i in range(3)]
    assert -57.3*K<lo[0]<hi[0]<-27.3*K and -6*K<lo[1]<hi[1]<8*K
    asset=OUT/'caillou-lexus.glb'
    bpy.ops.export_scene.gltf(filepath=str(asset),export_format='GLB',export_extras=True,export_yup=True,export_cameras=False,export_lights=False,export_animations=True,export_animation_mode='ACTIONS',export_merge_animation='ACTION',export_current_frame=True)
    triangles=0
    for o in meshes:o.data.calc_loop_triangles();triangles+=len(o.data.loop_triangles)
    report={'passed':True,'source_sha256':sha(SOURCE),'asset_sha256':sha(asset),'bytes':asset.stat().st_size,'triangles':triangles,'meshes':len(meshes),'bounds_blender':[lo,hi],'doors':[{'id':o['door_id'],'clip':o.animation_data.action.name} for o in pivots],'overlay_ids':sorted(o['overlay_id'] for o in meshes),'estimated_shape':True,'rendering_test':False}
    report['detail']=detail
    (OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':build()

