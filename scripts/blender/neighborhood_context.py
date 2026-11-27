"""Small, texture-free surroundings estimated from the selected Earth footprint."""
import bpy, json, hashlib, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/context'; OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene; scene.unit_settings.scale_length=1
materials={}
for name,color in {'road':(.18,.19,.18),'concrete':(.52,.51,.46),'bark':(.22,.16,.10),'leaves':(.16,.28,.12),'leaves_light':(.23,.34,.16),'ground':(.20,.30,.12),'channel':(.16,.19,.13),'grate':(.19,.20,.19),'lamp_metal':(.045,.05,.055),'night_bulb':(1,.73,.38)}.items():
    m=bpy.data.materials.new('mat.caillou.context.'+name); m.diffuse_color=(*color,1); m.use_nodes=True
    m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*color,1)
    m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.9
    m['source_id']=m.name;m['overlay_material_id']=m.name; materials[name]=m
def finish(o,mat):
    o.data.materials.append(materials[mat]); o.name='site.context.'+mat
def box(e,n,z,x,y,h,mat):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(e,n,z));o=bpy.context.object;o.scale=(x,y,h)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);finish(o,mat)
# Streets follow the selected L-shaped footprint. Keep the existing drive fixed.
box(-23.4,44.15,-.10,7,121.7,.10,'road')
box(-10,-16.7,-.10,190,7,.10,'road')
# Pine Lake west arm and the parallel east residential street (estimated map scale).
box(-64.2,65,-.10,81.6,7,.10,'road')
box(65,44.15,-.10,7,121.7,.10,'road')
# Curb interrupted at the driveway mouth, plus the apron connection.
for lo,hi in [(-13.2,-1.8288),(2.4384,105)]:
    box(-19.83,(lo+hi)/2,.015,.16,hi-lo,.13,'concrete')
for lo,hi in [(-105,-27),(-19.8,-13),(-8.5,61.4),(68.6,85)]:
    box((lo+hi)/2,-13.12,.015,hi-lo,.16,.13,'concrete')
box(-18.65,.3048,-.068288,2.37,4.2672,.10,'concrete')
# Second street approach to the existing carport apron, per user markup.
box(-10.75,-6.7,-.068288,4.5,13.2,.10,'concrete')
for lo,hi in [(-13.2,61.4),(68.6,105)]:box(-27,(lo+hi)/2,.015,.16,hi-lo,.13,'concrete')
box(-10,-20.28,.015,190,.16,.13,'concrete')
for n in [61.4,68.6]:box(-66,n,.015,78,.16,.13,'concrete')
for e in [61.4,68.6]:box(e,45.9,.015,.16,118.2,.13,'concrete')
tree_positions=[]
# Sparse crowns outside the house/yard; merged by material after construction.
for e,n,r,h in [(-14,10,2.8,6),(-15,20,3,6.5),(-10,29,2.5,5.5),(20.5,-6,2.5,5.4),(30,12,3,6),(31,3,2.6,5.6),(15,-8,2.2,5)]:
    bpy.ops.mesh.primitive_cone_add(vertices=7,radius1=.22,radius2=.12,depth=h*.65,location=(e,n,h*.325))
    finish(bpy.context.object,'bark')
    tree_positions.append((e,n,r,h))
# User correction: this is drainage infrastructure, not a neighboring building.
# Replace only the source ground plane, leaving a real opening for the depression.
def quad(points,mat):
    mesh=bpy.data.meshes.new('context.terrain');mesh.from_pydata(points,[],[(0,1,2,3)]);mesh.update()
    uv=mesh.uv_layers.new(name='UVMap')
    for loop in mesh.loops:
        v=mesh.vertices[loop.vertex_index].co;uv.data[loop.index].uv=(v.x/(6*.3048),1-v.y/(6*.3048))
    ob=bpy.data.objects.new('site.context.terrain',mesh);scene.collection.objects.link(ob);finish(ob,mat)
