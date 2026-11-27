/** Validate native production-loader materials against the actual delivery GLB. */
import { createHash } from 'node:crypto';
import { inflateSync } from 'node:zlib';
import { inspectGlb } from './extract_original.mjs';

const sha = bytes => createHash('sha256').update(bytes).digest('hex');
function decodePng(bytes) {
  const width=bytes.readUInt32BE(16),height=bytes.readUInt32BE(20),color=bytes[25];
  if(bytes[24]!==8||![2,6].includes(color)||bytes[28]!==0)throw new Error('Unsupported PNG in viewer material audit');
  const channels=color===6?4:3,stride=width*channels,parts=[];
  for(let offset=8;offset+12<=bytes.length;){const length=bytes.readUInt32BE(offset),type=bytes.toString('ascii',offset+4,offset+8);
    if(type==='IDAT')parts.push(bytes.subarray(offset+8,offset+8+length));offset+=length+12;}
  const packed=inflateSync(Buffer.concat(parts)),raw=Buffer.alloc(height*stride),rgba=Buffer.alloc(width*height*4,255);
  if(packed.length!==height*(stride+1))throw new Error('Unexpected PNG scanline length');
  const paeth=(a,b,c)=>{const p=a+b-c,A=Math.abs(p-a),B=Math.abs(p-b),C=Math.abs(p-c);return A<=B&&A<=C?a:B<=C?b:c;};
  for(let y=0;y<height;y++){const filter=packed[y*(stride+1)];if(filter>4)throw new Error('Unknown PNG filter');
    for(let x=0;x<stride;x++){const a=x>=channels?raw[y*stride+x-channels]:0,b=y?raw[(y-1)*stride+x]:0,c=y&&x>=channels?raw[(y-1)*stride+x-channels]:0;
      const predictor=[0,a,b,Math.floor((a+b)/2),paeth(a,b,c)][filter];raw[y*stride+x]=(packed[y*(stride+1)+x+1]+predictor)&255;}}
  for(let i=0;i<width*height;i++){rgba[i*4]=raw[i*channels];rgba[i*4+1]=raw[i*channels+1];rgba[i*4+2]=raw[i*channels+2];if(channels===4)rgba[i*4+3]=raw[i*channels+3];}
  return{width,height,rgba};
}
function imageRecord(bytes,mime){
  let width,height,rgba;
  if(mime==='image/png')({width,height,rgba}=decodePng(bytes));
  else if(mime==='image/jpeg'){
    for(let offset=2;offset+9<bytes.length;){if(bytes[offset++]!==255)continue;while(bytes[offset]===255)offset++;const marker=bytes[offset++];
      if(marker===0xd8||marker===0xd9)continue;const length=bytes.readUInt16BE(offset);
      if([0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf].includes(marker)){height=bytes.readUInt16BE(offset+3);width=bytes.readUInt16BE(offset+5);break;}offset+=length;}
    if(!width||!height)throw new Error('JPEG dimensions missing');
  }else throw new Error(`Unsupported viewer image ${mime}`);
  const alpha=Buffer.alloc(width*height,255);let min=255,max=0,nonopaque=0;
  if(rgba)for(let i=0;i<alpha.length;i++)alpha[i]=rgba[i*4+3];
  for(const value of alpha){min=Math.min(min,value);max=Math.max(max,value);if(value<255)nonopaque++;}
  return{width,height,mime,alpha_min:min,alpha_max:max,nonopaque_pixels:nonopaque,alpha_sha256:sha(alpha),decoded_rgba_sha256:rgba?sha(rgba):null};
}
export function expectedRuntimeMaterials(buffer){
  const gltf=inspectGlb(buffer);let bin;
  for(let offset=12;offset+8<buffer.length;){const size=buffer.readUInt32LE(offset);if(buffer.readUInt32LE(offset+4)===0x004e4942)bin=buffer.subarray(offset+8,offset+8+size);offset+=8+size;}
  if(!bin)throw new Error('Embedded GLB binary missing');
  const images=gltf.images.map(image=>{const view=gltf.bufferViews[image.bufferView];return imageRecord(bin.subarray(view.byteOffset||0,(view.byteOffset||0)+view.byteLength),image.mimeType);});
  const texture=info=>info?{info,image:images[gltf.textures[info.index].source]}:null;
  const tangentSigns=new Map();
  for(const mesh of gltf.meshes)for(const primitive of mesh.primitives){
    const signs=tangentSigns.get(primitive.material)||new Set();signs.add(primitive.attributes.TANGENT===undefined?-1:1);tangentSigns.set(primitive.material,signs);
  }
  return{sha256:sha(buffer),materials:gltf.materials.flatMap((material,index)=>{
    if(!material.extras?.source_id)return[];
    const signs=tangentSigns.get(index)||new Set([1]);if(signs.size!==1)throw new Error('Mixed tangent variants need separate runtime material identities');
    // GLTFLoader r187 assignFinalMaterial flips Y for its derivative-tangent
    // convention when geometry has no TANGENT attribute. This is intentional.
    const normalY=[...signs][0];
    const pbr=material.pbrMetallicRoughness||{};
    return[{id:material.extras.source_id,baseColor:pbr.baseColorFactor||[1,1,1,1],emissive:material.emissiveFactor||[0,0,0],
      roughness:pbr.roughnessFactor??1,metalness:pbr.metallicFactor??1,normalScale:[material.normalTexture?.scale??1,normalY*(material.normalTexture?.scale??1)],
      transparent:material.alphaMode==='BLEND',alphaTest:material.alphaMode==='MASK'?(material.alphaCutoff??.5):0,side:material.doubleSided?2:0,
      slots:{map:texture(pbr.baseColorTexture),normalMap:texture(material.normalTexture),roughnessMap:texture(pbr.metallicRoughnessTexture),
        metalnessMap:texture(pbr.metallicRoughnessTexture),emissiveMap:texture(material.emissiveTexture)}}];
  }),images};
}
export function validateRuntimeMaterials(expected,audit,materialFlags={}){
  const failures=[],actualById=new Map(audit.materials.map(material=>[material.id,material]));let textures=0,alphaChecks=0,pngChecks=0,maxUvError=0;
  const near=(a,b,tolerance=1e-6)=>a.length===b.length&&a.every((n,i)=>Math.abs(n-b[i])<=tolerance);
  if(actualById.size!==audit.materials.length||actualById.size!==expected.materials.length)failures.push({id:null,error:'Material identity/count differs'});
  for(const reference of expected.materials){const actual=actualById.get(reference.id),problems=[];if(!actual){failures.push({id:reference.id,error:'Missing runtime material'});continue;}
    for(const key of['baseColor','emissive','normalScale'])if(!near(actual[key],reference[key]))problems.push(`${key} differs`);
    for(const key of['roughness','metalness'])if(Math.abs(actual[key]-reference[key])>1e-6)problems.push(`${key} differs`);
    for(const key of['transparent','alphaTest','side'])if(actual[key]!== (materialFlags[reference.id]?.[key]??reference[key]))problems.push(`${key} differs`);
    for(const[slot,ref]of Object.entries(reference.slots)){const texture=actual.slots[slot];if(!ref){if(texture)problems.push(`Unexpected ${slot}`);continue;}
      textures++;if(!texture){problems.push(`Missing ${slot}`);continue;}
      const tr=ref.info.extensions?.KHR_texture_transform||{},channel=tr.texCoord??ref.info.texCoord??0;
      if(texture.channel!==channel||texture.flipY!==false)problems.push(`${slot} UV channel/flip differs`);
      if(texture.colorSpace!==(['map','emissiveMap'].includes(slot)?'srgb':''))problems.push(`${slot} color space differs`);
      for(const[u,v]of[[0,0],[1,0],[0,1],[.23,.71]]){
        const[sx,sy]=tr.scale||[1,1],[tx,ty]=tr.offset||[0,0],a=tr.rotation||0;
        const wanted=[tx+Math.cos(a)*sx*u-Math.sin(a)*sy*v,ty+Math.sin(a)*sx*u+Math.cos(a)*sy*v];
        const m=texture.matrix,observed=[m[0]*u+m[3]*v+m[6],m[1]*u+m[4]*v+m[7]];
        const error=Math.max(...wanted.map((x,i)=>Math.abs(x-observed[i])));maxUvError=Math.max(maxUvError,error);
        if(error>1e-5)problems.push(`${slot} UV transform differs`);
      }
      const image=texture.image;
      for(const key of['width','height','alpha_min','alpha_max','nonopaque_pixels','alpha_sha256'])if(image[key]!==ref.image[key])problems.push(`${slot} ${key} differs`);
      alphaChecks++;
      if(ref.image.mime==='image/png'&&ref.image.nonopaque_pixels===0){pngChecks++;if(image.decoded_rgba_sha256!==ref.image.decoded_rgba_sha256)problems.push(`${slot} decoded opaque PNG differs`);}
    }
    if(problems.length)failures.push({id:reference.id,errors:[...new Set(problems)]});
  }
  return{pass:failures.length===0,failures,materials:expected.materials.length,texture_bindings:textures,exact_alpha_checks:alphaChecks,
    exact_opaque_png_checks:pngChecks,max_uv_probe_error:maxUvError,glb_sha256:expected.sha256,
    scope:'Native production material factors, per-map UV/channel/orientation/color space, exact alpha, and opaque PNG pixels; JPEG RGB decoder variation excluded.'};
}
