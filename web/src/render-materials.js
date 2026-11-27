/** Explicit inspection hook; never runs in the interactive render loop. */
export function createMaterialAudit(materials){
  let pending;
  const hash=async bytes=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('');
  return()=>pending??=(async()=>{
    const imageCache=new Map(),records=[],allocations=new Map();
    const cacheFields=['wrapS','wrapT','wrapR','magFilter','minFilter','anisotropy','internalFormat','format','type',
      'generateMipmaps','mipmapsAutoUpdate','premultiplyAlpha','flipY','unpackAlignment','colorSpace'];
    function recordAllocation(texture){
      // Same Source + WebGLTextures r187 sampler/upload cache key shares one
      // allocation even when material UV transforms use different Texture clones.
      const key=[texture.source.uuid,...cacheFields.map(field=>field==='wrapR'?(texture[field]||0):texture[field])].join('|');
      if(allocations.has(key))return;
      let width=texture.image.width,height=texture.image.height,bytes=width*height*4;
      if(texture.generateMipmaps)while(width>1||height>1){width=Math.max(1,Math.floor(width/2));height=Math.max(1,Math.floor(height/2));bytes+=width*height*4;}
      allocations.set(key,{width:texture.image.width,height:texture.image.height,rgba8_mip_bytes:bytes});
    }
    async function imageRecord(image){
      if(imageCache.has(image))return imageCache.get(image);
      const canvas=document.createElement('canvas');canvas.width=image.width;canvas.height=image.height;
      const context=canvas.getContext('2d',{willReadFrequently:true});context.drawImage(image,0,0);
      const rgba=context.getImageData(0,0,canvas.width,canvas.height).data,alpha=new Uint8Array(canvas.width*canvas.height);
      let min=255,max=0,nonopaque=0;for(let i=0;i<alpha.length;i++){const a=rgba[i*4+3];alpha[i]=a;min=Math.min(min,a);max=Math.max(max,a);if(a<255)nonopaque++;}
      const record={width:canvas.width,height:canvas.height,alpha_min:min,alpha_max:max,nonopaque_pixels:nonopaque,
        alpha_sha256:await hash(alpha),decoded_rgba_sha256:await hash(rgba)};
      imageCache.set(image,record);canvas.width=canvas.height=1;return record;
    }
    for(const material of materials){const slots={};
      for(const slot of['map','normalMap','roughnessMap','metalnessMap','emissiveMap','alphaMap']){
        const texture=material[slot];if(!texture)continue;if(texture.matrixAutoUpdate)texture.updateMatrix();
        recordAllocation(texture);
        slots[slot]={channel:texture.channel,flipY:texture.flipY,colorSpace:texture.colorSpace,matrix:texture.matrix.toArray(),image:await imageRecord(texture.image)};
      }
      records.push({id:material.userData.source_id,name:material.name,baseColor:[...material.color.toArray(),material.opacity],
        emissive:material.emissive?.toArray()||null,roughness:material.roughness,metalness:material.metalness,normalScale:material.normalScale?.toArray(),
        transparent:material.transparent,alphaTest:material.alphaTest,side:material.side,slots});
    }
    return{materials:records,decoded_images:imageCache.size,texture_memory:{allocation_count:allocations.size,
      rgba8_mip_bytes:[...allocations.values()].reduce((total,item)=>total+item.rgba8_mip_bytes,0),
      basis:'All imported material Texture Sources with Three r187 upload/sampler cache keys; RGBA8 with requested mips. Estimate, excludes environment, geometry, render targets and driver overhead.'},
      scope:'Native Three r187 loaded material factors, UV matrices, color spaces and decoded image alpha/pixels. No compatibility shader adapter.'};
  })();
}
