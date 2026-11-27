"""Editable photo-led patio supplement and protected full-house candidate.

No renderer is used. Dimensions are estimates anchored to the existing deck.
Run through scripts/build/patio_photo.py for pinned version and hash guards.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'core'))
from walkthrough.units import FT_TO_M

OUT=ROOT/'build/patio'
BLEND=ROOT/'source/blender/patio-photo-assets.blend'
ASSEMBLY=ROOT/'source/blender/house-patio-candidate.blend'
REPLACED=['source.mesh.'+str(i).zfill(6) for i in (22,106,107,178,314,315,316,317)]
M={}
RECORDS=[]
REMOVED_ASSETS={'site.patio.folding_chairs_left','site.patio.folding_chairs_right','site.patio.folding_tables','site.patio.folded_recliners','site.patio.chainlink'}
RNG=random.Random(1550)
YARD=json.loads((ROOT/'config/backyard-footprint.json').read_text())
SOFT_LIGHT=json.loads((ROOT/'config/soft-daylight.json').read_text())


def digest(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def write(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def world(p):
    # local u = along the house northward; v = outward eastward; z = up.
    return (32.6*FT_TO_M+p[1],p[0],p[2]-.02*FT_TO_M)


def mat(name,color,rough=.65,metal=0,texture=None,alpha=1):
    m=bpy.data.materials.new('mat.patio.'+name);m.use_nodes=True
    node=m.node_tree.nodes.get('Principled BSDF')
    node.inputs['Base Color'].default_value=(*color,alpha)
    node.inputs['Roughness'].default_value=rough;node.inputs['Metallic'].default_value=metal
    node.inputs['Alpha'].default_value=alpha
    if alpha<1:m.surface_render_method='BLENDED'
    if texture:
        tex=m.node_tree.nodes.new('ShaderNodeTexImage')
        tex.image=bpy.data.images.load(str(ROOT/'assets/textures/baked/patio'/f'{texture}.png'),check_existing=True)
        tex.image.pack();m.node_tree.links.new(tex.outputs['Color'],node.inputs['Base Color'])
        normal_path=ROOT/'assets/textures/baked/patio'/f'{texture}_normal.png'
        if normal_path.exists():
            tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(normal_path),check_existing=True)
            tex.image.colorspace_settings.name='Non-Color';tex.image.pack()
            norm=m.node_tree.nodes.new('ShaderNodeNormalMap');norm.inputs['Strength'].default_value=.2
            m.node_tree.links.new(tex.outputs['Color'],norm.inputs['Color']);m.node_tree.links.new(norm.outputs['Normal'],node.inputs['Normal'])
    M[name]=m


class Asset:
    def __init__(self,name,refs,origin=(0,0,0),angle=0,estimated=True):
        self.name='site.patio.'+name;self.refs=refs;self.origin=origin;self.angle=angle
        self.v=[];self.f=[];self.mi=[];self.uv=[];self.smooth=[];self.estimated=estimated

    def add(self,vs,fs,material,uvs=None,smooth=False):
        offset=len(self.v);c,s=math.cos(self.angle),math.sin(self.angle)
        for x,y,z in vs:
            self.v.append(world((self.origin[0]+c*x-s*y,self.origin[1]+s*x+c*y,self.origin[2]+z)))
        for i,f in enumerate(fs):
            # u/v -> ENU swaps axes, so reverse winding and its UV corners.
            self.f.append(tuple(offset+j for j in reversed(f)));self.mi.append(list(M).index(material));self.smooth.append(smooth)
            self.uv.append(list(reversed(uvs[i] if uvs else [(vs[j][0],vs[j][2]+vs[j][1]) for j in f])))

    def box(self,p,size,m):
        x,y,z=p;a,b,c=[n/2 for n in size]
        vs=[(x+dx*a,y+dy*b,z+dz*c) for dx,dy,dz in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
        fs=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        uv=[]
        for f in fs:
            axes=sorted(range(3),key=lambda a:max(vs[i][a] for i in f)-min(vs[i][a] for i in f),reverse=True)[:2]
            uv.append([(vs[i][axes[0]],vs[i][axes[1]]) for i in f])
        self.add(vs,fs,m,uv)

    def rod(self,a,b,r,m,r2=None,n=10):
        a,b=Vector(a),Vector(b);axis=(b-a).normalized()
        u=axis.cross(Vector((0,0,1)))
        if u.length<.001:u=axis.cross(Vector((0,1,0)))
        u.normalize();v=axis.cross(u);r2=r if r2 is None else r2
        vs=[tuple(p+rr*(u*math.cos(i*math.tau/n)+v*math.sin(i*math.tau/n))) for p,rr in ((a,r),(b,r2)) for i in range(n)]
        fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        self.add(vs,fs,m,smooth=True)

    def disc(self,p,r,h,m,n=64):
        x,y,z=p;vs=[(x+r*math.cos(i*math.tau/n),y+r*math.sin(i*math.tau/n),z+d) for d in (-h/2,h/2) for i in range(n)]
        fs=[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        uv=[[(.5+(vs[j][0]-x)/(2*r),.5+(vs[j][1]-y)/(2*r)) for j in f] for f in fs]
        self.add(vs,fs,m,uv)

    def cushion(self,p,size,m='linen',power=.3,segments=(32,12)):
        # Superellipsoid gives an inflated rectangular cushion with curved seams.
        def sp(x):return math.copysign(abs(x)**power,x)
        vs=[];n,k=segments
        for j in range(k+1):
            phi=-math.pi/2+j*math.pi/k
            for i in range(n):
                t=i*math.tau/n
                vs.append((p[0]+size[0]/2*sp(math.cos(phi))*sp(math.cos(t)),p[1]+size[1]/2*sp(math.cos(phi))*sp(math.sin(t)),p[2]+size[2]/2*sp(math.sin(phi))))
        fs=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(k) for i in range(n)]
        self.add(vs,fs,m,smooth=True)

    def finish(self):
        mesh=bpy.data.meshes.new(self.name+'.mesh');mesh.from_pydata(self.v,[],self.f);mesh.update()
        for m in M.values():mesh.materials.append(m)
        uv=mesh.uv_layers.new(name='UVMap')
        for p,mi,coords,sm in zip(mesh.polygons,self.mi,self.uv,self.smooth):
            p.material_index=mi;p.use_smooth=sm
            for i,co in zip(p.loop_indices,coords):uv.data[i].uv=co
        o=bpy.data.objects.new(self.name,mesh);bpy.data.collections['site.patio.photos'].objects.link(o)
        o['patio_id']=self.name;o['photo_refs']=','.join(self.refs);o['dimension_basis']='estimated; original deck anchor' if self.estimated else 'original deck dimensions'
        mesh.calc_loop_triangles()
        RECORDS.append({'id':self.name,'photos':self.refs,'vertices':len(mesh.vertices),'triangles':len(mesh.loop_triangles),'bounds_m':[[min(v[a] for v in self.v) for a in range(3)],[max(v[a] for v in self.v) for a in range(3)]],'estimated':self.estimated})
        return o


def seating(name,u,v,angle=0,width=.7,sofa=False):
    a=Asset(name,['0552','0553','0555','0556','0557'],(u,v,0),angle)
    for x in (-width/2+.045,width/2-.045):
        for y in (-.30,.30):
            a.rod((x*1.03,y*1.1,.02),(x,y,.42),.021,'iron')
            a.box((x*1.03,y*1.1,.015),(.075,.075,.025),'iron')
        a.rod((x,-.30,.4),(x,-.35,.95),.019,'iron')
        a.rod((x,-.34,.68),(x,.32,.62),.025,'iron')
        a.rod((x,.29,.42),(x,.32,.62),.018,'iron')
        a.rod((x,-.31,.43),(x,.31,.43),.024,'iron')
    for y in (-.30,.30):a.rod((-width/2,y,.40),(width/2,y,.40),.024,'iron')
    for z in (.47,.72,.96):a.rod((-width/2,-.35,z),(width/2,-.35,z),.017,'iron')
    for x in (-width*.27,width*.27):a.rod((x,-.35,.47),(x*.7,-.35,.94),.016,'iron')
    count=3 if sofa else 1
    for i in range(count):
        x=-width/2+(i+.5)*width/count
        a.cushion((x,0,.49),(width/count-.025,.66,.16))
        a.cushion((x,-.29,.79),(width/count-.035,.16,.53))
        # piping follows all four seat edges.
        for yy in (-.31,.31):a.rod((x-width/count/2+.03,yy,.52),(x+width/count/2-.03,yy,.52),.004,'piping')
    if not sofa:
        a.cushion((0,-.20,.72),(.37,.15,.30),'pillow')
        for x in (-.11,.11):a.box((x,-.115,.72),(.012,.006,.23),'olive')
    return a.finish()


def sling(name,u,v,angle=0,tall=False,wicker=False):
    a=Asset(name,['0550'] if tall else ['0554','0555','0557'],(u,v,0),angle)
    h=.73 if tall else .43;w=.50;d=.46;material='wicker' if wicker else 'sling'
    for x in (-w/2,w/2):
        for y in (-d/2,d/2):a.rod((x*1.12,y*1.13,.015),(x,y,h),.018,'silver' if tall else 'iron')
        a.rod((x,-d/2,h),(x,-d/2-.08,h+.47),.018,'silver' if tall else 'iron')
        a.rod((x,-d/2,h+.25),(x,d/2,h+.22),.021,'woodarm' if not wicker else 'wicker')
        a.rod((x,d/2,h),(x,d/2,h+.22),.016,'silver' if tall else 'iron')
        if tall:a.rod((x,-d/2,.26),(x,d/2,.26),.015,'silver')
    a.box((0,0,h),(w,d,.025),material)
    a.box((0,-d/2-.045,h+.24),(w-.025,.03,.42),material)
    for z in (h,h+.46):a.rod((-w/2,-d/2-.07,z),(w/2,-d/2-.07,z),.016,'silver' if tall else 'iron')
    if tall:a.rod((-w/2,d/2,.26),(w/2,d/2,.26),.016,'silver')
    return a.finish()


def folding(name,u,v,count=5,angle=0):
    a=Asset(name,['0551','0552','0553','0555'],(u,v,0),angle)
    for i in range(count):
        y=i*.065
        for x in (-.22,.22):
            a.rod((x,y+.14,.02),(x,y,.97),.019,'white')
            a.rod((x,y+.03,.05),(x,y-.02,.76),.017,'white')
        a.cushion((0,y,.84),(.43,.045,.23),'white',.35)
        a.box((0,y+.055,.47),(.42,.055,.46),'white')
        a.box((0,y+.091,.47),(.34,.012,.35),'cream')
        for z in (.16,.32,.66):a.rod((-.21,y+.065,z),(.21,y+.065,z),.012,'white')
    a.finish()


def covered_grill(name,u,v,width=1.2,chimney=False):
    a=Asset(name,['0551'] if chimney else ['0556','0557'],(u,v,0))
    # Draped cover with shaped shoulders, skirt and low-amplitude folds.
    rings=[(.06,width*.49,.32),(.22,width*.51,.35),(.70,width*.50,.36),(.96,width*.44,.30),(1.18,width*.35,.24),(1.24,width*.28,.18)]
    n=48;vs=[]
    for j,(z,xr,yr) in enumerate(rings):
        for i in range(n):
            t=i*math.tau/n;wr=1+.018*math.sin(i*4+j*.6)
            vs.append((xr*math.copysign(abs(math.cos(t))**.45,math.cos(t))*wr,yr*math.copysign(abs(math.sin(t))**.45,math.sin(t))*wr,z+.012*math.sin(i*3+j)))
    fs=[tuple(reversed(range(n))),tuple(range((len(rings)-1)*n,len(rings)*n))]+[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(rings)-1) for i in range(n)]
    a.add(vs,fs,'cover',smooth=True)
    for x in (-width*.4,width*.4):a.rod((x,0,.02),(x,0,.22),.045,'iron')
    for x in (-width*.45,width*.45):a.rod((x,-.18,.10),(x,.01,.10),.095,'rubber',n=20)
    if chimney:
        a.cushion((-width*.40,-.08,1.18),(.18,.23,.61),'cover',.45)
        a.box((width*.48,-.05,.82),(.28,.40,.47),'cover')
    a.finish()


def structure():
    length=39.6*FT_TO_M;depth=12*FT_TO_M;covered=27*FT_TO_M
    a=Asset('deck',['0550','0554','0555','0556'],estimated=False)
    # Full boards span the depth; narrow joints and two fasteners at each joist.
    count=round(length/.14);pitch=length/count
    for i in range(count):
        u=(i+.5)*pitch;a.box((u,depth/2,-.035),(pitch-.004,depth,.07),'deck')
        for v in (.13,1.35,2.55,depth-.13):
            for du in (-.042,.042):a.disc((u+du,v,.001),.0026,.001,'iron',6)
    a.box((length/2,depth,-.085),(length,.035,.16),'deck');a.finish()
    a=Asset('canopy',['0550','0555','0556','0557'],estimated=False)
    a.box((covered/2,depth/2,2.49),(covered+.15,depth+.13,.05),'cream')
    for i in range(120):a.box(((i+.5)*covered/120,depth/2,2.46),(.013,depth,.015),'cream')
    for v in (0,depth-.06):a.box((covered/2,v,2.37),(covered+.12,.11,.19),'sage')
    for u in (.4*FT_TO_M,9.2*FT_TO_M,18*FT_TO_M,26.8*FT_TO_M):
        a.box((u,depth-.06,1.19),(.09144,.09144,2.38),'sage')
        a.box((u,depth/2,2.39),(.07,depth,.12),'cream')
    # Gutter along the outer beam and a downspout at the bar end.
    a.box((covered/2,depth+.055,2.40),(covered+.15,.10,.10),'cream')
    for aa,bb in [((.16,depth+.06,2.4),(.16,depth+.06,2.1)),((.16,depth+.06,2.1),(.16,depth-.12,1.96)),((.16,depth-.12,1.96),(.16,depth-.12,.12))]:a.rod(aa,bb,.035,'cream',n=8)
    a.finish()

    # Orange glazed patio leaf: retain the source opening and open-pose envelope.
    # In the assembled model it follows the existing animated hinge.
    a=Asset('orange_glazed_door',['0553','0555'],(10.14*FT_TO_M,(30.60-32.6)*FT_TO_M,0))
    w=2.9*FT_TO_M;h=6.72*FT_TO_M;bottom=.06*FT_TO_M
    for v in (-w/2+.052,w/2-.052):a.box((0,v,bottom+h/2),(.12*FT_TO_M,.104,h),'orange')
    for z,hh in ((bottom+.11,.22),(bottom+h-.06,.12)):
        a.box((0,0,z),(.12*FT_TO_M,w-.208,hh),'orange')
    a.box((0,0,bottom+.22+(h-.34)/2),(.006,w-.208,h-.34),'glass')
    for v in (-w/2+.115,w/2-.115):a.box((.02,v,bottom+.22+(h-.34)/2),(.018,.025,h-.34),'cream')
    for z in (bottom+.22,bottom+h-.12):a.box((.02,0,z),(.018,w-.208,.025),'cream')
    a.rod((-.02,-w/2+.055,1.0),(-.07,-w/2+.055,1.0),.025,'silver',n=16)
    a.finish()
    a=Asset('facade_battens',['0552','0555','0557'])
    openings=[(.64,1.95,.244,2.043),(2.195,3.109,0,2.073),(5.151,6.279,1.097,2.012),(8.291,9.205,.610,2.103),(9.997,10.912,.610,2.103)]
    for i in range(46):
        u=i*length/45
        segments=[(0,2.32)]
        for lo,hi,bot,top in openings:
            if lo-.08<u<hi+.08:segments=[(0,max(0,bot-.07)),(top+.07,2.32)]
        for lo,hi in segments:
            if hi>lo:a.box((u,-.008,(lo+hi)/2),(.035,.028,hi-lo),'siding')
    a.box((length/2,-.015,2.28),(length,.05,.14),'sage');a.finish()
    depth=YARD['rear_wall_to_fence_m'];length=YARD['rear_boundary_length_m'];start=YARD['south_end_u_m'];side=YARD['side_return_length_m'];front=YARD['front_return_length_m']
    for tag,origin,angle,total in [('end',(start,depth/2,0),math.pi/2,depth),('back',(start+length/2,depth,0),0,length),('side',(start+length,depth-side/2,0),math.pi/2,side),('front_return',(start+length-front/2,depth-side,0),0,front)]:
        a=Asset('fence_'+tag,['0550','0551','0554','0556'],origin,angle)
        bays=math.ceil(total/2.2)
        for u in [i*total/bays-total/2 for i in range(bays+1)]:a.box((u,0,.88),(.11,.11,1.90),'cedar')
        for j in range(12):a.box((0,0,.07+j*.151),(total,.037,.139),'cedar')
        a.box((0,0,1.85),(total,.095,.045),'cedar');a.finish()
    a=Asset('gate',['0550','0551','0553'],(-.20,1.37,0),math.pi/2)
    for j in range(12):a.box((0,.028,.07+j*.151),(1.05,.045,.139),'cedar')
    for x in (-.48,.48):a.box((x,0,.90),(.065,.06,1.83),'cedar')
    for z in (.35,1.40):a.box((-.42,.065,z),(.25,.025,.04),'iron')
    a.box((.40,.065,1.0),(.13,.04,.035),'iron');a.finish()
    a=Asset('block_screen',['0551','0553'],(-.10,.46,0))
    a.box((0,0,.96),(.17,1.05,1.92),'mortar')
    for row in range(9):
        for col in range(3):a.box((.09,-.51+col*.39+(row%2)*.19,.11+row*.21),(.018,.375,.195),'block')
    a.finish()


def furnishings():
    seating('sofa',4.65,.54,width=2.15,sofa=True)
    seating('lounge_chair_bar_end',3.06,1.50,-math.pi/2)
    seating('lounge_chair_dining_end',6.32,1.53,math.pi/2)
    a=Asset('rug',['0552','0553','0555'],(4.67,1.45,0))
    a.add([(-1.85,-1.05,.004),(1.85,-1.05,.004),(1.85,1.05,.004),(-1.85,1.05,.004)],[(0,1,2,3)],'rug',[[(0,0),(1,0),(1,1),(0,1)]]);a.finish()
    a=Asset('coffee_table',['0552','0553','0555','0556'],(4.65,1.65,0))
    for i in range(4):a.box((0,(i-1.5)*.178,.46),(1.37,.173,.035),'table_wood')
    for x in (-.65,.65):
        a.box((x,0,.435),(.035,.73,.055),'silver')
        for y in (-.32,.32):a.box((x,y,.23),(.04,.04,.46),'silver')
    a.finish()
    a=Asset('wall_tv',['0552','0553','0555'],(3.91,.015,1.84))
    a.box((0,0,0),(1.28,.065,.73),'black');a.box((0,.036,0),(1.25,.006,.70),'screen')
    a.rod((-.2,-.015,-.34),(-.2,-.015,-1.37),.004,'black');a.finish()
    covered_grill('covered_pellet_grill',.65,.55,1.05,True)
    covered_grill('covered_large_grill',6.55,3.04,1.45)
    a=Asset('bar_table',['0550','0553','0556'],(1.02,2.64,0))
    a.box((0,0,1.04),(.95,.95,.035),'silver')
    for x in (-.19,.19):a.rod((x,0,.06),(x,0,1.02),.032,'silver')
    for angle in (0,math.pi/2):
        a.rod((-.43*math.cos(angle),-.43*math.sin(angle),.035),(.43*math.cos(angle),.43*math.sin(angle),.035),.045,'silver')
    a.finish()
    for i in range(4):
        t=i*math.pi/2
        sling(f'bar_stool_{i+1}',1.02+.78*math.sin(t),2.64-.78*math.cos(t),t,True)
    a=Asset('round_dining_table',['0554','0557'],(10.18,1.67,0))
    a.disc((0,0,.758),.77,.035,'iron');a.disc((0,0,.779),.756,.004,'table_photo')
    a.rod((0,0,.08),(0,0,.75),.065,'iron')
    for i in range(4):
        t=i*math.pi/2;a.rod((0,0,.17),(.59*math.cos(t),.59*math.sin(t),.04),.028,'iron')
    a.finish()
    for i in range(6):
        t=i*math.tau/6;sling(f'dining_chair_{i+1}',10.18+1.03*math.sin(t),1.67-1.03*math.cos(t),t,wicker=True)
    folding('folding_chairs_left',1.95,.31,5)
    folding('folding_chairs_right',3.20,.27,5)
    a=Asset('folding_tables',['0553','0555','0556','0557'],(4.55,2.32,0))
    for i in range(3):
        y=i*.075;a.box((0,y,.64),(1.22,.055,1.10),'white')
        for x in (-.61,.61):a.box((x,y,.64),(.025,.075,1.12),'silver')
        for z in (.10,1.19):a.box((0,y,z),(1.24,.07,.025),'silver')
        a.box((0,y+.04,1.15),(.18,.035,.035),'black')
        for x in (-.45,.45):a.box((x,y+.04,.75),(.028,.025,.65),'silver')
    a.finish()
    a=Asset('folded_recliners',['0553','0555'],(2.78,2.22,0))
    for i in range(3):
        y=i*.085;a.box((0,y,.76),(.48,.055,.95),'sling')
        for x in (-.25,.25):a.rod((x,y+.12,.1),(x,y-.06,1.3),.021,'silver')
        a.rod((-.25,y,1.29),(.25,y,1.29),.022,'silver')
    a.finish()
    sling('spare_sling_chair',6.92,.48)
    a=Asset('clear_shell_chair',['0552','0555','0557'],(6.30,.42,0))
    a.cushion((0,0,.45),(.47,.43,.045),'glass',.6);a.cushion((0,-.18,.71),(.45,.065,.48),'glass',.65)
    for x in (-.17,.17):
        for y in (-.16,.16):a.rod((x*1.3,y*1.3,.01),(x,y,.44),.011,'silver')
    a.finish()
    a=Asset('console',['0555','0556','0557'],(7.54,.29,0))
    for i in range(3):a.box((0,(i-1)*.18,.86),(1.43,.176,.045),'table_wood')
    for x in (-.66,.66):
        for y in (-.22,.22):a.box((x,y,.42),(.075,.075,.84),'table_wood')
    a.box((0,0,.15),(1.37,.49,.04),'table_wood');a.box((0,-.21,.48),(1.35,.035,.66),'table_wood')
    # Blue perforated board stored beneath the console (visible in 0557).
    a.box((0,.245,.45),(.69,.025,.57),'blue')
    for x in range(6):
        for z in range(5):a.rod((-.285+x*.114,.259,.23+z*.105),(-.285+x*.114,.262,.23+z*.105),.028,'black',n=12)
    a.finish()


def accessories():
    a=Asset('cooler',['0553','0557'],(3.3,.84,0))
    a.cushion((0,0,.21),(.52,.36,.42),'white',.25);a.box((0,0,.43),(.54,.38,.065),'cream')
    for x in (-.18,.18):a.box((x,.19,.38),(.04,.018,.08),'black')
    for i in range(11):
        x=RNG.uniform(-.21,.21);z=RNG.uniform(.08,.33);a.rod((x,.181,z),(x,.184,z),RNG.uniform(.015,.037),('blue','olive','gold')[i%3],n=12)
    a.cushion((0,0,.49),(.47,.30,.07),'rust',.6);a.finish()
    a=Asset('lantern_and_cup',['0553','0556','0557'],(4.45,1.65,.48))
    a.disc((0,0,.04),.065,.08,'rubber',24);a.disc((0,0,.12),.052,.09,'glass',24)
    a.disc((0,0,.19),.065,.026,'iron',24)
    for x in (-.024,.024):a.box((x,0,.13),(.014,.025,.11),'yellow')
    for x in (-.05,.05):a.rod((x,0,.19),(x,0,.25),.004,'iron')
    a.rod((-.05,0,.25),(.05,0,.25),.004,'iron')
    a.rod((.47,.06,0),(.47,.06,.075),.034,'white',.025,24)
    a.disc((.47,.06,.076),.022,.001,'blue',24);a.box((.55,-.08,.001),(.18,.025,.002),'white');a.finish()
    a=Asset('bar_bin',['0550'],(.42,1.88,0))
    a.cushion((0,0,.31),(.32,.35,.61),'rubber',.35);a.cushion((0,0,.62),(.34,.37,.07),'black',.4);a.finish()
    a=Asset('console_small_items',['0556','0557'],(7.54,.29,.89))
    a.box((-.48,0,.04),(.35,.16,.08),'black')
    for z in (.03,.06,.09,.12):a.disc((.1,0,z),.075,.025,'white' if int(z*100)%2 else 'black',24)
    a.rod((.33,0,0),(.33,0,.16),.028,'silver');a.finish()
    a=Asset('flowers_and_vases',['0550','0553','0556'],(1.02,2.64,1.06))
    for vi,(x,y,h,r) in enumerate([(-.22,0,.33,.12),(.1,.10,.30,.06),(.27,-.02,.35,.07)]):
        a.rod((x,y,0),(x,y,h),r*.55,'chrome',r,24)
        for j in range(9):
            t=j*2.399;end=(x+.20*math.cos(t),y+.17*math.sin(t),h+.23+RNG.random()*.15)
            a.rod((x,y,h*.7),end,.003,'olive',n=6)
            for k in range(2):
                cx=x+(end[0]-x)*(.5+k*.2);cy=y+(end[1]-y)*(.5+k*.2);cz=h+.08+k*.08
                a.add([(cx,cy,cz),(cx+.07,cy+.045,cz+.04),(cx+.13,cy+.01,cz+.10),(cx+.035,cy-.02,cz+.045)],[(0,1,2,3)],'leaf')
            if vi==0:
                for k in range(14):
                    t=k*2.399;rr=.07*math.sqrt(k/14)
                    a.cushion((end[0]+rr*math.cos(t),end[1]+rr*math.sin(t),end[2]+.035*math.cos(k)),(.04,.04,.035),'bloom',.95,(8,4))
            else:a.cushion(end,(.045,.045,.085),'yellow' if j%2 else 'rust',.85,(8,6))
    a.finish()
    a=Asset('hose_and_garden_items',['0550','0556'],(.6,5.98,0))
    for j in range(8):
        for i in range(24):
            t=i*math.tau/24;t2=(i+1)*math.tau/24
            a.rod((.17*math.cos(t),j*.012,.45+.25*math.sin(t)),(.17*math.cos(t2),j*.012,.45+.25*math.sin(t2)),.009,'hose',n=6)
    a.box((0,0,.75),(.25,.15,.035),'iron')
    for x in (.50,1.05):
        a.box((x,.06,.18),(.025,.30,.36),'iron')
    a.box((.775,.06,.21),(.58,.30,.025),'iron')
    a.rod((.77,.03,.22),(.77,.03,.37),.08,'white',.12,20);a.finish()


def backyard():
    a=Asset('utility_meter_and_panel',['0555','0556','0557'],(7.12,.03,0))
    a.box((0,0,.97),(.36,.12,.69),'utility')
    a.box((0,0,1.54),(.22,.14,.27),'utility')
    a.rod((0,.08,1.55),(0,.17,1.55),.10,'silver',n=32)
    a.rod((0,.17,1.55),(0,.18,1.55),.085,'glass',n=32)
    a.rod((0,0,1.68),(0,0,2.35),.017,'utility')
    for u in (.12,.21):a.rod((u,0,.64),(u,0,2.35),.01,'utility')
    a.rod((.2,0,2.35),(1.6,0,2.35),.01,'utility')
    a.box((.43,.01,1.88),(.10,.09,.10),'black')
    for u in (.35,.51):a.rod((.43,.05,1.9),(u,.13,1.93),.035,'black',n=12)
    a.finish()
    a=Asset('ac_condenser',['0554','0557'],(11.76,.03,0))
    a.box((0,0,.39),(.76,.72,.78),'utility')
    for i in range(27):
        for y in (-.365,.365):a.box((-.36+i*.027,y,.39),(.009,.012,.65),'iron')
    a.disc((0,0,.787),.28,.01,'iron',48)
    for i in range(11):a.box((0,(i-5)*.045,.799),(.49,.008,.008),'utility')
    a.finish()
    # Tuck against the north wooden side fence, clearing the passage by the deck.
    a=Asset('shed',['0554','0557'],(14.20,1.80,0))
    a.box((0,0,1.02),(2.20,2.52,2.04),'shed')
    # Gable ridge runs outward from the house, front faces toward the patio.
    a.add([(-1.1,-1.26,2.04),(1.1,-1.26,2.04),(0,-1.26,2.40),(-1.1,1.26,2.04),(1.1,1.26,2.04),(0,1.26,2.40)],[(0,1,2),(5,4,3)],'shed')
    a.add([(-1.18,-1.35,2.05),(0,-1.35,2.44),(0,1.35,2.44),(-1.18,1.35,2.05),(1.18,-1.35,2.05),(1.18,1.35,2.05)],[(0,1,2,3),(1,4,5,2)],'shingle')
    # Door faces the house along negative u, as visible from the deck.
    a.box((-1.108,0,1.00),(.025,1.18,1.90),'shed')
    for y in (-.63,.63):a.box((-1.13,y,1.03),(.04,.075,2.04),'cream')
    for z in (.06,1.05,2.02):a.box((-1.13,0,z),(.04,1.32,.075),'cream')
    for z in (.38,1.72):a.box((-1.16,.44,z),(.025,.33,.035),'silver')
    a.rod((-1.16,-.48,.87),(-1.16,-.48,1.02),.012,'silver')
    for u in (-1.12,1.12):
        for v in (-1.28,1.28):a.box((u,v,1.03),(.06,.06,2.06),'cream')
    for i in range(18):a.box((-1.115,-1.21+i*.14,1.03),(.008,.006,1.91),'shed_seam')
    for j in range(8):
        for side in (-1,1):
            x=side*(j+.5)*1.18/8;z=2.44-abs(x)*.39/1.18
            a.rod((x,-1.35,z+.004),(x,1.35,z+.004),.004,'shingle_seam',n=4)
    a.finish()
    a=Asset('chainlink',['0554','0557'],(13.1,4.0,0))
    for u in (-1.1,0,1.1):a.rod((u,0,0),(u,0,1.25),.023,'silver')
    a.rod((-1.1,0,1.2),(1.1,0,1.2),.022,'silver')
    for i in range(-12,35):
        start=i*.075
        for sign in (-1,1):
            z0=max(0,(-1.1-start)/sign) if sign>0 else max(0,(start-1.1))
            z1=min(1.18,(1.1-start)) if sign>0 else min(1.18,(start+1.1))
            if z1>z0:a.rod((start+sign*z0,0,z0),(start+sign*z1,0,z1),.0018,'silver',n=4)
    a.finish()

    # Clear walking strip on the shed's left in the user's yard-facing view.
    a=Asset('shed_walkway',['user_shed_walkway_2026_11_26'],(12.55,2.0,0))
    for i in range(10):a.box((0,-2.25+i*.5,-.028),(.84,.49,.05),'mortar')
    a.finish()


def fingerprint(objects):
    rows=[]
    for o in sorted(objects,key=lambda o:o.name):
        if o.type!='MESH':continue
        # Check stored transforms, not lazily evaluated matrix_world caches:
        # hidden source roofs/posts may have stale evaluated matrices on save.
        rows.append([o.name,[tuple(v) for v in o.matrix_basis],[tuple(v) for v in o.matrix_parent_inverse],o.parent.name if o.parent else None,[tuple(v.co) for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons]])
    return hashlib.sha256(repr(rows).encode()).hexdigest()


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='IMPERIAL';bpy.context.scene.unit_settings.scale_length=1
    bpy.context.scene['backyard_footprint']=json.dumps(YARD)
    bpy.context.scene['soft_daylight']=json.dumps(SOFT_LIGHT)
    collection=bpy.data.collections.new('site.patio.photos');bpy.context.scene.collection.children.link(collection)
    definitions=[('iron',(.035,.040,.041),.48,.65),('silver',(.43,.46,.44),.31,.85),('chrome',(.73,.75,.74),.16,1),('black',(.009,.01,.009),.6,0),('screen',(.018,.026,.024),.12,.35),('white',(.79,.80,.73),.6,0),('cream',(.67,.68,.51),.58,0),('sage',(.36,.39,.25),.7,0),('sling',(.57,.56,.43),.9,0),('woodarm',(.36,.24,.13),.65,0),('rubber',(.018,.02,.018),.92,0),('piping',(.51,.48,.39),.9,0),('pillow',(.77,.76,.65),.95,0),('olive',(.16,.20,.08),.9,0),('leaf',(.045,.13,.025),.7,0),('bloom',(.72,.78,.47),.9,0),('mortar',(.40,.38,.29),.95,0),('block',(.46,.40,.30),.95,0),('utility',(.42,.45,.40),.65,.3),('blue',(.12,.29,.44),.5,0),('gold',(.65,.45,.10),.6,.4),('yellow',(.82,.64,.08),.6,0),('rust',(.30,.12,.075),.9,0),('hose',(.06,.10,.075),.7,0),('shed',(.44,.40,.29),.9,0),('shed_seam',(.32,.30,.22),.95,0),('shingle',(.25,.23,.20),.98,0),('shingle_seam',(.15,.14,.12),1,0)]
    for row in definitions:mat(*row)
    mat('orange',(.63,.105,.025),.42)
    mat('glass',(.67,.78,.76),.12,.05,alpha=.23)
    for name in ('deck','cedar','table_wood','linen','wicker','cover','siding','rug','table_photo'):mat(name,(1,1,1),.8 if name!='table_photo' else .30,texture=name)
    structure();furnishings();accessories();backyard()
    # Scoped user cleanup, applied after construction to preserve seeded details
    # and exact geometry on every retained asset.
    for obj in list(collection.objects):
        if obj.get('patio_id') in REMOVED_ASSETS:bpy.data.objects.remove(obj,do_unlink=True)
    RECORDS[:]=[r for r in RECORDS if r['id'] not in REMOVED_ASSETS]
    # Explicit review cameras are saved but never rendered by this pipeline.
    for name,p,target in [('lounge',(8.0,3.4,1.65),(3.8,1.0,1.0)),('bar',(3.3,3.7,1.65),(1.0,2.0,1.0)),('dining',(7.7,3.1,1.65),(11.0,1.4,1.0))]:
        cam=bpy.data.cameras.new('cam.patio.'+name);o=bpy.data.objects.new(cam.name,cam);bpy.context.scene.collection.objects.link(o)
        o.location=world(p);o.rotation_euler=(Vector(world(target))-o.location).to_track_quat('-Z','Y').to_euler();cam.lens=24
    bpy.context.scene.camera=bpy.data.objects['cam.patio.lounge']
    bpy.context.scene['patio_status']='photo-informed candidate; estimated dimensions; not visually accepted'
    bpy.context.scene['patio_source_photos']='IMG_0550–IMG_0557.HEIC'
    bpy.context.scene['patio_recipe']='scripts/blender/patio_photo.py'
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.shading.type='SOLID';area.spaces.active.region_3d.view_distance=12
                area.spaces.active.region_3d.view_location=world((6,1.8,1))
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND),compress=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in collection.objects:o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(OUT/'patio-photo-assets.glb'),export_format='GLB',use_selection=True,export_extras=True,export_animations=False,export_yup=True)
    report={'schema':1,'status':'candidate','dimensions':'estimated; user accepted best effort','deck_anchor_ft':[39.6,12,27], 'objects':RECORDS,'replaced_in_assembly':REPLACED,'fingerprint':fingerprint(collection.objects),'triangles':sum(r['triangles'] for r in RECORDS),'blend_sha256':digest(BLEND),'glb_sha256':digest(OUT/'patio-photo-assets.glb'),'photos':{p.name:digest(p) for p in sorted((ROOT/'reference/patio-reference-add-on').glob('*.HEIC'))},'visual_acceptance':False,'published':False}
    write(OUT/'report.json',report)
    # Compact geometry-only data for CPU schematic (not a rendered acceptance).
    write(OUT/'schematic-geometry.json', [{'name':o.name,'vertices':[list(v.co) for v in o.data.vertices],'faces':[list(p.vertices) for p in o.data.polygons],'colors':[list(o.data.materials[p.material_index].node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value) for p in o.data.polygons]} for o in collection.objects])


def verify():
    report=json.loads((OUT/'report.json').read_text())
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    objs=list(bpy.data.collections['site.patio.photos'].objects)
    errors=[]
    if fingerprint(objs)!=report['fingerprint']:errors.append('reopened geometry differs')
    if {o.name for o in objs}!={r['id'] for r in report['objects']}:errors.append('inventory differs')
    for o in objs:
        if o.modifiers or o.constraints:errors.append('unbaked dependency '+o.name)
        if not o.data.uv_layers:errors.append('missing UV '+o.name)
        if not o.get('photo_refs'):errors.append('missing provenance '+o.name)
        if any(not math.isfinite(c) for v in o.data.vertices for c in v.co):errors.append('nonfinite vertex '+o.name)
    for im in bpy.data.images:
        if im.type=='IMAGE' and not im.packed_file:errors.append('unpacked image '+im.name)
    write(OUT/'reopened.json',{'passed':not errors,'errors':errors,'objects':len(objs),'blend_sha256':digest(BLEND)})
    if errors:raise RuntimeError(errors)


def assemble():
    house=ROOT/'source/blender/house.blend'
    bpy.ops.wm.open_mainfile(filepath=str(house));bpy.context.scene.frame_set(30)
    protected=fingerprint([o for o in bpy.data.objects if o.get('source_id')])
    with bpy.data.libraries.load(str(BLEND),link=False) as (src,dst):dst.collections=['site.patio.photos']
    for coll in dst.collections:bpy.context.scene.collection.children.link(coll)
    leaf=next(o for o in bpy.data.objects if o.get('source_id')=='source.mesh.000178')
    overlay=bpy.data.objects['site.patio.orange_glazed_door']
    overlay.parent=leaf.parent;overlay.matrix_parent_inverse=leaf.parent.matrix_world.inverted()
    overlay['door_id']='door.dining.1';overlay['reference_pose']='frame_30_source_open'
    replaced=[]
    for o in bpy.data.objects:
        if o.get('source_id') in REPLACED:
            o.hide_render=True;o.hide_viewport=True;o['patio_candidate_replaced']=True;replaced.append(o['source_id'])
    if set(replaced)!=set(REPLACED):raise RuntimeError('Missing replacement binding')
    if fingerprint([o for o in bpy.data.objects if o.get('source_id')])!=protected:raise RuntimeError('Original geometry changed')
    bpy.context.scene['patio_status']='Photo candidate only; see docs/patio-verification.md'
    bpy.context.scene['backyard_footprint']=json.dumps(YARD)
    bpy.context.scene['soft_daylight']=json.dumps(SOFT_LIGHT)
    for obj in bpy.data.objects:
        if obj.type=='LIGHT' and obj.data.type=='SUN':
            obj.data.energy=SOFT_LIGHT['blender_calibration']['sun_energy'];obj.data.angle=math.radians(SOFT_LIGHT['blender_calibration']['sun_angle_degrees'])
        elif obj.type=='LIGHT' and obj.data.type=='POINT':
            obj.data.energy*=78/120;obj.data.shadow_soft_size=.25
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ASSEMBLY),compress=True)
    write(OUT/'assembly.json',{'passed':True,'house_sha256':digest(house),'candidate_sha256':digest(ASSEMBLY),'protected_geometry_fingerprint':protected,'replaced':replaced,'supplement_objects':len(dst.collections[0].objects)})


def verify_assembly():
    report=json.loads((OUT/'assembly.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(ASSEMBLY))
    assert fingerprint([o for o in bpy.data.objects if o.get('source_id')])==report['protected_geometry_fingerprint']
    assert all(o.hide_render and o.hide_viewport for o in bpy.data.objects if o.get('source_id') in REPLACED)
    assert len(bpy.data.collections['site.patio.photos'].objects)==report['supplement_objects']
    assert json.loads(bpy.context.scene['backyard_footprint'])==YARD
    assert json.loads(bpy.context.scene['soft_daylight'])==SOFT_LIGHT
    for obj in bpy.data.objects:
        if obj.type=='LIGHT' and obj.data.type=='SUN':
            assert abs(obj.data.energy-SOFT_LIGHT['blender_calibration']['sun_energy'])<1e-5
            assert abs(obj.data.angle-math.radians(8))<1e-5
    overlay=bpy.data.objects['site.patio.orange_glazed_door']
    assert overlay.parent.name=='door.dining.1.pivot'
    bpy.context.scene.frame_set(30);bpy.context.view_layer.update()
    baseline=overlay.matrix_world.copy();hinge=overlay.parent.matrix_world.copy()
    stationary=bpy.data.objects['site.patio.sofa'].matrix_world.copy()
    checks=[]
    for frame in (0,15,30):
        bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
        expected=overlay.parent.matrix_world @ hinge.inverted() @ baseline
        error=max(abs(a-b) for row_a,row_b in zip(expected,overlay.matrix_world) for a,b in zip(row_a,row_b))
        assert error<.00001
        assert bpy.data.objects['site.patio.sofa'].matrix_world==stationary
        checks.append({'frame':frame,'matrix_error':error,'hinge_angle':overlay.parent.rotation_euler.z})
    assert abs(checks[0]['hinge_angle']-checks[-1]['hinge_angle'])>1
    included={layer.name:sum(o.name in layer.objects for o in bpy.data.collections['site.patio.photos'].objects) for layer in bpy.context.scene.view_layers}
    assert all(n==report['supplement_objects'] for n in included.values())
    write(OUT/'assembly-reopened.json',{'passed':True,'candidate_sha256':digest(ASSEMBLY),'original_geometry_unchanged':True,'supplement_objects':report['supplement_objects'],'hinge_checks':checks,'layer_inclusion':included})


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'build'
    {'build':build,'verify':verify,'assemble':assemble,'verify-assembly':verify_assembly}[mode]()
