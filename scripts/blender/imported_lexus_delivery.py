"""Place the detailed rig and export native lossless meshopt delivery; no render."""
import bpy,json,math,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'build/imported-lexus'
source=ROOT/'source/blender/lexus-2012-rigged.blend';original_hash=hashlib.sha256(source.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;scene.frame_set(0);bpy.context.view_layer.update()
stray={'wheel.032','wheel.033'};meshes=[o for o in scene.objects if o.type=='MESH' and o.name not in stray]
points=[o.matrix_world@v.co for o in meshes for v in o.data.vertices]
lo=Vector([min(v[i] for v in points) for i in range(3)]);hi=Vector([max(v[i] for v in points) for i in range(3)])
center=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z));scale=4.89/(hi.y-lo.y)
parent=bpy.data.objects.new('caillou.rx2012.placement',None);scene.collection.objects.link(parent)
for ob in list(scene.objects):
    if ob!=parent and ob.parent is None:
        matrix=ob.matrix_world.copy();ob.parent=parent;ob.matrix_world=matrix
parent.matrix_world=Matrix.Translation((-12.89304,.3048,-.018288))@Matrix.Rotation(-math.pi/2,4,'Z')@Matrix.Diagonal((scale,scale,scale,1))@Matrix.Translation(-center)
specs=json.loads(scene['door_rig_manifest']);door_ids={}
for spec in specs:
    pivot=bpy.data.objects[spec['pivot']];did=spec['clip'].removesuffix('.open');pivot['door_id']=did
    for name in spec['components']:door_ids[name]=did
for i,ob in enumerate(sorted(meshes,key=lambda o:o.name)):
    ob['overlay_id']=f'caillou.rx2012.mesh.{i:03d}';ob['original_asset_name']=ob.name
    if ob.name in door_ids:
        ob['door_id']=door_ids[ob.name]
        if ob.name in ('door_dside_f3.001','door_pside_f3.001','door_dside_r3.001','door_pside_r3.001'):ob['door_component']='leaf'
for i,mat in enumerate(bpy.data.materials):
    mat['source_id']=f'mat.caillou.rx2012.{i:03d}';mat['overlay_material_id']=mat['source_id']
# The game-model import defaulted every material to metallic=1, including
# leather and transmission glass. Author physical surface roles in this separate
# delivery source; preserve the untouched imported rig, topology and UVs.
import numpy as np
glass_materials=[];interior_materials=[]
for mat in bpy.data.materials:
    bsdf=mat.node_tree.nodes.get('Principled BSDF') if mat.use_nodes else None
    if not bsdf:continue
    glass=bsdf.inputs['Transmission Weight'].default_value>.5
    bsdf.inputs['Metallic'].default_value=0
    if glass:
        for socket in ('Base Color','Alpha'):
            for link in list(bsdf.inputs[socket].links):mat.node_tree.links.remove(link)
        bsdf.inputs['Transmission Weight'].default_value=0
        bsdf.inputs['Base Color'].default_value=(.34,.43,.46,1)
        bsdf.inputs['Alpha'].default_value=.18 if mat.name=='Material_20' else .12
        bsdf.inputs['Roughness'].default_value=.18
        mat.surface_render_method='DITHERED'
        mat['vehicle_surface']='glass';glass_materials.append(mat.name)
    else:
        bsdf.inputs['Roughness'].default_value=.65
        if mat.name=='Material_3.003':bsdf.inputs['Roughness'].default_value=.3
        # Subtle light lift for very dark cabin atlases, retaining texel detail.
        if mat.name in ('Material_6.003','Material_4.003','Material_8.001'):
            pending=[link.from_node for link in bsdf.inputs['Base Color'].links];seen=set();image_nodes=[]
            while pending:
                node=pending.pop()
                if node in seen:continue
                seen.add(node)
                if node.type=='TEX_IMAGE':image_nodes.append(node)
                else:pending.extend(link.from_node for socket in node.inputs for link in socket.links)
            assert image_nodes,mat.name
            for node in image_nodes:
                original_image=node.image
                im=bpy.data.images.new('rx2012.daylight.'+mat.name,width=original_image.size[0],height=original_image.size[1],alpha=True)
                im.colorspace_settings.name=original_image.colorspace_settings.name
                pixels=np.empty(len(original_image.pixels),dtype=np.float32);original_image.pixels.foreach_get(pixels)
                pixels=pixels.reshape((-1,4));pixels[:,:3]=np.minimum(pixels[:,:3]*2.5+.06,1)
                im.pixels.foreach_set(pixels.ravel());im.update();im.pack();node.image=im
            mat['vehicle_surface']='cabin';interior_materials.append(mat.name)
