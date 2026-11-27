"""Three Pinterest-led, original authored interior supplements. No rendering."""
import bpy,json,math,hashlib,sys
import numpy as np
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'core'))
from walkthrough.units import FT_TO_M as K
OUT=ROOT/'build/bailey';OUT.mkdir(parents=True,exist_ok=True)
inventory=json.loads((ROOT/'build/bailey-inventory.json').read_text())
rows=[r for r in inventory['objects'] if r['styleMask']&1]
wall_panels=[r for r in rows if r['id'] in ('source.mesh.000474','source.mesh.000475')]
MEDIA_CENTER=(min(r['bounds']['min'][0] for r in wall_panels)+max(r['bounds']['max'][0] for r in wall_panels))/2
SOFA_N=.204216+.03+.42
PALETTES=[
 dict(title='Walnut & Olive',wood='#70472e',wall='#e8dfce',accent='#697348',fabric='#bca781',secondary='#994f36',stone='#d1c3ab',tile='#70816b'),
 dict(title='Burgundy & Blue',wood='#743e2c',wall='#e5d8cc',accent='#6f303e',fabric='#8da6b4',secondary='#bf895a',stone='#d6c4b6',tile='#638792'),
 dict(title='Oak & Sea Glass',wood='#b19468',wall='#f0e9dc',accent='#88a899',fabric='#dfd6bc',secondary='#647f82',stone='#e2d8c6',tile='#a9c8bc')]
def linear(hex):
    a=np.array([int(hex[i:i+2],16)/255 for i in (1,3,5)])
    return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
