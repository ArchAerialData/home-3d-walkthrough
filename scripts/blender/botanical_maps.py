"""Project-authored leaf-vein atlas and CC0 bark derivative for real leaf meshes."""
from __future__ import annotations
import hashlib
import json
import numpy as np
import bpy
from detail_maps import image_pixels
from refined_maps import bilinear


def create_maps(repo,reuse=False):
    size=1024; width=size//4
    y,x=np.mgrid[0:size,0:width].astype(np.float32)
    u=(x+.5)/width; v=(y+.5)/size; distance=np.abs(u-.5)
    rng=np.random.default_rng(20261124)
    noise=rng.normal(0,1,(size,width)).astype(np.float32)
    midrib=np.exp(-((u-.5)/.008)**2)
    vein_coordinate=(v-distance*.54)*13
    veins=np.exp(-(np.sin(np.pi*vein_coordinate)/.13)**2)*(1-distance*1.6)
    fine=np.sin(vein_coordinate*np.pi*4+u*13)*.012
    relief=midrib*.8+veins*.22+noise*.012
    shade=.88+.16*np.cos(distance*np.pi)+.06*np.sin(v*3.7)+noise*.013+fine
    color=np.ones((size,size,4),np.float32)
    normal=np.ones_like(color);normal[:,:,:3]=[.5,.5,1]
    orm=np.ones_like(color);orm[:,:,2]=0
    # Three natural leaf color variations share an identical midrib/vein UV map.
    # Generated sRGB image pixels are encoded channel values. These are healthy
    # reflected leaf colors, not linear-light shader factors.
    for k,base in enumerate(((.24,.43,.085),(.30,.52,.12),(.19,.36,.06))):
        part=color[:,k*width:(k+1)*width,:3]
        part[:]=np.array(base)[None,None,:]*shade[:,:,None]
        part[:]+=midrib[:,:,None]*np.array([.025,.035,.008])+veins[:,:,None]*np.array([.009,.014,.003])
        dy,dx=np.gradient(relief)
        n=np.stack([-dx*2.4,-dy*9,np.ones_like(dx)],axis=-1)
        n/=np.linalg.norm(n,axis=-1,keepdims=True)
        normal[:,k*width:(k+1)*width,:3]=n*.5+.5
        orm[:,k*width:(k+1)*width,1]=np.clip(.52+distance*.12+noise*.012,.42,.72)
    sources=json.loads((repo/'config/natural-detail-sources.json').read_text())
    bark=sources['bark']
    color[:,3*width:,:3]=bilinear(image_pixels(repo/bark['color']),width,size)[:,:,:3]
    normal[:,3*width:,:3]=bilinear(image_pixels(repo/bark['normal'],True),width,size)[:,:,:3]
    orm[:,3*width:,1]=.9
    output=repo/'assets/textures/baked/botanical'; output.mkdir(parents=True,exist_ok=True)
    maps={};files=[]
    for channel,data in (('color',color),('normal',normal),('orm',orm)):
        name='botanical.'+channel+'.master'
        image=bpy.data.images.get(name) if reuse else None
        if image is None:image=bpy.data.images.new(name,width=size,height=size,alpha=True)
        elif image.packed_file:image.unpack(method='REMOVE')
        image.colorspace_settings.name='sRGB' if channel=='color' else 'Non-Color'
        image.pixels.foreach_set(np.clip(data,0,1).ravel())
        path=output/(channel+'.png');image.file_format='PNG';image.filepath_raw=str(path);image.save();image.pack();image.use_fake_user=True
        image['detail_role']='botanical';image['detail_channel']=channel
        image['detail_mobile_size']=256 if channel=='orm' else 512
        image['detail_desktop_size']=1024;image['botanical_version']=1
        maps[channel]=image
        files.append({'image_name':image.name,'channel':channel,'path':path.relative_to(repo).as_posix(),
            'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'size':[size,size]})
    return maps,files


def create_material(maps):
    mat=bpy.data.materials.new('mat.botanical.shared');mat['source_id']='mat.botanical.shared';mat['botanical_version']=1
    mat.use_nodes=True;mat.use_backface_culling=False
    tree=mat.node_tree;shader=tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(1,1,1,1)
    shader.inputs['Roughness'].default_value=1
    shader.inputs['Metallic'].default_value=0
    for channel in ('color','normal','orm'):
        tex=tree.nodes.new('ShaderNodeTexImage');tex.name='botanical.'+channel;tex.image=maps[channel]
        tex.extension='EXTEND'
        if channel=='color':tree.links.new(tex.outputs['Color'],shader.inputs['Base Color'])
        elif channel=='normal':
            node=tree.nodes.new('ShaderNodeNormalMap');node.name='botanical.normal';node.inputs['Strength'].default_value=.45
            tree.links.new(tex.outputs['Color'],node.inputs['Color']);tree.links.new(node.outputs['Normal'],shader.inputs['Normal'])
        else:
            node=tree.nodes.new('ShaderNodeSeparateColor');node.name='botanical.roughness';node.mode='RGB'
            tree.links.new(tex.outputs['Color'],node.inputs['Color']);tree.links.new(node.outputs['Green'],shader.inputs['Roughness'])
    return mat
