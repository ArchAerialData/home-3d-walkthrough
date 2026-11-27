/** Extract eight existing Blender-exported color maps without rewriting any GLB. */
import assert from 'node:assert/strict';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {parseGlb} from './optimize_detail_delivery.mjs';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const read=p=>readFile(path.join(root,p));
const json=async p=>JSON.parse(await read(p));
const selected=[
  ['oak','albedo.refined.image.000020'],['marble','albedo.refined.image.000024'],
  ['honey','albedo.refined.image.000025'],['walnut','albedo.refined.image.000032'],
  ['rug','albedo.refined.image.000031'],['boucle','albedo.refined.image.000037'],
  ['weave','albedo.refined.image.000038'],['botanical','botanical.color.master'],
];

export function dimensions(bytes,mime){
  if(mime==='image/png'&&bytes.length>=24&&bytes.readUInt32BE(0)===0x89504e47)return{width:bytes.readUInt32BE(16),height:bytes.readUInt32BE(20)};
  if(mime==='image/jpeg'&&bytes[0]===255&&bytes[1]===216){
    let offset=2;
    while(offset+4<bytes.length){
      if(bytes[offset]!==255){offset++;continue;}while(bytes[offset]===255)offset++;
      const marker=bytes[offset++];if(marker===217||marker===218)break;
      if(marker===1||(marker>=208&&marker<=215))continue;
      const length=bytes.readUInt16BE(offset);
      if([192,193,194,195,197,198,199,201,202,203,205,206,207].includes(marker))return{width:bytes.readUInt16BE(offset+5),height:bytes.readUInt16BE(offset+3)};
      assert.ok(length>=2);offset+=length;
    }
  }
  throw new Error('Unsupported image header in clarity delivery.');
}

function embeddedImages(document){
  return document.json.images.map((image,index)=>{
    assert.ok(!image.uri&&Number.isInteger(image.bufferView));const view=document.json.bufferViews[image.bufferView];
    const bytes=document.bin.subarray(view.byteOffset||0,(view.byteOffset||0)+view.byteLength);
    return{index,name:image.name,mime:image.mimeType,bytes,sha256:sha(bytes),...dimensions(bytes,image.mimeType)};
  });
}
function imageForMaterial(document,images,material){
  const info=material.pbrMetallicRoughness?.baseColorTexture;
  return info?images[document.json.textures[info.index].source]:null;
}
export function compareColorBinding(mobileDoc,desktopDoc,mobileMaterial,desktopMaterial){
  const colorInfo=material=>material.pbrMetallicRoughness?.baseColorTexture;
  const normalized=(document,material)=>{
    const info=colorInfo(material);assert.ok(info,'Color binding missing.');
    const {index,...binding}=info,texture=document.json.textures[index];
    return{binding,sampler:document.json.samplers?.[texture.sampler]??{},
      factor:material.pbrMetallicRoughness.baseColorFactor??[1,1,1,1],
      alphaMode:material.alphaMode??'OPAQUE',alphaCutoff:material.alphaCutoff??.5,doubleSided:material.doubleSided??false};
  };
  const result=normalized(mobileDoc,mobileMaterial);assert.deepEqual(normalized(desktopDoc,desktopMaterial),result,'Color UVs, sampler or material factors changed between native tiers.');
  return result;
}

