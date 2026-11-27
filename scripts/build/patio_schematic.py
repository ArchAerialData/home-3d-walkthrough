"""CPU-only placement diagram from native geometry; not visual acceptance."""
from pathlib import Path
import json
import math
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[2]
rows=json.loads((ROOT/'build/patio/schematic-geometry.json').read_text())
im=Image.new('RGB',(1600,1000),'#eeeae1');d=ImageDraw.Draw(im)
try:font=ImageFont.truetype('arial.ttf',24)
except OSError:font=ImageFont.load_default()
palette={'deck':(110,96,81),'rug':(90,105,83),'cedar':(129,92,61),'linen':(204,199,181),'table_wood':(165,132,88)}
polys=[]
def project(p):
    v=p[0]-9.93648;u=p[1];z=p[2]
    return (170+u*79+v*34,810+v*29-u*16-z*104)
for row in rows:
    name=row['name'].split('.')[-1]
    if name in ('canopy','fence_back','facade_battens'):continue
    verts=row['vertices']
    for face,rgba in zip(row['faces'],row['colors']):
        ps=[verts[j] for j in face]
        rgb=tuple(int(max(0,min(1,c))**(1/2.2)*255) for c in rgba[:3])
        if min(rgb)>245:
            rgb=palette.get(name,(202,192,167))
            if 'fence' in name or name=='gate':rgb=palette['cedar']
            if 'grill' in name:rgb=(42,45,41)
        a,b,c=ps[:3];ab=[b[i]-a[i] for i in range(3)];ac=[c[i]-a[i] for i in range(3)]
        normal=[ab[1]*ac[2]-ab[2]*ac[1],ab[2]*ac[0]-ab[0]*ac[2],ab[0]*ac[1]-ab[1]*ac[0]]
        norm=math.sqrt(sum(x*x for x in normal)) or 1
        shade=.63+.30*abs((normal[2]+normal[0]*.3)/norm)
        color=tuple(min(255,int(ch*shade)) for ch in rgb)
        depth=sum((p[0]-9.93648)*.8-p[1]*.22+p[2]*.18 for p in ps)/len(ps)
        polys.append((depth,[project(p) for p in ps],color))
for _,pts,color in sorted(polys,key=lambda p:p[0]):d.polygon(pts,fill=color)
d.text((45,30),'PATIO PHOTO CANDIDATE — GEOMETRY / PLACEMENT DIAGRAM',fill='#273229',font=font)
d.text((45,67),'Estimated dimensions. Canopy and rear fence omitted for visibility. Not a rendered acceptance image.',fill='#596256',font=font)
for label,p in [('Bar + flowers',(2,3.7,0)),('Lounge',(4.7,3.4,0)),('Dining',(10.1,3.0,0)),('Shed',(13.7,3.2,0))]:
    d.text(project((9.93648+p[1],p[0],p[2])),label,fill='#1d352a',font=font)
im.save(ROOT/'build/patio/placement-diagram.png')
