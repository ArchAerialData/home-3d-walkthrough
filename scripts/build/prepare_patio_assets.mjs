/** Validate the Blender-derived patio and stage a Caillou-only supplement. */
import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {parseGlb,accessorComponentBytes,optimizeGlb} from './optimize_detail_delivery.mjs';
const read=async p=>JSON.parse(await readFile(p));
const sha=b=>createHash('sha256').update(b).digest('hex');
const proof=await read('build/patio/delivery.json'),native=await read('build/patio/report.json');
assert.equal(proof.passed,true);assert.equal(sha(await readFile('source/blender/patio-photo-assets.blend')),proof.source_sha256);
assert.equal(proof.source_sha256,native.blend_sha256);
const input=await readFile('build/patio/patio-delivery.glb');assert.equal(sha(input),proof.asset_sha256);
const {buffer,report:optimization}=optimizeGlb(input),doc=parseGlb(buffer),g=doc.json;
const seen=new Set();let triangles=0;
for(const node of g.nodes){
  assert.ok(!node.extras?.source_id&&!node.matrix&&!node.rotation&&!node.translation&&!node.scale);
  if(node.mesh===undefined)continue;
  const id=node.extras.overlay_id,row=proof.objects.find(r=>r.id===id);assert.ok(row&&!seen.has(id));seen.add(id);
  const prims=g.meshes[node.mesh].primitives;assert.equal(prims.length,1);
  const p=prims[0],a=g.accessors[p.attributes.POSITION],data=accessorComponentBytes(doc,p.attributes.POSITION);
  const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
  for(let i=0;i<a.count;i++)for(let j=0;j<3;j++){const v=data.readFloatLE(i*12+j*4);assert.ok(Number.isFinite(v));lo[j]=Math.min(lo[j],v);hi[j]=Math.max(hi[j],v);}
  const [mn,mx]=row.bounds_blender,expected=[[mn[0],mn[2],-mx[1]],[mx[0],mx[2],-mn[1]]];
  assert.ok([...lo,...hi].every((v,i)=>Math.abs(v-expected.flat()[i])<1e-5));
  const count=g.accessors[p.indices].count/3;assert.equal(count,row.triangles);triangles+=count;
  const mat=g.materials[p.material];assert.equal(mat.extras.source_id,mat.extras.overlay_material_id);assert.ok(mat.extras.source_id.startsWith('mat.caillou.patio.'));
}
assert.equal(seen.size,proof.objects.length);assert.equal(triangles,native.triangles);assert.ok(buffer.length<6000000);
const meta=await read('web/public/assets/scene-meta.json'),variant=meta.presentations.variants.find(v=>v.id==='caillou');
const soft=await read('config/soft-daylight.json');
const authored=await read('build/patio/environment-authoring.json');
assert.equal(authored.source_sha256,proof.source_sha256);assert.deepEqual(authored.lighting,soft);
assert.deepEqual(authored.backyard,await read('config/backyard-footprint.json'));
meta.lighting.previousRecipeId=meta.lighting.recipe.id;
for(const [key,value]of Object.entries(soft)){
  if(value&&typeof value==='object')Object.assign(meta.lighting.recipe[key],value);
  else meta.lighting.recipe[key]=value;
}
meta.backyardFootprint=await read('config/backyard-footprint.json');
assert.ok(variant);assert.ok(proof.replaced.every(id=>meta.meshStates.some(m=>m.id===id)));
variant.hideSourceIds=[...new Set([...variant.hideSourceIds,...proof.replaced])].sort();
const exterior=variant.overlays.find(o=>o.asset==='caillou_exterior_doors');assert.ok(exterior);
exterior.hiddenOverlayIds=['caillou.exterior.patio.wood','caillou.exterior.patio.glass'];
const spec={asset:'caillou_patio',replacesSourceIds:[],addedOverlayIds:[...seen].sort(),rigs:proof.rigs,
  roofOverlayIds:proof.objects.filter(o=>o.roof).map(o=>o.id)};
variant.overlays=variant.overlays.filter(o=>o.asset!=='caillou_patio');variant.overlays.push(spec);
const excluded=new Set(['deck','canopy','facade_battens','orange_glazed_door','rug','wall_tv','flowers_and_vases','lantern_and_cup','console_small_items','utility_meter_and_panel','shed_walkway']);
variant.additionalColliders=proof.source_objects.filter(r=>!excluded.has(r.id.split('.').at(-1))).map(row=>{
  const [lo,hi]=row.bounds_m,k=meta.units.meters_per_foot;
  return{id:row.id,bounds:[lo[1]/k,hi[1]/k,lo[0]/k,hi[0]/k],style_mask:1};
});
// Existing post geometry supplies four narrow footprints; never use the whole canopy box.
for(const id of proof.replaced.filter(id=>/00031[4-7]$/.test(id))){
  const row=meta.meshStates.find(m=>m.id===id),b=row.bounds,k=meta.units.meters_per_foot;
  variant.additionalColliders.push({id:'patio.post.'+id,bounds:[-b.max[2]/k,-b.min[2]/k,b.min[0]/k,b.max[0]/k],style_mask:1});
}
meta.assets.overlays.caillou_patio={url:'caillou-patio.glb',bytes:buffer.length,sha256:sha(buffer)};
meta.patioVerification={sourceBlendSha256:proof.source_sha256,assetGroups:native.objects.length,meshes:seen.size,triangles,colliders:variant.additionalColliders.length,
  originalHouseUnchanged:true,estimatedDimensions:true,renderingTest:false,roofOverlayIds:spec.roofOverlayIds};
await writeFile('web/public/assets/caillou-patio.glb',buffer);
await writeFile('web/public/assets/scene-meta.json',JSON.stringify(meta)+'\n');
await writeFile('build/patio/staging.json',JSON.stringify({passed:true,...meta.patioVerification,asset:meta.assets.overlays.caillou_patio,optimization},null,2)+'\n');
console.log(JSON.stringify({passed:true,...meta.patioVerification,bytes:buffer.length}));
