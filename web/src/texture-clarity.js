import {TextureSource,SRGBColorSpace} from 'three';

/** Replace only the image source of verified color maps. UV/channel, sampler,
 * transforms, color space and every material factor remain those of the base. */
export function applyClarityTextures(materials,records,images,maxAnisotropy){
  const byId=new Map();for(const material of materials){const id=material.userData.source_id;if(!byId.has(id))byId.set(id,[]);byId.get(id).push(material);}
  const replaced=new Map(),usedIds=new Set(),report=[];
  for(const record of records){
    const image=images.get(record.url);
    if(record.slot!=='map'||record.colorSpace!=='srgb'||!image||image.width!==record.width||image.height!==record.height
      ||record.width<record.sourceWidth||record.height<record.sourceHeight)throw new Error('Invalid clarity image contract.');
    const source=new TextureSource(image);let assignments=0;
    for(const id of record.materialIds){
      if(usedIds.has(id)||!byId.has(id))throw new Error('Duplicate or unknown clarity material.');usedIds.add(id);
      for(const material of byId.get(id)){
        const original=material.map;
        if(!original||original.colorSpace!==SRGBColorSpace||original.image.width!==record.sourceWidth||original.image.height!==record.sourceHeight)
          throw new Error(`Original color map differs: ${id}`);
        let replacement=replaced.get(original);
        if(replacement&&replacement.userData.clarity_sha256!==record.sha256)throw new Error('Shared map has conflicting clarity sources.');
        if(!replacement){
          replacement=original.clone();replacement.source=source;replacement.anisotropy=Math.min(8,maxAnisotropy);
          replacement.userData={...original.userData,clarity_sha256:record.sha256,clarity_source_image_sha256:record.source_image_sha256};
          replacement.needsUpdate=true;replaced.set(original,replacement);
        }
        material.map=replacement;material.needsUpdate=true;assignments++;
      }
    }
    report.push({family:record.family,url:record.url,sha256:record.sha256,sourceSize:[record.sourceWidth,record.sourceHeight],
      size:[record.width,record.height],materialIds:[...record.materialIds],assignments});
  }
  const slots=['map','normalMap','roughnessMap','metalnessMap','aoMap','emissiveMap','alphaMap'];
  const referenced=new Set([...materials].flatMap(material=>slots.map(slot=>material[slot]).filter(Boolean)));
  for(const original of replaced.keys())if(!referenced.has(original))original.dispose();
  return{images:report.length,materials:usedIds.size,records:report,scope:'Color image sources only; original texture coordinates, transforms and material factors retained.'};
}
