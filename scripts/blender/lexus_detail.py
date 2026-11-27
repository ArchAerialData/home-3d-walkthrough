"""Lightweight authored body panels with real arch cutouts and US driver layout."""
import math
import bpy
from mathutils import Vector

def build_geometry(p,finish,panel,ring):
    def asset():return p.Asset('car',[])
    def lower(y):
        z=.43
        for wheel in (-1.3945,1.3945):
            d=abs(y-wheel)
            if d<.415:z=max(z,.36+math.sqrt(.415**2-d*d))
        return z
    def width(y):return .945-.09*(max(0,abs(y)-1.6)/.845)**1.3
    def belt(y):return 1.13-.10*max(0,y-1.1)/1.345+.045*max(0,-y-1.1)/1.345
    def skin(a,side,start,end,inside=False):
        n=max(2,math.ceil((end-start)/.045));ys=[start+(end-start)*i/n for i in range(n+1)]
        verts=[]
        for y in ys:
            lo=lower(y)
            for t in (0,.16,.55,.82,1):
                z=lo+(belt(y)-lo)*t
                x=width(y)-(.038*(1-t))+.009*math.sin(t*math.pi)
                verts.append((side*(x-(.055 if inside else 0)),y,z))
        a.add(verts,[(j*5+i,(j+1)*5+i,(j+1)*5+i+1,j*5+i+1) for j in range(n) for i in range(4)],'leather' if inside else 'white',smooth=True)
    def canopy_x(z):return .89-(z-1.13)*.38
    a=asset()
    a.box((0,-.15,.38),(1.46,4.10,.12),'black');a.box((0,-.28,.49),(1.52,2.48,.10),'leather')
    # Side shells stop at door seams and follow circular wheel cutouts.
    for s in (-1,1):
        for lo,hi in [(-2.42,-1.16),(-.30,-.28),(.93,2.42)]:skin(a,s,lo,hi)
        for y in (-1.3945,1.3945):
            arc=[(s*(width(y+.415*math.cos(t))+.006),y+.415*math.cos(t),.36+.415*math.sin(t)) for t in [i*math.pi/36 for i in range(37)]]
            for aa,bb in zip(arc,arc[1:]):a.rod(aa,bb,.014,'black',n=6)
        a.box((s*.88,-.02,.435),(.07,1.77,.055),'black')
        a.rod((s*.89,.94,1.13),(s*.693,.24,1.65),.022,'white',n=8)
        a.rod((s*.704,-1.35,1.64),(s*.88,-2.22,1.20),.045,'white',n=8)
        # Small black C-pillar/quarter window, bounded by rear-door seam.
        points=[(s*.89,-1.16,1.14),(s*.88,-2.20,1.21),(s*.704,-1.35,1.63),(s*.704,-1.16,1.63)]
        panel(a,points,'glass');ring(a,points,.012,'black')
        a.rod((s*.89,-.29,1.13),(s*.704,-.29,1.65),.014,'black',n=6)
        a.rod((s*.62,.10,1.715),(s*.62,-1.32,1.715),.012,'chrome')
    # Curved hood, with long stamped creases; no solid cuboid through wheels.
    vs=[];ny=18;nx=16
    for j in range(ny+1):
        y=.94+(2.42-.94)*j/ny
        for i in range(nx+1):
            t=-1+2*i/nx;x=t*width(y)
            z=belt(y)+.045*(1-t*t)+.012*math.exp(-((abs(t)-.67)/.08)**2)
            vs.append((x,y,z))
    a.add(vs,[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)],'white',smooth=True)
    # Cabin glazing/roof fits exactly between pillars and door apertures.
    panel(a,[(-.875,.938,1.15),(.875,.938,1.15),(.685,.245,1.642),(-.685,.245,1.642)],'glass')
    for x in (-.36,.31):a.rod((x,.936,1.154),(x-.22,.88,1.19),.008,'black',n=6)
    vs=[]
    for y,z in [(.24,1.65),(.08,1.695),(-.65,1.71),(-1.25,1.68),(-1.40,1.64)]:
        for i in range(17):
            t=-1+i/8;vs.append((t*.704,y,z+.01*(1-t*t)))
    a.add(vs,[(j*17+i,j*17+i+1,(j+1)*17+i+1,(j+1)*17+i) for j in range(4) for i in range(16)],'white',smooth=True)
    panel(a,[(-.697,-1.41,1.635),(.697,-1.41,1.635),(.87,-2.22,1.215),(-.87,-2.22,1.215)],'glass')
    a.cushion((0,-1.43,1.65),(1.44,.20,.075),'white',.28,(20,6))
    # Rear hatch and sculpted bumper.
    for z0,z1,y0,y1,w0,w1 in [(.42,.63,-2.40,-2.43,.84,.87),(.63,1.17,-2.43,-2.33,.87,.89),(1.17,1.215,-2.33,-2.22,.89,.87)]:
        panel(a,[(-w0,y0,z0),(w0,y0,z0),(w1,y1,z1),(-w1,y1,z1)],'white')
    a.box((0,-2.438,.48),(1.45,.025,.12),'black')
    a.box((0,-2.415,.81),(.35,.022,.145),'black')
    for s in (-1,1):
        a.box((s*.58,-2.46,.465),(.24,.035,.075),'chrome')
        a.rod((s*.34,-2.369,1.08),(s*.86,-2.361,1.11),.025,'red')
        a.rod((s*.86,-2.361,1.11),(s*.92,-2.02,1.15),.023,'red')
    # Spindle face is an actual opening between painted bumper cheeks.
    grille=[(-.55,2.437,1.005),(.55,2.437,1.005),(.40,2.447,.78),(.73,2.447,.39),(-.73,2.447,.39),(-.40,2.447,.78)]
    panel(a,grille,'black');ring(a,grille,.011,'chrome')
    for i in range(17):
        z=.41+i*.035;w=.40+(.78-z)*.846 if z<.78 else .40+(z-.78)*.667
        a.rod((-w+.02,2.453,z),(w-.02,2.453,z),.004,'chrome',n=4)
    for i in range(-12,13):
        x=i*.05;a.rod((x,2.455,.41),(x*.55,2.455,.97),.003,'black',n=4)
    for s in (-1,1):
        panel(a,[(s*.56,2.436,1.025),(s*.86,2.40,1.025),(s*.90,2.40,.40),(s*.75,2.447,.39),(s*.42,2.447,.78)],'white')
        lights=[(s*.48,2.463,.985),(s*.85,2.43,1.00),(s*.885,2.41,.905),(s*.59,2.46,.90)]
        panel(a,lights,'black')
        for j in range(3):
            x=s*(.59+j*.09);a.box((x,2.47,.955),(.060,.008,.035),'light')
        a.rod((s*.52,2.477,.976),(s*.61,2.477,.918),.009,'light');a.rod((s*.61,2.477,.918),(s*.85,2.44,.938),.009,'light')
        panel(a,[(s*.76,2.46,.49),(s*.86,2.43,.50),(s*.86,2.43,.69),(s*.70,2.46,.65)],'black')
        a.rod((s*.78,2.466,.535),(s*.84,2.45,.54),.013,'light')
    a.box((0,2.442,.355),(1.47,.04,.055),'black')
    emblem=[(.070*math.cos(i*math.tau/32),2.475,.84+.050*math.sin(i*math.tau/32)) for i in range(32)]
    ring(a,emblem,.005,'chrome');a.rod((.012,2.48,.876),(-.025,2.48,.815),.005,'chrome');a.rod((-.025,2.48,.815),(.038,2.48,.815),.005,'chrome')
    # Separate cabin details; US left is local +X after the ENU axis mapping.
    for y in (.15,-.83):
        for x in (-.43,.43):
            a.cushion((x,y,.64),(.57,.55,.16),'leather',.45,(20,8));a.cushion((x,y-.25,.94),(.55,.16,.56),'leather',.40,(20,8));a.cushion((x,y-.25,1.28),(.25,.14,.20),'leather',.4,(16,8))
            for dx in (-.18,.18):a.rod((x+dx,y-.155,.76),(x+dx,y-.155,1.12),.004,'chrome',n=4)
    a.cushion((0,.73,.98),(1.52,.34,.22),'black',.35,(20,8));a.box((0,.70,1.14),(.33,.025,.14),'glass')
    a.box((0,-.08,.66),(.22,.91,.22),'black');a.box((0,.14,.79),(.15,.22,.015),'chrome');a.rod((0,.13,.80),(0,.13,.87),.018,'black')
    for x in (-.11,.11):a.rod((x,-.18,.79),(x,-.18,.802),.043,'black',n=20)
    finish(a,'caillou.lexus.body')
    # Steering assembly has its own identity, making left-hand-drive verifiable.
    st=asset();cx=.43;cy=.43;cz=1.035
    wheel=[(cx+.165*math.cos(i*math.tau/40),cy,cz+.165*math.sin(i*math.tau/40)) for i in range(40)]
    ring(st,wheel,.018,'black');st.rod((cx,cy,cz),(cx,.70,.99),.035,'black')
    for t in (0,math.pi,math.pi*1.5):st.rod((cx,cy,cz),(cx+.15*math.cos(t),cy,cz+.15*math.sin(t)),.022,'chrome',n=6)
    st.cushion((cx,cy-.01,cz),(.14,.045,.10),'black',.35,(12,6));finish(st,'caillou.lexus.steering')
    # Profiled annular tires and wheels, not filled cylinders with painted rods.
    wheels=asset()
    for s in (-1,1):
        for wy in (-1.3945,1.3945):
            def lathe(profile,material,n=48):
                vs=[(s*x,wy+r*math.cos(i*math.tau/n),.36+r*math.sin(i*math.tau/n)) for x,r in profile for i in range(n)]
                wheels.add(vs,[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(profile)-1) for i in range(n)],material,smooth=True)
            lathe([(.72,.255),(.72,.31),(.745,.35),(.78,.36),(.88,.36),(.92,.345),(.94,.31),(.94,.255)],'tire')
            lathe([(.94,.255),(.944,.245),(.92,.237),(.79,.237),(.79,.248)],'chrome')
            wheels.rod((s*.905,wy,.36),(s*.909,wy,.36),.208,'chrome',n=40)
            wheels.box((s*.919,wy+.16,.36),(.025,.065,.14),'black')
            for i in range(5):
                for delta in (-.045,.045):
                    t=i*math.tau/5+delta
                    pts=[(s*.954,wy+r*math.cos(t+angle),.36+r*math.sin(t+angle)) for r,angle in [(.065,-.13),(.24,-.05),(.24,.05),(.065,.13)]]
                    panel(wheels,pts,'chrome')
                t=i*math.tau/5;wheels.rod((s*.958,wy+.045*math.cos(t),.36+.045*math.sin(t)),(s*.967,wy+.045*math.cos(t),.36+.045*math.sin(t)),.009,'chrome',n=8)
            wheels.rod((s*.95,wy,.36),(s*.965,wy,.36),.061,'black',n=24)
            # Sparse grooves on the tread; no high-resolution texture allocation.
            for x in (.79,.83,.87):lathe([(x-.002,.3605),(x+.002,.3605)],'black')
    finish(wheels,'caillou.lexus.wheels')
    for side,label in [(1,'left'),(-1,'right')]:
        for front,hinge,end in [(True,.89,-.26),(False,-.32,-1.14)]:
            did='door.lexus_'+label+'.'+('1' if front else '2');pivot=bpy.data.objects.new(did+'.pivot',None);bpy.context.scene.collection.objects.link(pivot)
            pivot.location=p.world((side*.95,hinge,1.05));pivot['door_id']=did
            d=asset();skin(d,side,end,hinge);skin(d,side,end,hinge,True)
            upperfront=.218 if front else hinge;upperback=end
            pts=[(side*.887,hinge-.022,1.15),(side*.887,end+.018,1.15),(side*.699,upperback+.018,1.632),(side*.699,upperfront-.015,1.632)]
            panel(d,pts,'glass');ring(d,pts,.012,'black');d.rod(pts[0],pts[1],.007,'chrome')
            # Door panel thickness/jamb edges and deliberate gaps between leaves.
            for y in (end,hinge):
                panel(d,[(side*.89,y,lower(y)),(side*width(y),y,lower(y)),(side*width(y),y,belt(y)),(side*(width(y)-.055),y,belt(y))],'white')
            d.rod((side*.956,end+.16,1.055),(side*.956,end+.32,1.055),.011,'chrome')
            d.box((side*.855,(hinge+end)/2,.91),(.055,.28,.045),'black')
            if front:
                d.rod((side*.90,.76,1.18),(side*1.00,.74,1.20),.023,'black');d.cushion((side*1.035,.72,1.23),(.20,.19,.11),'white',.4,(20,8));d.box((side*1.035,.618,1.23),(.15,.005,.068),'glass')
            finish(d,'caillou.lexus.'+label+('.front' if front else '.rear'),pivot)
            pivot.rotation_euler.z=0;pivot.keyframe_insert('rotation_euler',index=2,frame=0)
            pivot.rotation_euler.z=-side*math.radians(62);pivot.keyframe_insert('rotation_euler',index=2,frame=30)
            pivot.animation_data.action.name=did+'.open'
            for layer in pivot.animation_data.action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        for curve in bag.fcurves:
                            for key in curve.keyframe_points:key.interpolation='LINEAR'
    return {'driver_side':'left','steering_local':[cx,cy,cz],'wheel_arch_radius_m':.415,'tire_radius_m':.36,'door_panel_gap_m':.06,'revision':2}
