"""Bake licensed natural surfaces and source-registered relief into image maps."""
from __future__ import annotations
import hashlib
import bpy
import numpy as np
from refined_maps import pixels, bilinear

def image_pixels(path, data=False):
    image=bpy.data.images.load(str(path),check_existing=False)
    image.colorspace_settings.name='Non-Color' if data else 'sRGB'
    try: return pixels(image).copy()
    finally: bpy.data.images.remove(image)

def normal_from_height(height, amplitude, tile=1.0):
    size=height.shape[0]
    dx=(np.roll(height,-1,1)-np.roll(height,1,1))*size*.5*amplitude/tile
    dy=(np.roll(height,-1,0)-np.roll(height,1,0))*size*.5*amplitude/tile
    inv=1/np.sqrt(dx*dx+dy*dy+1)
    out=np.ones((*height.shape,4),dtype=np.float32)
    out[:,:,:3]=np.stack([-.5*dx*inv+.5,-.5*dy*inv+.5,.5*inv+.5],axis=2)
    return out

def write_map(repo,role,channel,rgba,mobile,desktop=1024):
    target=repo/'assets/textures/baked/natural_detail'/role/(channel+'.png')
    target.parent.mkdir(parents=True,exist_ok=True)
    image=bpy.data.images.new(f'detail.{role}.{channel}.master',width=rgba.shape[1],height=rgba.shape[0],alpha=True)
    image.colorspace_settings.name='sRGB' if channel=='color' else 'Non-Color'
    image.pixels.foreach_set(np.asarray(rgba,dtype=np.float32).ravel())
    image.file_format='PNG'; image.filepath_raw=str(target); image.save();image.pack();image.use_fake_user=True
    image['detail_role']=role;image['detail_channel']=channel
    image['detail_mobile_size']=mobile;image['detail_desktop_size']=desktop
    return image,{'image_name':image.name,'role':role,'channel':channel,
        'path':target.relative_to(repo).as_posix(),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
        'size':list(image.size),'mobile_size':mobile,'desktop_size':desktop}

def natural_maps(repo,role,source,base_color=None,reference=None):
    for channel in ('color','normal','roughness'):
        actual=hashlib.sha256((repo/source[channel]).read_bytes()).hexdigest()
        if actual!=source['sha256'][channel]:raise ValueError(f'Licensed source hash differs: {role}/{channel}')
    color=image_pixels(repo/source['color']); size=min(2048,color.shape[0])
    color=bilinear(color,size,size)
    # Preserve the source green/brown palette. Photograph contributes luminance
    # structure only, not foreign grass litter, decoration, species or hues.
    luma=color[:,:,:3]@np.array([.2126,.7152,.0722])
    relative=np.clip(luma/max(float(luma.mean()),1e-6),.25,1.8)
    relative/=relative.mean()
    def linearize(codes):
        return np.where(codes<=.04045,codes/12.92,((codes+.055)/1.055)**2.4)
    if reference is not None:
        output=bilinear(reference,size,size)
        baseline=linearize(output[:,:,:3])
        rgb=baseline*relative[:,:,None]
        # Preserve the source palette's mean reflected linear energy.
        rgb*=baseline.mean((0,1))/np.maximum(rgb.mean((0,1)),1e-6)
    else:
        linear=np.asarray(base_color[:3],dtype=np.float32)
        rgb=np.broadcast_to(linear,(size,size,3))*relative[:,:,None]
        output=np.ones((size,size,4),dtype=np.float32)
    output[:,:,:3]=np.clip(np.where(rgb<=.0031308,rgb*12.92,1.055*rgb**(1/2.4)-.055),0,1)
    normal=bilinear(image_pixels(repo/source['normal'],True),size,size)
    if source.get('normal_convention','OpenGL')!='OpenGL': raise ValueError('OpenGL normals required')
    rough=bilinear(image_pixels(repo/source['roughness'],True),size,size)[:,:,0]
    orm=np.ones((size,size,4),dtype=np.float32);orm[:,:,2]=0
    lo,hi={'grass':(.78,.99),'foliage':(.48,.88),'bark':(.78,.98)}[role]
    orm[:,:,1]=lo+(hi-lo)*rough
    result={};files=[]
    for channel,rgba in [('color',output),('normal',normal),('orm',orm)]:
        result[channel],record=write_map(repo,role,channel,rgba,256 if channel=='orm' else 512)
        files.append(record)
    return result,files

def registered_maps(repo,role,original):
    """Relief comes from the EXISTING joints/grain, at the same coordinates.

    No new board edges, grout, knots, veins, wear or color replacements.
    """
    rgba=bilinear(pixels(original),2048,2048);luma=rgba[:,:,:3]@np.array([.2126,.7152,.0722])
    q05,q95=np.quantile(luma,[.05,.95]); value=np.clip((luma-q05)/max(q95-q05,.02),0,1)
    if role=='block':
        # Original mortar is the only strong dark feature. Keep mineral speckle
        # low-relief instead of turning every painted fleck into a deep hole.
        height=np.clip((luma-(q95-.20))/.15,0,1)
        rough=.80+.16*(1-value); amplitude=.003;tile=1.2192
    else:
        height=value;rough=.38+.22*(1-value);amplitude=.00030;tile=.9144 if role=='oak' else 1.2192
        if role=='deck': rough=.72+.22*(1-value);amplitude=.0012
    normal=normal_from_height(height,amplitude,tile)
    orm=np.ones_like(normal);orm[:,:,1]=rough;orm[:,:,2]=0
    result={};files=[]
    for channel,values in [('normal',normal),('orm',orm)]:
        result[channel],record=write_map(repo,role,channel,values,512 if channel=='normal' else 256)
        files.append(record)
    return result,files
