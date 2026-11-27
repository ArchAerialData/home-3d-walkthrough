"""Small reproducible patio maps; run in the HEIC review environment."""
from pathlib import Path
import math
import random
from io import BytesIO
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets/textures/baked/patio'
OUT.mkdir(parents=True, exist_ok=True)
def save_png(image, path):
    encoded = BytesIO()
    image.save(encoded, format='PNG')
    data = encoded.getvalue()
    if not path.exists() or path.read_bytes() != data:
        path.write_bytes(data)

rng = random.Random(1550)
for name, color, kind in [
    ('deck', (103,91,81), 'wood'), ('cedar', (126,86,52), 'wood'),
    ('table_wood', (157,126,86), 'wood'), ('linen', (202,194,176), 'weave'),
    ('wicker', (63,62,52), 'wicker'), ('cover', (37,39,36), 'cloth'),
    ('siding', (118,120,87), 'wood'), ('rug', (74,82,70), 'rug')]:
    im = Image.new('RGB', (512,512)); pix = im.load()
    for y in range(512):
        for x in range(512):
            grain = 4*math.sin(x*.8+math.sin(y*.04)*1.7) if kind=='wood' else 0
            if kind in ('weave','cloth','rug'): grain = (x%4<2)*4-(y%4<2)*4
            if kind=='wicker': grain = (9 if (x//5+y//12)%2 else -9) - (12 if x%5==0 or y%12==0 else 0)
            n = rng.uniform(-5,5)+grain
            pix[x,y] = tuple(max(0,min(255,int(c+n))) for c in color)
    if kind=='rug':
        d=ImageDraw.Draw(im)
        for edge in (20,30,48,464,482,492):
            d.line((edge,0,edge,512),fill=(177,178,159),width=4)
            d.line((0,edge,512,edge),fill=(177,178,159),width=4)
    save_png(im, OUT/(name+'.png'))
    # An explicit subtle normal texture, not an unexported procedural shader.
    normal=Image.new('RGB',(512,512)); normal_pixels=normal.load()
    for y in range(512):
        for x in range(512):
            a=im.getpixel(((x+1)%512,y))[0]-im.getpixel(((x-1)%512,y))[0]
            b=im.getpixel((x,(y+1)%512))[0]-im.getpixel((x,(y-1)%512))[0]
            normal_pixels[x,y]=(max(0,min(255,128-a)),max(0,min(255,128-b)),254)
    save_png(normal, OUT/(name+'_normal.png'))

# Retain the actual photographed blue/yellow floral pattern, rather than invent
# a replacement. Approximate ellipse rectification; perspective/light remains.
photo=Image.open(ROOT/'build/patio/review/IMG_0554.jpg')
# Circle -> observed tilted ellipse, fitted to its four visible extrema. The
# disk mesh discards square corners; shrink slightly to exclude its metal rim.
edge=np.array([(174,665),(300,589),(510,559),(729,585),(882,657),
               (910,715),(805,769),(566,797),(348,768),(200,711)],dtype=float)/1000
x,y=edge.T
aa,bb,cc,dd,ee=np.linalg.lstsq(np.column_stack((x*x,x*y,y*y,x,y)),np.ones(len(x)),rcond=None)[0]
q=np.array([[aa,bb/2],[bb/2,cc]])
center=-np.linalg.solve(q,np.array([dd,ee]))/2
radius=1+center@q@center
vals,vecs=np.linalg.eigh(q/radius)
transform=vecs@np.diag(1/np.sqrt(vals))@vecs.T*1000*.96
offset=center*1000-transform@np.ones(2)
rectified = photo.transform((1024,1024),Image.Transform.AFFINE,
                (transform[0,0]/512,transform[0,1]/512,offset[0],
                 transform[1,0]/512,transform[1,1]/512,offset[1]),
                resample=Image.Resampling.BICUBIC)
save_png(rectified, OUT/'table_photo.png')