export async function prepareClarityAssets(){
  const [delivery,saved,metadata,refinement]=await Promise.all([
    json('build/botanical/delivery-report.json'),json('build/verify/botanical-saved-report.json'),
    json('web/public/assets/scene-meta.json'),json('build/refinement/refinement-report.json'),
  ]);
  assert.equal(saved.passed,true);assert.equal(delivery.blend_sha256,saved.blend_sha256);
  assert.equal(sha(await read('source/blender/house.blend')),delivery.blend_sha256);
  const tiers={};
  for(const name of ['mobile','desktop']){
    const tier=delivery.exports.find(t=>t.tier===name);assert.ok(tier);const bytes=await read(tier.path);
    assert.equal(bytes.length,tier.bytes);assert.equal(sha(bytes),tier.sha256);
    const receiptBytes=await read(tier.optimization_report.path);assert.equal(sha(receiptBytes),tier.optimization_report.sha256);
    const proof=JSON.parse(receiptBytes);assert.equal(proof.validation.passed,true);assert.equal(proof.output_sha256,tier.sha256);
    for(const flag of ['index_remapping','quantization','topology_changes','image_reencoding'])assert.equal(proof[flag],false);
    const document=parseGlb(bytes);tiers[name]={tier,document,images:embeddedImages(document)};
  }
  assert.equal(metadata.assets.model.sha256,tiers.mobile.tier.sha256);
  const desktopMaterials=new Map(tiers.desktop.document.json.materials.map(m=>[m.extras?.source_id,m]));
  const materialIds=new Set(),textures=[],out=path.join(root,'web/public/assets/clarity');await mkdir(out,{recursive:true});
  for(const[family,masterImage]of selected){
    const images={};
    for(const name of ['mobile','desktop']){
      const tier=tiers[name],record=tier.tier.textures.find(t=>t.image===masterImage);assert.ok(record,'Native color derivative missing: '+masterImage);
      const image=tier.images.find(i=>i.sha256===record.sha256);assert.ok(image,'Embedded image must be byte-identical to its native delivery record.');
      assert.equal(image.bytes.length,record.encoded_bytes);assert.equal(image.width,record.width);assert.equal(image.height,record.height);
      assert.equal(record.profile,null);assert.equal(record.channel,null);assert.ok(record.source_opacity);
      assert.equal(sha(await read(record.path)),record.sha256);images[name]={...image,record};
    }
    const low=images.mobile,high=images.desktop;assert.ok(high.width>low.width&&high.height>low.height);
    assert.equal(low.width*high.height,low.height*high.width,'Color aspect ratio must remain exact.');
    assert.equal(high.mime,low.mime);assert.deepEqual(high.record.source_opacity,low.record.source_opacity);
    const authoring=refinement.albedo.plan.images.find(p=>p.refined_image_id===masterImage);
    if(authoring){assert.deepEqual([low.width,low.height],authoring.mobile_size);assert.deepEqual([high.width,high.height],authoring.desktop_size);}
    else assert.equal(masterImage,'botanical.color.master');
    const bindings=[];
    for(const material of tiers.mobile.document.json.materials){
      if(imageForMaterial(tiers.mobile.document,tiers.mobile.images,material)?.index!==low.index)continue;
      const id=material.extras?.source_id,other=desktopMaterials.get(id);assert.ok(id&&other&&!materialIds.has(id),'Ambiguous color material identity.');
      assert.equal(imageForMaterial(tiers.desktop.document,tiers.desktop.images,other)?.sha256,high.sha256,'Native color family differs between tiers.');
      const registration=compareColorBinding(tiers.mobile.document,tiers.desktop.document,material,other);
      bindings.push({materialId:id,...registration});materialIds.add(id);
    }
    assert.ok(bindings.length,'Selected native image has no material bindings.');
    const extension=high.mime==='image/png'?'png':'jpg',url=`clarity/${family}-${high.sha256.slice(0,12)}.${extension}`;
    await writeFile(path.join(root,'web/public/assets',url),high.bytes);
    textures.push({url,bytes:high.bytes.length,sha256:high.sha256,mime:high.mime,family,masterImage,
      source_image_name:low.name,source_image_sha256:low.sha256,sourceWidth:low.width,sourceHeight:low.height,
      sourceBytes:low.bytes.length,width:high.width,height:high.height,materialIds:bindings.map(b=>b.materialId).sort(),
      slot:'map',colorSpace:'srgb',bindings,registration:{sameNativeMaster:true,sameAspect:true,uvBindingsExact:true,
        sourceOpacity:low.record.source_opacity,sourceImageId:authoring?.refined_from_image_id??null}});
  }
  const totalBytes=textures.reduce((s,t)=>s+t.bytes,0),replacementExtraBytes=textures.reduce((s,t)=>s+t.bytes-t.sourceBytes,0);
  const additionalRgbaMipBytes=textures.reduce((s,t)=>s+(t.width*t.height-t.sourceWidth*t.sourceHeight)*4*4/3,0);
  assert.equal(textures.length,8);assert.ok(totalBytes<1500000,'Color upgrade download exceeds its budget.');assert.equal(additionalRgbaMipBytes,24*1024*1024);
  metadata.clarity={schema_version:1,sourceBlendSha256:delivery.blend_sha256,sourceMobileSha256:tiers.mobile.tier.sha256,
    sourceDesktopSha256:tiers.desktop.tier.sha256,textures,totalBytes,replacementExtraBytes,additionalRgbaMipBytes,
    estimatedHouseTextureMiBAfterReplacement:114.41666666666667,
    scope:'Eight existing higher-resolution Blender color images; geometry, source GLB, normal/ORM maps, UVs and material factors unchanged. Memory estimate requires disposal of unreferenced low-resolution texture allocations.'};
  await writeFile(path.join(root,'web/public/assets/scene-meta.json'),JSON.stringify(metadata)+'\n');
  await mkdir(path.join(root,'build/clarity'),{recursive:true});
  const report={passed:true,...metadata.clarity,materialCount:materialIds.size,
    proof:{delivery_report_sha256:sha(await read('build/botanical/delivery-report.json')),saved_report_sha256:sha(await read('build/verify/botanical-saved-report.json'))}};
  await writeFile(path.join(root,'build/clarity/texture-staging-report.json'),JSON.stringify(report,null,2)+'\n');
  console.log(JSON.stringify({passed:true,textures:8,materials:materialIds.size,totalBytes,replacementExtraBytes,additionalRgbaMipMiB:additionalRgbaMipBytes/1024/1024}));
  return report;
}

if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url))await prepareClarityAssets();
