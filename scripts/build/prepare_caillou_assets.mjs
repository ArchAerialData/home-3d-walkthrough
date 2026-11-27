/** Stage validated Caillou supplements while preserving the botanical base. */
import assert from 'node:assert/strict';
import {readFile,writeFile,copyFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
import {Matrix4,Vector3,Quaternion,Box3} from 'three';
import {parseGlb,accessorComponentBytes} from './optimize_detail_delivery.mjs';
import {navigationConfig,blocked} from '../../web/src/navigation.js';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const sha=b=>createHash('sha256').update(b).digest('hex');
const read=p=>readFile(path.resolve(root,p));
const json=async p=>JSON.parse(await read(p));
const houseSha='3f6f8f43280ed83db627ab1504c4d1e6f838756828565292fb80560cdaa52be1';
const modelSha='6358e2182d798f3d8f82dffbe7d15f84c0ec0f4a84a82b1261eb3edcf2daefc7';
const allowed=['source.mesh.000531','source.mesh.000532'];
const checkFile=async record=>{const b=await read(record.path);assert.equal(sha(b),record.sha256,record.path);if(record.bytes!==undefined)assert.equal(b.length,record.bytes);return b;};
const [metadata,config,proof,saved]=await Promise.all([
  json('web/public/assets/scene-meta.json'),json('config/caillou-plan.json'),
  json('build/caillou/overlay.json'),json('build/caillou/saved-report.json'),
]);
assert.equal(proof.passed,true,'Native TV overlay check must pass.');
assert.equal(saved.passed,true,'Reopened TV source check must pass.');
assert.equal(saved.blend_sha256,proof.blend.sha256,'Saved TV proof must bind this Blender asset.');
assert.deepEqual(saved.asset,proof.asset,'Saved TV proof must bind this export.');
assert.equal(sha(await read('source/blender/house.blend')),houseSha,'Protected house changed.');
assert.equal(proof.house_sha256,houseSha);
assert.equal(metadata.assets.model.sha256,modelSha);
assert.equal(sha(await read('web/public/assets/house-mobile.glb')),modelSha);
assert.deepEqual(config.hideSourceIds,['source.mesh.000502','source.mesh.000516',...allowed]);assert.deepEqual(proof.replaces_source_ids,allowed);
assert.equal(config.baseStyle,0);assert.equal(config.id,'caillou');
assert.equal(proof.clearance.passed,true);
assert.equal(proof.placement.width_height_scale,1.7);
await checkFile(proof.blend);
const bytes=await checkFile(proof.asset),doc=parseGlb(bytes),{json:g}=doc;
const parents=new Map(),world=new Map();
g.nodes.forEach((n,i)=>(n.children||[]).forEach(c=>{assert.ok(!parents.has(c));parents.set(c,i);}));
const matrix=i=>{if(world.has(i))return world.get(i);const n=g.nodes[i];
  const local=n.matrix?new Matrix4().fromArray(n.matrix):new Matrix4().compose(new Vector3().fromArray(n.translation||[0,0,0]),new Quaternion().fromArray(n.rotation||[0,0,0,1]),new Vector3().fromArray(n.scale||[1,1,1]));
  const result=parents.has(i)?new Matrix4().multiplyMatrices(matrix(parents.get(i)),local):local;world.set(i,result);return result;};
assert.equal(g.animations?.length||0,0);assert.equal(g.cameras?.length||0,0);
const records=[],seen=new Set(),k=metadata.units.meters_per_foot;
g.nodes.forEach((n,i)=>{
  assert.ok(!n.extras?.source_id,'Overlay cannot add source IDs.');
  if(n.mesh===undefined)return;
  const id=n.extras?.replaces_source_id;assert.ok(allowed.includes(id)&&!seen.has(id));seen.add(id);
  assert.ok(n.extras.overlay_id);
  const mesh=g.meshes[n.mesh];assert.equal(mesh.primitives.length,1);
  const p=mesh.primitives[0];assert.equal(p.mode??4,4);
  const a=g.accessors[p.attributes.POSITION];assert.equal(a.componentType,5126);assert.equal(a.type,'VEC3');
  const data=accessorComponentBytes(doc,p.attributes.POSITION),box=new Box3(),v=new Vector3();
  for(let q=0;q<a.count;q++)box.expandByPoint(v.set(data.readFloatLE(q*12),data.readFloatLE(q*12+4),data.readFloatLE(q*12+8)).applyMatrix4(matrix(i)));
  const actual={min:box.min.toArray(),max:box.max.toArray()},original=metadata.meshStates.find(m=>m.id===id);
  const expected=Object.fromEntries(['min','max'].map(s=>[s,original.bounds[s].map((c,axis)=>axis===0?(c-16.6*k)*1.7+16.6*k:axis===1?(c-3*k)*1.7+3*k:c+.015*k)]));
  const error=Math.max(...['min','max'].flatMap(s=>actual[s].map((v,j)=>Math.abs(v-expected[s][j]))));
  assert.ok(error<1e-5,`${id}: enlarged TV bounds differ from recipe (${error}).`);
  const triangles=(p.indices===undefined?a.count:g.accessors[p.indices].count)/3;assert.equal(triangles,12);
  records.push({source_id:id,overlay_id:n.extras.overlay_id,bounds:actual,triangles,max_bounds_error_m:error});
});
assert.equal(seen.size,2);assert.equal(g.meshes.length,2);assert.equal(g.materials.length,2);assert.equal(g.images.length,3);
const screen=g.materials.find(m=>m.extras?.source_id==='mat.caillou.tv_screen');
assert.ok(screen?.emissiveTexture,'The screen must contain its own emissive artwork.');
const image=g.images[g.textures[screen.emissiveTexture.index].source],view=g.bufferViews[image.bufferView];assert.equal(image.mimeType,'image/jpeg');
const encoded=doc.bin.subarray(view.byteOffset||0,(view.byteOffset||0)+view.byteLength);
assert.equal(sha(encoded),proof.artwork.sha256,'Embedded artwork must preserve the optimized JPEG.');
assert.equal(sha(await read(proof.artwork.path)),proof.artwork.sha256);
const placement=await json('build/caillou/placement.json'),placementSaved=await json('build/caillou/placement-saved-report.json');
assert.equal(placement.passed,true);assert.equal(placementSaved.passed,true);assert.equal(placement.clearance.passed,true);
assert.equal(placement.house_sha256,houseSha);assert.equal(placementSaved.house_sha256,houseSha);
assert.deepEqual(placement.removedSourceIds,['source.mesh.000502','source.mesh.000516']);
await checkFile(placement.blend);assert.equal(placementSaved.blend_sha256,placement.blend.sha256);
assert.deepEqual(placementSaved.placementOverrides,placement.placementOverrides);
assert.equal(placement.console_centering.already_centered,true);assert.ok(placement.console_centering.center_error_ft<1e-5);
assert.deepEqual(placement.console_centering.translation,[0,0,0]);
const chairIds=Array.from({length:10},(_,i)=>`source.mesh.${String(504+i).padStart(6,'0')}`);
const plans=new Map([['source.group.000503',{ids:chairIds,delta:[-3*Math.cos(.7)*k,0,(3*Math.sin(.7)+2)*k]}],
  ...[514,515].map(n=>[`source.mesh.${String(n).padStart(6,'0')}`,{ids:[`source.mesh.${String(n).padStart(6,'0')}`],delta:[-1.6*k,0,2.8*k]}]),
  ...[517,518,519].map(n=>[`source.mesh.${String(n).padStart(6,'0')}`,{ids:[`source.mesh.${String(n).padStart(6,'0')}`],delta:[0,0,2*k]}])]);
assert.equal(placement.placementOverrides.length,plans.size);
const seenRoots=new Set(),additionalColliders=[];
for(const moved of placement.placementOverrides){
  const plan=plans.get(moved.rootSourceId);assert.ok(plan&&!seenRoots.has(moved.rootSourceId),'Undeclared placement root.');seenRoots.add(moved.rootSourceId);
  assert.deepEqual(moved.meshSourceIds,plan.ids);const delta=plan.delta;
  assert.ok(Math.max(...delta.map((v,i)=>Math.abs(v-moved.translation[i])))<1e-6,'Placement differs from the authorized furniture recipe.');
  const originalBox=new Box3();for(const id of plan.ids){const b=metadata.meshStates.find(m=>m.id===id).bounds;originalBox.expandByPoint(new Vector3().fromArray(b.min));originalBox.expandByPoint(new Vector3().fromArray(b.max));}
  const originalBounds={min:originalBox.min.toArray(),max:originalBox.max.toArray()};
  for(const side of ['min','max'])for(let axis=0;axis<3;axis++){
    assert.ok(Math.abs(originalBounds[side][axis]-moved.originalBounds[side][axis])<1e-5);
    assert.ok(Math.abs(originalBounds[side][axis]+delta[axis]-moved.bounds[side][axis])<1e-5);
  }
  assert.deepEqual(moved.colliderOverrides,[]);assert.equal(moved.additionalColliders.length,moved.rootSourceId==='source.group.000503'?1:0);
  for(const obstacle of moved.additionalColliders){
    assert.equal(obstacle.id,'caillou.armchair');assert.equal(obstacle.style_mask,1);
    const footprint=[-moved.bounds.max[2]/k,-moved.bounds.min[2]/k,moved.bounds.min[0]/k,moved.bounds.max[0]/k];
    assert.ok(Math.max(...footprint.map((v,i)=>Math.abs(v-obstacle.bounds[i])))<1e-4);additionalColliders.push(obstacle);
  }
}
const bottles=await json('build/caillou/bottles.json'),bottlesSaved=await json('build/caillou/bottles-saved-report.json');
assert.equal(bottles.passed,true);assert.equal(bottlesSaved.passed,true);assert.equal(bottles.clearance.passed,true);
assert.equal(bottles.house_sha256,houseSha);await checkFile(bottles.blend);
assert.equal(bottles.placement_sha256,sha(await read('build/caillou/placement.json')),'Bottles must use the final furniture placement.');
assert.equal(bottles.bottle_count,5);assert.equal(bottles.shared_meshes,3);assert.equal(bottles.shared_materials,3);
assert.ok(bottles.bottles.every(b=>b.support_passed&&b.intersecting_source_ids.length===0),'Bottles must rest on existing surfaces without intersections.');
assert.equal(bottlesSaved.blend_sha256,bottles.blend.sha256);assert.deepEqual(bottlesSaved.asset,bottles.asset);
const bottleBytes=await checkFile(bottles.asset),bottleDoc=parseGlb(bottleBytes),bottleGlb=bottleDoc.json;
const bottleIds=Array.from({length:5},(_,i)=>['body','cap','label'].map(part=>`caillou.bottle.${String(i+1).padStart(2,'0')}.${part}`)).flat();
assert.ok(bottleBytes.length<400000,'Bottle supplement exceeds its mobile delivery budget.');
assert.equal(bottleGlb.meshes.length,3,'All five bottles must share their three geometry parts.');assert.equal(bottleGlb.materials.length,3);
assert.equal(bottleGlb.animations?.length||0,0);assert.equal(bottleGlb.cameras?.length||0,0);
const bottleParents=new Map(),bottleWorld=new Map(),bottleObjects=[];
bottleGlb.nodes.forEach((n,i)=>(n.children||[]).forEach(c=>{assert.ok(!bottleParents.has(c));bottleParents.set(c,i);}));
const bottleMatrix=i=>{if(bottleWorld.has(i))return bottleWorld.get(i);const n=bottleGlb.nodes[i];
  const local=n.matrix?new Matrix4().fromArray(n.matrix):new Matrix4().compose(new Vector3().fromArray(n.translation||[0,0,0]),new Quaternion().fromArray(n.rotation||[0,0,0,1]),new Vector3().fromArray(n.scale||[1,1,1]));
  const result=bottleParents.has(i)?new Matrix4().multiplyMatrices(bottleMatrix(bottleParents.get(i)),local):local;bottleWorld.set(i,result);return result;};
for(const[i,n]of bottleGlb.nodes.entries()){
  assert.ok(!n.extras?.source_id&&!n.extensions?.KHR_lights_punctual);if(n.mesh===undefined)continue;
  const id=n.extras?.overlay_id;assert.ok(bottleIds.includes(id)&&!bottleObjects.some(o=>o.overlay_id===id));
  const mesh=bottleGlb.meshes[n.mesh];assert.equal(mesh.primitives.length,1);const p=mesh.primitives[0];assert.equal(p.mode??4,4);
  const a=bottleGlb.accessors[p.attributes.POSITION];assert.equal(a.componentType,5126);assert.equal(a.type,'VEC3');
  const data=accessorComponentBytes(bottleDoc,p.attributes.POSITION),box=new Box3(),v=new Vector3();
  for(let q=0;q<a.count;q++)box.expandByPoint(v.set(data.readFloatLE(q*12),data.readFloatLE(q*12+4),data.readFloatLE(q*12+8)).applyMatrix4(bottleMatrix(i)));
  const bounds={min:box.min.toArray(),max:box.max.toArray()},triangles=(p.indices===undefined?a.count:bottleGlb.accessors[p.indices].count)/3;
  const authored=bottles.objects.find(o=>o.overlay_id===id);assert.ok(authored);assert.equal(triangles,authored.triangles);
  for(const side of ['min','max'])for(let axis=0;axis<3;axis++)assert.ok(Math.abs(bounds[side][axis]-authored.bounds[side][axis])<1e-5);
  const material=bottleGlb.materials[p.material];assert.equal(material.extras.source_id,material.extras.overlay_material_id);assert.ok(material.extras.source_id.startsWith('mat.caillou.'));
  assert.equal(material.alphaMode??'OPAQUE','OPAQUE');assert.ok(!material.extensions?.KHR_materials_transmission);
  bottleObjects.push({overlay_id:id,bounds,triangles,material_id:material.extras.source_id});
}
assert.equal(bottleObjects.length,15);assert.ok(bottleObjects.reduce((sum,o)=>sum+o.triangles,0)<10000);
const nav=navigationConfig(metadata);nav.colliders=[...nav.colliders,...additionalColliders];
const pose=config.defaultWalkPose;assert.equal(blocked(pose.eye[0],pose.eye[2],nav,0),false,'TV starting camera intersects navigation geometry.');
const {schema_version,cameraProvenance,singleDisplay,...variant}=config;
variant.placementOverrides=placement.placementOverrides;
variant.overlays=[{asset:'caillou',replacesSourceIds:allowed},{asset:'caillou_bottles',replacesSourceIds:[],addedOverlayIds:bottleIds}];
metadata.presentations={default:'caillou',singleDisplay:singleDisplay===true,variants:[variant]};
metadata.assets.overlays={caillou:{url:'caillou-tv.glb',bytes:bytes.length,sha256:sha(bytes)},caillou_bottles:{url:'caillou-bottles.glb',bytes:bottleBytes.length,sha256:sha(bottleBytes)}};
metadata.caillouVerification={base_blend_sha256:houseSha,variant_blend_sha256:proof.blend.sha256,overlay_sha256:sha(bytes),objects:records,
  placement_blend_sha256:placement.blend.sha256,placement_report_sha256:sha(await read('build/caillou/placement.json')),bottle_blend_sha256:bottles.blend.sha256,bottle_objects:bottleObjects};
await copyFile(path.resolve(root,proof.asset.path),path.join(root,'web/public/assets/caillou-tv.glb'));
await copyFile(path.resolve(root,bottles.asset.path),path.join(root,'web/public/assets/caillou-bottles.glb'));
await writeFile(path.join(root,'web/public/assets/scene-meta.json'),JSON.stringify(metadata)+'\n');
const receipt={passed:true,base_model_sha256:modelSha,base_blend_sha256:houseSha,overlay:metadata.assets.overlays.caillou,objects:records,
  placement_blend:placement.blend,placementOverrides:placement.placementOverrides,console_centering:placement.console_centering,
  bottle_blend:bottles.blend,bottle_asset:metadata.assets.overlays.caillou_bottles,bottle_objects:bottleObjects,
  bottle_report_sha256:sha(await read('build/caillou/bottles.json')),bottle_saved_report_sha256:sha(await read('build/caillou/bottles-saved-report.json')),
  placement_report_sha256:sha(await read('build/caillou/placement.json')),placement_saved_report_sha256:sha(await read('build/caillou/placement-saved-report.json')),
  config_sha256:sha(await read('config/caillou-plan.json')),native_report_sha256:sha(await read('build/caillou/overlay.json')),saved_report_sha256:sha(await read('build/caillou/saved-report.json'))};
await writeFile(path.join(root,'build/caillou/staging-report.json'),JSON.stringify(receipt,null,2)+'\n');
console.log(JSON.stringify(receipt,null,2));