z=-.08229600327014923
for e0,e1,n0,n1 in [(-115,21.7,-70,115),(29.7,95,-70,115),(21.7,29.7,-70,-10),(21.7,29.7,28,115)]:
    quad([(e0,n0,z),(e1,n0,z),(e1,n1,z),(e0,n1,z)],'ground')
# Grassy side slopes and a dry drainage bed. No speculative water animation.
quad([(21.7,-10,z),(24.5,-7,-1.1),(24.5,25,-1.1),(21.7,28,z)],'ground')
quad([(26.9,-7,-1.1),(29.7,-10,z),(29.7,28,z),(26.9,25,-1.1)],'ground')
quad([(21.7,-10,z),(29.7,-10,z),(26.9,-7,-1.1),(24.5,-7,-1.1)],'concrete')
quad([(24.5,25,-1.1),(26.9,25,-1.1),(29.7,28,z),(21.7,28,z)],'ground')
quad([(24.5,-7,-1.1),(26.9,-7,-1.1),(26.9,25,-1.1),(24.5,25,-1.1)],'channel')
# Concrete inlet apron, side cheeks and parallel safety bars at the street end.
for e in [23.8,27.6]:box(e,-7.8,-.35,.25,4.2,1.1,'concrete')
box(25.7,-9.6,.02,4.1,.4,.22,'concrete')
for j in range(10):box(24+j*.38,-7.8,-.12,.075,3.2,.10,'grate')
# Estimated nearby one-storey houses: neutral walls, pitched roofs and recessed windows.
# No imagery is embedded; roofs/trees follow the observed local residential character.
context_obstacles=[]
def obstacle(e,n,w,d):context_obstacles.append([e-w/2,e+w/2,-n-d/2,-n+d/2])
for e,n,w,d in [(-7,39,15,14),(-7,84,15,13),(-44,5,15,17),(-44,34,16,16),(-44,87,16,14),(46,6,15,17),(46,38,16,16),(46,84,16,14),(-65,-37,18,13),(-5,-38,17,14),(44,-38,17,13)]:
    box(e,n,1.45,w,d,2.9,'concrete');obstacle(e,n,w,d)
    mesh=bpy.data.meshes.new('context.roof');mesh.from_pydata([(e-w/2-.35,n-d/2-.35,2.9),(e+w/2+.35,n-d/2-.35,2.9),(e+w/2+.35,n+d/2+.35,2.9),(e-w/2-.35,n+d/2+.35,2.9),(e,n-d/2-.35,4.2),(e,n+d/2+.35,4.2)],[],[(0,4,5,3),(4,1,2,5),(0,1,4),(3,5,2)]);mesh.update()
    ob=bpy.data.objects.new('site.context.roof',mesh);scene.collection.objects.link(ob);finish(ob,'road')
    for offset in [-w*.27,w*.27]:box(e+offset,n-d/2-.015,1.55,2,.03,1.1,'grate')
    box(e,n-d/2-.03,1.05,.95,.04,2.1,'bark')
    if n<0:box(e,n+d/2+5,-.06,3.2,10,.04,'concrete')
for e,n in [(-75,10),(-82,40),(-62,91),(-9,58),(43,58),(79,10),(78,48),(5,-54),(-77,-52),(77,-48),(-96,86)]:
    bpy.ops.mesh.primitive_cone_add(vertices=7,radius1=.25,radius2=.12,depth=4,location=(e,n,2));finish(bpy.context.object,'bark');obstacle(e,n,.5,.5)
    tree_positions.append((e,n,3.1,6))
# Authored low-poly luminaires, batched by material. Runtime night illumination
# uses four unshadowed pooled lights, never a point light per fairy bulb.
from mathutils import Vector
def rod(a,b,r=.012,mat='lamp_metal'):
    a,b=Vector(a),Vector(b);v=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=6,radius=r,depth=v.length,location=(a+b)/2)
    o=bpy.context.object;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();finish(o,mat)
