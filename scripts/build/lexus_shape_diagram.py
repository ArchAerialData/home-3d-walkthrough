"""Small CPU polygon diagram for silhouette inspection; not a rendered acceptance."""
import json,math
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
rows=json.loads((ROOT/'build/lexus/shape-geometry.json').read_text())
im=Image.new('RGB',(1400,650),(226,231,234));draw=ImageDraw.Draw(im)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return [x-y for x,y in zip(a,b)]
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def unit(v):
 n=math.sqrt(dot(v,v));return [x/n for x in v] if n else [0,0,0]
for index,eye in enumerate([(-1,-1,.65),(1,1,.45)]):
 forward=unit(eye);right=unit(cross([0,0,1],forward));up=cross(forward,right);faces=[]
 for row in rows:
  vs=[sub(v,[-12.89304,.3048,.8]) for v in row['vertices']]
  for face in row['faces']:
   pts=[vs[i] for i in face];normal=unit(cross(sub(pts[1],pts[0]),sub(pts[2],pts[0])))
   lighting=.62+.38*abs(dot(normal,unit([-.4,-.5,1])))
   rgb=tuple(round(255*(min(1,c)**(1/2.2))*lighting) for c in row['color'][:3])
   screen=[(350+700*index+dot(v,right)*115,330-dot(v,up)*115) for v in pts]
   faces.append((sum(dot(v,forward) for v in pts)/len(pts),screen,rgb))
 # Depth-buffer triangles avoid painter-order artifacts through open wheel arches.
 pixels=np.array(im);depth=np.full((650,1400),-np.inf)
 for row in rows:
  vs=[sub(v,[-12.89304,.3048,.8]) for v in row['vertices']]
  for face in row['faces']:
   for j in range(1,len(face)-1):
    pts=[vs[i] for i in (face[0],face[j],face[j+1])]
    normal=unit(cross(sub(pts[1],pts[0]),sub(pts[2],pts[0])))
    lighting=.62+.38*abs(dot(normal,unit([-.4,-.5,1])))
    color=[round(255*min(1,c)**(1/2.2)*lighting) for c in row['color'][:3]]
    q=np.array([(350+700*index+dot(v,right)*115,330-dot(v,up)*115,dot(v,forward)) for v in pts])
    x0=max(0,int(q[:,0].min()));x1=min(1399,math.ceil(q[:,0].max()));y0=max(0,int(q[:,1].min()));y1=min(649,math.ceil(q[:,1].max()))
    if x1<x0 or y1<y0:continue
    x,y=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
    den=(q[1,1]-q[2,1])*(q[0,0]-q[2,0])+(q[2,0]-q[1,0])*(q[0,1]-q[2,1])
    if abs(den)<1e-8:continue
    aa=((q[1,1]-q[2,1])*(x-q[2,0])+(q[2,0]-q[1,0])*(y-q[2,1]))/den
    bb=((q[2,1]-q[0,1])*(x-q[2,0])+(q[0,0]-q[2,0])*(y-q[2,1]))/den;cc=1-aa-bb
    zz=aa*q[0,2]+bb*q[1,2]+cc*q[2,2];region=depth[y0:y1+1,x0:x1+1];mask=(aa>=0)&(bb>=0)&(cc>=0)&(zz>region)
    region[mask]=zz[mask];pixels[y0:y1+1,x0:x1+1][mask]=color
 im=Image.fromarray(pixels);draw=ImageDraw.Draw(im)
draw.text((25,20),'CPU shape diagram - front and rear; no lighting/render qualification',fill=(30,40,50))
im.save(ROOT/'build/lexus/shape-diagram.png')