protected={str(p.relative_to(ROOT)):sha(p) for p in [ROOT/'source/blender/house.blend',ROOT/'source/blender/patio-photo-assets.blend',ROOT/'source/blender/caillou-tv.blend']}
reports=[]
for version,palette in enumerate(PALETTES,1):
    if '--only-v3' in sys.argv and version!=3:
        reports.append(json.loads((OUT/f'bailey_v{version}.json').read_text()));continue
    bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene;scene.unit_settings.scale_length=1
    prefix=f'bailey_v{version}';mats={};groups={};colliders=[];object_bounds={};room='living';roof=False
    def material(key,color,rough=.7,metal=0,pattern=None):
        m=bpy.data.materials.new(f'mat.{prefix}.{key}');m.use_nodes=True;m['source_id']=m.name;m['overlay_material_id']=m.name
        bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*linear(color),1);bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
        if pattern:
            size=1024;y,x=np.mgrid[0:size,0:size]/size;rng=np.random.default_rng(401+version)
            c=linear(color);a=linear(palette['accent']);b=linear(palette['wall']);rgb=np.broadcast_to(c,(size,size,3)).copy()
            if pattern=='wood':
                grain=np.sin((x*71+np.sin(y*5)*.22)*math.pi)+.27*np.sin(x*277*math.pi);rgb*=1+grain[:,:,None]*.055
            elif pattern=='paper':
                rgb*=1+(.025*np.sin(y*64*math.pi))[:,:,None]
            elif pattern=='fabric':
                rgb*=1+(.04*np.sin(x*128*math.pi)+.035*np.sin(y*128*math.pi))[:,:,None]
            elif pattern=='rug':
                if version==1:mask=(np.sin(x*math.pi*12+np.sin(y*math.pi*6)*1.4)>.25)
                elif version==2:mask=((x*8)%1<.17)|((y*8)%1<.14)
                else:mask=(x*12)%1<.23
                rgb[mask]=a;rgb[(x<.03)|(x>.97)|(y<.03)|(y>.97)]=b
            elif pattern=='tile':
                rgb*=1+.05*rng.random((size,size,1));grout=(x*4%1<.025)|(y*8%1<.04);rgb[grout]=b
            elif pattern=='checker':rgb[((x*8).astype(int)+(y*8).astype(int))%2==0]=a
            elif pattern=='art':
                rgb[:]=b
                for cx,cy,r in [(.3,.4,.23),(.7,.65,.26),(.65,.22,.12)]:rgb[(x-cx)**2+(y-cy)**2<r*r]=a if cx<.5 else c
            elif pattern=='stone':rgb*=1+.045*np.sin(x*34+np.sin(y*18)*4)[:,:,None]
            rgb=np.clip(rgb+rng.normal(0,.0006,(size//8,size//8,1)).repeat(8,0).repeat(8,1),0,1)
            im=bpy.data.images.new(f'{prefix}.{pattern}.{key}',width=size,height=size,alpha=True)
            im.pixels.foreach_set(np.concatenate([rgb,np.ones((size,size,1))],axis=2).astype(np.float32).ravel());im.update();im.pack()
            tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=im;m.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color']);bs.inputs['Base Color'].default_value=(1,1,1,1)
            # Native packed tangent normals: fiber, grain and grout relief.
            h=rgb.mean(axis=2);ns=h.shape[0]
            if pattern in ('fabric','rug'):
                yy,xx=np.mgrid[0:ns,0:ns]/ns;h=.5+.08*np.sin(xx*128*math.pi)*np.sin(yy*128*math.pi)
            dx=np.roll(h,-1,1)-np.roll(h,1,1);dy=np.roll(h,-1,0)-np.roll(h,1,0)
            normals=np.stack([-dx*2,-dy*2,np.ones_like(h)],axis=2);normals/=np.linalg.norm(normals,axis=2)[:,:,None]
            normal=bpy.data.images.new(f'{prefix}.{key}.normal',width=ns,height=ns,alpha=True);normal.colorspace_settings.name='Non-Color'
            normal.pixels.foreach_set(np.concatenate([normals*.5+.5,np.ones((ns,ns,1))],axis=2).astype(np.float32).ravel());normal.update();normal.pack()
            nt=m.node_tree.nodes.new('ShaderNodeTexImage');nt.image=normal
            nm=m.node_tree.nodes.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.55
            m.node_tree.links.new(nt.outputs['Color'],nm.inputs['Color']);m.node_tree.links.new(nm.outputs['Normal'],bs.inputs['Normal'])
        mats[key]=m;return m
    material('floor_wood',['#b48d61','#aa865f','#c3ac82'][version-1],.55,pattern='wood');
    material('wood',palette['wood'],.48,pattern='wood');material('wall',palette['wall'],.9)
    material('accent',palette['accent'],.56);material('fabric',palette['fabric'],.9,pattern='fabric')
    material('rug',palette['fabric'],.95,pattern='rug');material('tile',palette['tile'],.28,pattern='tile')
    material('checker',palette['wall'],.5,pattern='checker');material('stone',palette['stone'],.4,pattern='stone')
    material('art',palette['secondary'],.85,pattern='art');material('secondary',palette['secondary'],.6)
    material('brass','#a18b58',.3,.7);material('paper','#f2e6cd',.82,pattern='paper');material('dark','#34332e',.52)
    def add(o,key):
        o.data.materials.clear();o.data.materials.append(mats[key]);groups.setdefault((room,key,roof),[]).append(o);return o
    def box(e,n,z,w,d,h,key,bevel=0):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(e,n,z));o=bpy.context.object;o.scale=(w,d,h);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        if bevel:
            mod=o.modifiers.new('soft_edges','BEVEL');mod.width=min(bevel,min(w,d,h)*.45);mod.segments=5
            bpy.ops.object.modifier_apply(modifier=mod.name)
            for face in o.data.polygons:face.use_smooth=True
            weighted=o.modifiers.new('weighted_surface_normals','WEIGHTED_NORMAL');weighted.keep_sharp=True
            bpy.ops.object.modifier_apply(modifier=weighted.name)
        return add(o,key)
    def sphere(e,n,z,w,d,h,key):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,radius=1,location=(e,n,z));o=bpy.context.object;o.scale=(w/2,d/2,h/2)
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        for p in o.data.polygons:p.use_smooth=True
        return add(o,key)
    def cyl(e,n,z,r,h,key,r2=None):
        bpy.ops.mesh.primitive_cone_add(vertices=48,radius1=r,radius2=r if r2 is None else r2,depth=h,location=(e,n,z));o=bpy.context.object
        for face in o.data.polygons:face.use_smooth=len(face.vertices)==4
        return add(o,key)
    def capture(name,fn,angle=0,center=None):
        before=set(scene.objects);fn();created=[o for o in scene.objects if o not in before]
        if angle:
            from mathutils import Matrix
            transform=Matrix.Translation(center)@Matrix.Rotation(angle,4,'Z')@Matrix.Translation(-Vector(center))
            for o in created:o.matrix_world=transform@o.matrix_world
        bpy.context.view_layer.update();pts=[o.matrix_world@Vector(v) for o in created for v in o.bound_box]
        lo=[min(p[i] for p in pts) for i in range(3)];hi=[max(p[i] for p in pts) for i in range(3)]
        object_bounds[name]={'min':lo,'max':hi}
        colliders.append(dict(id=f'{prefix}.{name}',bounds=[lo[1]/K,hi[1]/K,lo[0]/K,hi[0]/K],style_mask=1))
    def seam(e,n,z,w,d):
        curve=bpy.data.curves.new('upholstery.welt','CURVE');curve.dimensions='3D';curve.bevel_depth=.0025;curve.bevel_resolution=2
        pts=[];radius=.045
        for cx,cy,start in [(e+w/2-radius,n+d/2-radius,0),(e-w/2+radius,n+d/2-radius,90),(e-w/2+radius,n-d/2+radius,180),(e+w/2-radius,n-d/2+radius,270)]:
            for j in range(8):
                a=math.radians(start+j*90/7);pts.append((cx+radius*math.cos(a),cy+radius*math.sin(a),z,1))
        spline=curve.splines.new('POLY');spline.points.add(len(pts)-1)
        for point,co in zip(spline.points,pts):point.co=co
        spline.use_cyclic_u=True;o=bpy.data.objects.new('upholstery.welt',curve);scene.collection.objects.link(o)
        bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.convert(target='MESH');add(bpy.context.object,'fabric')
    def sofa(e,n,width):
        box(e,n,.25,width,.84,.22,'wood',.035)
        count=3 if version!=2 else 2
        for j in range(count):
            x=e-width/2+(j+.5)*width/count
            box(x,n+.04,.46,width/count-.035,.77,.23,'fabric',.09)
            seam(x,n+.04,.525,width/count-.055,.75)
            box(x,n-.32,.73,width/count-.035,.20,.53,'accent' if version==2 else 'fabric',.07)
        for x in [e-width/2+.08,e+width/2-.08]:
            box(x,n,.56,.13,.83,.36,'wood' if version==1 else 'fabric',.05)
            for yy in [n-.27,n+.27]:cyl(x,yy,.12,.045,.24,'wood')
        for x in [e-width*.3,e+width*.3]:box(x,n-.09,.72,.37,.15,.33,'rug',.07)
    def chair(e,n,angle=0,name='chair'):
        def make():
            for x in [e-.24,e+.24]:
                for y in [n-.23,n+.23]:cyl(x,y,.22,.025,.44,'wood')
                box(x,n,.55,.055,.61,.055,'wood',.01)
            box(e,n,.45,.57,.56,.14,'rug' if version==3 else 'fabric',.045)
            seam(e,n,.485,.55,.54)
            box(e,n-.25,.76,.60,.12,.52,'accent' if version==1 else 'fabric',.045)
        capture(name,make,angle,(e,n,0))
        object_bounds[name]['forward']=[-math.sin(angle),math.cos(angle)]
    # Existing TV is retained at its original 1.88m-wide source dimensions.
    sofa_center=(MEDIA_CENTER-.45,SOFA_N)
    capture('sofa',lambda:sofa(*sofa_center,2.85 if version!=2 else 2.65))
    # Lounge chair stays south of the entry circulation band and faces the TV.
    coffee_e=sofa_center[0]
    coffee_n=1.95 if version==3 else (1.95 if version==1 else 2.03)
    chair(2.95,2.30,math.atan2(-(MEDIA_CENTER-2.95),4.3434-2.30),'lounge_chair')
    if version==3:
        def chaise():
            e,n=sofa_center[0]-.95,SOFA_N+.99
            box(e,n,.25,.85,1.15,.22,'wood',.035)
            box(e,n,.46,.85,1.15,.32,'fabric',.12)
            for x in [e-.3,e+.3]:
                for y in [n-.41,n+.41]:cyl(x,y,.12,.045,.24,'wood')
        capture('chaise',chaise)
    def coffee():
        if version==1:
            box(coffee_e,coffee_n,.40,1.25,.65,.095,'wood',.045)
            for e in [coffee_e-.45,coffee_e+.45]:box(e,coffee_n,.20,.08,.46,.38,'wood',.015)
        else:
            e,n=coffee_e,coffee_n
            cyl(e,n,.40,.43 if version==3 else .53,.075,'stone' if version==3 else 'wood');cyl(e,n,.21,.23,.37,'wood',.29)
    capture('coffee_table',coffee)
    # Ribbed low media credenza; stays below and behind normal-size television.
    def console(e,n,w,h,d,front_axis='n'):
        box(e,n,h/2+.08,w,d,h,'wood',.015)
        for j in range(int(w/.085)):
            box(e-w/2+.05+j*.085,n-d/2-.012,h/2+.08,.025,.025,h-.07,'accent' if version==2 else 'wood',.008)
        for ee in [e-w*.4,e+w*.4]:cyl(ee,n,.08,.035,.16,'brass')
    capture('media_console',lambda:console(MEDIA_CENTER,4.13,2.20,.682,.43))
    box(4.50,1.80,.014,4.70,2.80,.025,'rug',.01)
    # Original paper lantern / sculptural lamp forms interpreted from board pins.
    def lamp(e,n,z,height):
        cyl(e,n,z+.035,.15,.07,'wood');cyl(e,n,z+height*.47,.014,height*.9,'brass')
        if version==1:sphere(e,n,z+height,.42,.42,.48,'paper')
        elif version==2:box(e,n,z+height,.34,.34,.38,'paper',.015)
        else:cyl(e,n,z+height,.26,.23,'paper',.16)
    capture('floor_lamp',lambda:lamp(2.10,1.75,0,1.35))
    capture('side_table',lambda:cyl(2.30,2.40,.28,.23,.53,'secondary'))
    lamp(2.30,2.40,.545,.36)
    # Dining: timber chairs for v1, upholstered curved seats for v2, striped bench for v3.
    room='dining'
    def dining_table():
        if version==2:
            cyl(8.10,1.21,.76,.61,.065,'stone');cyl(8.10,1.21,.37,.30,.72,'wood',.22)
        else:
            box(8.10,1.16,.76,1.85,.80,.075,'wood',.10)
            for e in [7.35,8.85]:box(e,1.16,.36,.12,.70,.72,'wood',.015)
    capture('dining_table',dining_table)
    if version==3:
        def bench():
            box(8.10,.55,.25,2.1,.48,.42,'wood',.03);box(8.10,.55,.50,2.1,.51,.16,'rug',.045);box(8.10,.32,.79,2.1,.12,.55,'rug',.045)
        capture('dining_bench',bench)
        for e in [7.55,8.65]:chair(e,1.73,math.pi,'dining_chair_'+str(e))
    else:
        for e,n,angle in [(7.45,.55,0),(8.75,.55,0),(7.45,1.73,math.pi),(8.75,1.73,math.pi)]:chair(e,n,angle,'dining_chair_'+str(e)+'_'+str(n))
    box(8.1,1.3,.012,2.75,2.1,.022,'rug',.008)
    # A ceramic vessel on the new tabletop avoids floating old table settings.
    cyl(8.1,1.21,.87,.12,.17,'secondary',.07);sphere(8.1,1.21,.98,.2,.2,.18,'accent')
    roof=True;cyl(8.1,1.21,2.45,.008,.70,'dark');sphere(8.1,1.21,2.12,.55,.55,.43,'paper');roof=False
    room='entry'
    # Rotate the new credenza to sit against the existing east-side entry wall.
    capture('entry_console',lambda:console(3.67,5.73,1.5,.74296,.36),math.pi/2,(3.67,5.73,0))
    lamp(3.65,5.15,.82296,.31)
    # Bedside objects are distinct new assets, with original bed placements intact.
    for room,e,n,z in [('bedroom_2',.48,11.64,.58),('bedroom_2',2.5,11.64,.58),('primary_bedroom',9.45,8.57,.58),('primary_bedroom',9.45,11.35,.58)]:lamp(e,n,z,.31)
    # Retained counter stools must count in passage clearance too.
    for first in (778,784,790):
        stool=[r for r in rows if int(r['id'].split('.')[-1]) in range(first,first+6)]
        lo=[min(r['bounds']['min'][i] for r in stool) for i in range(3)];hi=[max(r['bounds']['max'][i] for r in stool) for i in range(3)]
        colliders.append(dict(id=f'{prefix}.retained_stool.{first}',bounds=[-hi[2]/K,-lo[2]/K,lo[0]/K,hi[0]/K],style_mask=1))
    # Retained wall-side bench and plant pot were absent from source collisions.
    for label,numbers in [('window_bench',range(551,557)),('plant_pot',[540])]:
        selected=[r for r in rows if int(r['id'].split('.')[-1]) in numbers]
        lo=[min(r['bounds']['min'][i] for r in selected) for i in range(3)]
        hi=[max(r['bounds']['max'][i] for r in selected) for i in range(3)]
        colliders.append(dict(id=f'{prefix}.retained_{label}',bounds=[-hi[2]/K,-lo[2]/K,lo[0]/K,hi[0]/K],style_mask=1))
    # Native material carriers bind new finishes to existing architecture/furniture.
    # They are exported but hidden by the presentation manifest, never rendered.
    room='swatches';hidden=[]
    for key in mats:
        o=box(0,0,-10,.01,.01,.01,key);o['material_carrier']=True
    bindings={}
    used={r['material'] for r in rows}
    for old in inventory['materials']:
        mid=old.get('extras',{}).get('source_id');name=old['name'].split('.')[1].lower();key=None
        if mid not in used:continue
        if any(t in name for t in ['wall_art','wall_print','cabinet_top_art','door_wall_art']):key='art'
        elif any(t in name for t in ['rug','jute']):key='rug'
        elif any(t in name for t in ['sqtile','subway']):key='tile'
        elif 'wallpaper' in name or 'pink' in name:key='wall'
        elif any(t in name for t in ['counter','marble']):key='stone'
        elif any(t in name for t in ['mosaic','terrazzo','vinyl']):key='checker' if version==2 or 'vinyl' in name else 'tile'
        elif 'kpanel' in name or 'vanity' in name:key='accent' if version!=1 else 'wood'
        elif name=='oak':key='floor_wood'
        elif any(t in name for t in ['honey','walnut','beam']):key='wood'
        elif 'accent_paint' in name:key='accent'
        elif name=='dining_chair':key='fabric'
        elif name in ('wall','panel','white'):key='wall'
        elif any(t in name for t in ['weave','boucle','fabric','linen','bedding','bed_pillow']):key='fabric'
        elif any(t in name for t in ['navy','blush','olive','teal','pink']):key='accent'
        elif 'shade' in name:key='paper'
        if key:bindings[mid]=mats[key].name
    # Replace the source living/dining furniture and lamps, not structural pieces.
    prefixes=['furn.living.modular_sofa','furn.living.armchair','furn.living.ottoman','furn.living.coffee_table','furn.living.media_console','furn.living.side_table','fix.living.floor_lamp','fix.living.table_lamp','deco.living.rug','deco.living.books','deco.living.bowl_contents','furn.dining.dining_table','furn.dining.dining_chair','deco.dining.table_setting','deco.dining.dining_candle','deco.dining.vase_branches','deco.dining.rug','furn.entry.entry_console','fix.entry.table_lamp','fix.bedroom_2.bedside_lamp','fix.primary_bedroom.table_lamp']
    removed=sorted(r['id'] for r in rows if any(r['name'].startswith(p+'.') for p in prefixes))
    ids=[];roof_ids=[]
    for (room,key,isroof),objects in groups.items():
        bpy.ops.object.select_all(action='DESELECT')
        for o in objects:o.select_set(True)
        bpy.context.view_layer.objects.active=objects[0]
        if len(objects)>1:bpy.ops.object.join()
        o=bpy.context.object;o.name=f'furn.{room}.{prefix}_{key}'+('_ceiling' if isroof else '')
        oid=f'{prefix}.{room}.{key}'+('.ceiling' if isroof else '');o['overlay_id']=oid;o['overlay_cast_shadow']=room!='swatches';ids.append(oid)
        if room=='swatches':hidden.append(oid)
        if isroof:roof_ids.append(oid)
    triangles=sum(len(p.vertices)-2 for o in scene.objects if o.type=='MESH' for p in o.data.polygons)
    assert triangles<150000
    assert abs(object_bounds['media_console']['max'][2]-.762)<1e-5
    assert abs(object_bounds['entry_console']['max'][2]-.82296)<1e-5
    assert 'mat.source.000096' not in bindings,'Television must retain its screen material'
    assert abs((object_bounds['media_console']['min'][0]+object_bounds['media_console']['max'][0])/2-MEDIA_CENTER)<1e-5
    assert abs(object_bounds['sofa']['min'][1]-.204216-.03)<1e-5
    # Native-authored placement manifest: move the existing bed ensemble north
    # 35 cm, retaining every source vertex/material and Caillou's original pose.
    placements=[]
    for r in rows:
        if r['name'].startswith('deco.dining.bowl_contents.'):
            # Preserve the complete fruit ensemble, fully supported by each tabletop.
            delta=[(8.42 if version==2 else 8.65)-9.02208, .7925-.7833359981832504 if version==2 else .7975-.7833359981832504, 1.524-(1.21 if version==2 else 1.16)]
        elif r['id'] in ('source.mesh.000527','source.mesh.000531','source.mesh.000532'):
            delta=[MEDIA_CENTER-(r['bounds']['min'][0]+r['bounds']['max'][0])/2,0,0]
        elif r['id'] in ('source.mesh.000536','source.mesh.000537','source.mesh.000538','source.mesh.000539'):
            delta=[sofa_center[0]-4.45008,0,0]
        else:continue
        bounds={side:[a+b for a,b in zip(r['bounds'][side],delta)] for side in ('min','max')}
        placements.append(dict(rootSourceId=r['id'],meshSourceIds=[r['id']],translation=delta,originalBounds=r['bounds'],bounds=bounds))
    for r in rows:
        number=int(r['id'].split('.')[-1])
        if 867<=number<=943 and r['id'] not in removed:
            delta=[0,0,-.35] if number<=889 else [.2,0,0]
            bounds={side:[a+b for a,b in zip(r['bounds'][side],delta)] for side in ('min','max')}
            placements.append(dict(rootSourceId=r['id'],meshSourceIds=[r['id']],translation=delta,originalBounds=r['bounds'],bounds=bounds))
    colliders.append(dict(id=prefix+'.primary_bed',bounds=[28.2+.35/K,34.8+.35/K,24.4,32.1],style_mask=1))
    colliders.append(dict(id=prefix+'.primary_dresser',bounds=[23.7,25.4,25.6+.2/K,31.2+.2/K],style_mask=1))
    scene['placement_overrides']=json.dumps(placements)
    scene['material_bindings']=json.dumps(bindings);scene['hidden_source_ids']=json.dumps(removed);scene['colliders']=json.dumps(colliders)
    scene['design_reference']='Bailey Pinterest Interior, Materials Board and Bathroom sections viewed 2026-11-26. Original authored interpretations; no pin images redistributed.'
    native=ROOT/f'source/blender/{prefix}.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(native),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(native));assert json.loads(bpy.context.scene['material_bindings'])==bindings
    assert json.loads(bpy.context.scene['placement_overrides'])==placements
    asset=OUT/f'{prefix}.glb';bpy.ops.export_scene.gltf(filepath=str(asset),export_format='GLB',export_extras=True,export_animations=False)
    assert asset.stat().st_size<30000000
    report=dict(quality_revision=2,texture_resolution=1024,object_bounds=object_bounds,id=prefix,label=f'Bailey v{version}',caption=palette['title']+' · Pinterest-inspired interior mockup',baseStyle=0,hideSourceIds=removed,materialBindings=bindings,additionalColliders=colliders,excludedSourceColliderIndices=[43,46,47,48,49,50],overlay_ids=ids,hiddenOverlayIds=hidden,roofOverlayIds=roof_ids,triangles=triangles,meshes=len(ids),source_sha256=sha(native),asset_sha256=sha(asset),bytes=asset.stat().st_size,passed=True)
    report['placementOverrides']=placements;report['excludedSourceColliderIndices'].extend([44,45])
    (OUT/f'{prefix}.json').write_text(json.dumps(report,indent=2));reports.append(report)
assert all(sha(ROOT/p)==h for p,h in protected.items())
(OUT/'verification.json').write_text(json.dumps(dict(passed=True,protected=protected,variants=[dict(id=r['id'],triangles=r['triangles'],bytes=r['bytes']) for r in reports]),indent=2))
print(json.dumps([dict(id=r['id'],triangles=r['triangles'],bytes=r['bytes']) for r in reports]))