street_positions=[(-19.2,7),(8,-12.5),(-28,44),(-28,91),(-70,-12.5),(65,-22),(70,53),(-82,69)]
for e,n in street_positions:
    obstacle(e,n,.18,.18)
    rod((e,n,0),(e,n,4.8),.065)
    rod((e,n,4.8),(e-1,n,4.8),.045)
    box(e-1,n,4.75,.48,.25,.15,'lamp_metal')
    box(e-1,n,4.66,.38,.18,.025,'night_bulb')
for n in [2,8,14]:
    rod((19,n,0),(19,n,3.1),.035)
for n in [2,14]:
    rod((10.3,n,0),(10.3,n,3.1),.035)
bulb_positions=set()
for a,b in [((10.3,2,3.1),(19,8,3.1)),((19,8,3.1),(10.3,14,3.1)),((10.3,14,3.1),(19,14,3.1))]:
    points=[]
    for j in range(25):
        t=j/24;points.append(tuple(a[i]*(1-t)+b[i]*t-(.35*4*t*(1-t) if i==2 else 0) for i in range(3)))
    for p,q in zip(points,points[1:]):rod(p,q)
    for j,p in enumerate(points):
        if j%2:continue
        if p in bulb_positions:continue
        bulb_positions.add(p)
        rod(p,(p[0],p[1],p[2]-.12),.008)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8,ring_count=4,radius=.055,location=(p[0],p[1],p[2]-.16));finish(bpy.context.object,'night_bulb')
fixtures=[{'position':[-20.2,4.55,-7],'intensity':100,'distance':23},
          {'position':[7,4.55,12.5],'intensity':55,'distance':13},
          {'position':[14.6,2.65,-5],'intensity':22,'distance':10},
          {'position':[14.6,2.65,-12],'intensity':22,'distance':10}]
# Flush fixtures under the existing 8.075-foot carport/porch ceiling.
for e,n in [(-5.75,6.1),(-1.58,4.94)]:
    box(e,n,2.43,.42,.42,.055,'lamp_metal')
    box(e,n,2.393,.34,.34,.025,'night_bulb')
    fixtures.append({'position':[e,2.32,-n],'intensity':65,'distance':14})
# Broad, low-intensity pools along the new roads and open driving lawns.
for e,n in street_positions[2:]:fixtures.append({'position':[e-1,4.55,-n],'intensity':110,'distance':32})
# Two field-edge fixtures illuminate open grass without lighting every tree.
for e,n in [(-91,8),(79,91)]:
    rod((e,n,0),(e,n,5),.07);box(e,n,5,.55,.32,.14,'lamp_metal');box(e,n,4.91,.45,.25,.025,'night_bulb');obstacle(e,n,.18,.18)
    fixtures.append({'position':[e,4.8,-n],'intensity':140,'distance':38})
# One detailed leaf/branch prototype shared by all 18 surroundings trees.
# Reuse the existing botanical atlas at runtime; native source has its true material.
import sys
sys.path.insert(0,str(ROOT/'core'))
from walkthrough.botany import generate_canopy
with bpy.data.libraries.load(str(ROOT/'source/blender/house.blend'),link=False) as (src,dst):
    dst.materials=['mat.botanical.shared']
botanical=dst.materials[0]
g=generate_canopy([-3,-3,2.9],[3,3,8.1],'tree',187)
# Broader overlapping blades fill gaps without adding triangles or textures.
# Clamp to the original crown envelope so roads/buildings retain clearance.
for leaf in g['leaf_ranges']:
    base=leaf['base']
    for vi in range(leaf['vertex_start'],leaf['vertex_start']+leaf['vertex_count']):
        v=g['vertices'][vi]
        g['vertices'][vi]=tuple(max(lo,min(hi,base[a]+(v[a]-base[a])*1.5)) for a,(lo,hi) in enumerate(zip([-3,-3,2.9],[3,3,8.1])))