for ob in meshes:
    if any(m.name in glass_materials for m in ob.data.materials):ob['overlay_cast_shadow']=False
bpy.context.view_layer.update()
points=[o.matrix_world@v.co for o in meshes for v in o.data.vertices]
bounds=[[min(v[i] for v in points) for i in range(3)],[max(v[i] for v in points) for i in range(3)]]
assert -17.465<bounds[0][0]<bounds[1][0]<-8.321
assert -1.8288<bounds[0][1]<bounds[1][1]<2.4384
scene['delivery_notes']='2012 RX350, exact source topology/UVs; corrected dielectric materials, transparent non-shadowing glass and lifted cabin albedo. Uniform 4.89m placement envelope. Original imported rig preserved.'
candidate=ROOT/'source/blender/caillou-lexus-2012.blend';bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
bpy.ops.object.select_all(action='DESELECT')
for ob in scene.objects:
    if ob.name not in stray:ob.select_set(True)
options=dict(export_format='GLB',use_selection=True,export_extras=True,export_yup=True,export_animations=True,export_animation_mode='ACTIONS',export_merge_animation='ACTION',export_current_frame=True)
plain=OUT/'placed-plain.glb';packed=OUT/'placed-meshopt.glb'
bpy.ops.export_scene.gltf(filepath=str(plain),**options)
# Blender's default exponential filter reduces geometry precision to 12 bits.
# Disable attribute filters for meshes/time/scale, retaining their exact bytes.
# Quaternion storage is fixed to int16 by the exporter: use its maximum precision.
from io_scene_gltf2.io.exp import meshopt
original_encoder=meshopt.MeshoptEncoder.encode_attribute
meshopt.QUAT_FILTER_BITS=16
def detail_encoder(name,data,stride,settings):
    return original_encoder(name if name in ('ROTATION','SK_ROTATION','GPU_ROTATION') else 'PRESERVE_EXACT',data,stride,settings)
meshopt.MeshoptEncoder.encode_attribute=staticmethod(detail_encoder)
scene.frame_set(0);bpy.context.view_layer.update()
bpy.ops.export_scene.gltf(filepath=str(packed),export_meshopt_compression_enable=True,**options)
assert hashlib.sha256(source.read_bytes()).hexdigest()==original_hash
report={'passed':True,'source_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'master_sha256':original_hash,'asset_sha256':hashlib.sha256(packed.read_bytes()).hexdigest(),'bounds_blender':bounds,'scale':scale,'meshes':len(meshes),'triangles':sum(len(o.data.polygons) for o in meshes),'overlay_ids':sorted(o['overlay_id'] for o in meshes),'doors':[{'id':s['clip'].removesuffix('.open'),'clip':s['clip']} for s in specs],'plain_bytes':plain.stat().st_size,'bytes':packed.stat().st_size,'detail':{'revision':3,'model_year':2012,'driver_side':'left','simplified_geometry':False,'compression':'EXT_meshopt_compression'},'rendering_test':False}
report['detail']['material_revision']=1
report['material_correction']={'glass':glass_materials,'cabin':interior_materials,'new_lights':0,'glass_casts_shadow':False}
(OUT/'delivery.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:report[k] for k in ['meshes','triangles','plain_bytes','bytes','scale']}))