mesh=bpy.data.meshes.new('context.shared_leaf_branches');mesh.from_pydata(g['vertices'],[],g['faces']);mesh.update();mesh.materials.append(botanical)
uv=mesh.uv_layers.new(name='botanical.surface')
kinds={v:kind for face,kind in zip(g['faces'],g['material_indices']) for v in face}
variants={}
for i,leaf in enumerate(g['leaf_ranges']):
    for v in range(leaf['vertex_start'],leaf['vertex_start']+leaf['vertex_count']):variants[v]=i%3
for loop in mesh.loops:
    u,v=g['uvs'][loop.vertex_index];k=3 if kinds[loop.vertex_index] else variants.get(loop.vertex_index,1)
    uv.data[loop.index].uv=((k+.015+max(0,min(1,u))*.97)/4,.008+max(0,min(1,v))*.984)
for face in mesh.polygons:face.use_smooth=True
canopies=[]
for i,(e,n,r,h) in enumerate(tree_positions):
    ob=bpy.data.objects.new(f'site.context.tree.{i:02}',mesh);scene.collection.objects.link(ob)
    ob.location=(e,n,0);ob.scale=(r/3,r/3,h/6);ob.rotation_euler.z=i*2.39996
    ob['overlay_id']=f'caillou.context.tree.{i:02}';ob['reuse_source_material']='mat.botanical.shared';ob['overlay_cast_shadow']=False;ob['context_backdrop']=True;canopies.append(ob)
# Merge static material batches; tree mesh datablock remains shared.

ids=[o['overlay_id'] for o in canopies]
for name in materials:
    bpy.ops.object.select_all(action='DESELECT')
    objects=[o for o in scene.objects if o.type=='MESH' and o.data.materials[0]==materials[name]]
    if not objects: continue
    for o in objects:o.select_set(True)
    bpy.context.view_layer.objects.active=objects[0];bpy.ops.object.join();o=bpy.context.object
    o.name='site.context.'+name;o['overlay_id']='caillou.context.'+name;o['context_backdrop']=True;o['overlay_cast_shadow']=False;ids.append(o['overlay_id'])
    if name=='ground':o['reuse_source_material']='mat.source.000024'
triangles=sum(len(p.vertices)-2 for o in scene.objects if o.type=='MESH' for p in o.data.polygons)
assert triangles<500000
source=ROOT/'source/blender/neighborhood-context.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(source))
bpy.ops.wm.open_mainfile(filepath=str(source))
assert len([o for o in bpy.context.scene.objects if o.type=='MESH'])==len(ids)
# Export a lightweight binding placeholder; viewer reuses already-loaded atlas.
mesh=bpy.data.meshes.get('context.shared_leaf_branches')
placeholder=bpy.data.materials.new('mat.caillou.context.botanical');placeholder['source_id']=placeholder.name;placeholder['overlay_material_id']=placeholder.name
mesh.materials[0]=placeholder
asset=OUT/'neighborhood-context.glb'
bpy.ops.export_scene.gltf(filepath=str(asset),export_format='GLB',export_extras=True,export_animations=False)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert asset.stat().st_size<2500000
report=dict(passed=True,estimated=True,meshes=len(ids),triangles=triangles,textures=0,lights=0,overlay_ids=ids,bytes=asset.stat().st_size,asset_sha256=sha(asset),source_sha256=sha(source),revision=2,replaced_source_ids=['source.mesh.000097'],scope='Selected Earth area; street corner, apron, seven trees, grassy drainage channel and concrete grated inlet. The inferred rear building is removed; actual patio shed retained.')
report.update(revision=7,frontCeilingFixtures=2,leafCoverageScale=1.5,detailedTrees=len(tree_positions),sharedCanopyMeshes=1,leavesPerTree=g['metrics']['leaf_count'],dualStreetDriveway=True,nightFixtures=fixtures,fairyBulbs=len(bulb_positions),streetLamps=10,worldBounds=[-112,92,-112,67],drivingObstacles=context_obstacles,neighborHouses=11,scope='Estimated Springrock / Long Branch extensions, Pine Lake west arm, parallel east street, surrounding residential lawns and homes; existing house and drainage retained.')
(OUT/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
