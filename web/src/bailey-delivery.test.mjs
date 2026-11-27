import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {Group,Mesh,BoxGeometry,MeshStandardMaterial,Texture} from 'three';
import {validateOverlayModel,resolvePresentation} from './scene.js';
import {applyOverlayVisibility} from './overlay-visibility.js';
import {createPresentationMaterials} from './presentation-materials.js';
test('Three native Bailey assets restore finishes, normal TV and shared exterior without changing Caillou',async()=>{
 globalThis.self=globalThis;globalThis.createImageBitmap=async()=>({width:256,height:256,close(){}});globalThis.ProgressEvent=class{};
 const meta=JSON.parse(await readFile(new URL('../public/assets/scene-meta.json',import.meta.url)));
 const variants=meta.presentations.variants,bailey=variants.filter(v=>v.id.startsWith('bailey_')),sourceIds=new Set(meta.meshStates.map(m=>m.id));
 assert.deepEqual(bailey.map(v=>v.label),['Bailey v1','Bailey v2','Bailey v3']);assert.equal(meta.presentations.default,'bailey_v3');
 assert.equal(meta.presentations.singleDisplay,false);assert.equal(meta.presentations.hideOriginalStyles,true);
 const overlays=new Map();
 for(const v of bailey){
  assert.equal(resolvePresentation(meta,v.id).variant.id,v.id);
  for(const tv of ['source.mesh.000531','source.mesh.000532'])assert.ok(!v.hideSourceIds.includes(tv));
  assert.equal(v.lazy,true);assert.equal(v.materialBindings['mat.source.000096'],undefined);
  for(const id of meta.exteriorDoorVerification.hiddenSourceIds)assert.ok(v.hideSourceIds.includes(id));
  assert.ok(!v.overlays.some(o=>o.asset==='caillou_tv'));
  assert.ok(v.hideSourceIds.includes('source.mesh.000097'));
  assert.ok(v.excludedSourceColliderIndices.every(i=>i>=43&&i<=50));
  const b=await readFile(new URL(`../public/assets/${v.id}.glb`,import.meta.url));
  const gltf=await new GLTFLoader().parseAsync(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength),'');
  const spec=v.overlays[0],verified=validateOverlayModel(gltf.scene,v,sourceIds,spec);
  assert.ok(verified.triangles<150000&&b.length<30000000);assert.equal(gltf.animations.length,0);
  const materialIds=new Set(verified.entries.map(e=>e.object.material.userData.source_id));
  for(const id of Object.values(v.materialBindings))assert.ok(materialIds.has(id));
  assert.ok(Object.keys(v.materialBindings).length>30);
  overlays.set(v.id,{...verified,spec,object:gltf.scene,variantId:v.id});
 }
 const c=variants.find(v=>v.id==='caillou');
 const shared=c.overlays.filter(s=>s.visibleVariantIds);
 assert.equal(shared.length,4);
 for(const spec of shared)overlays.set(spec.asset,{spec,object:new Group(),entries:[],variantId:'caillou'});
 for(const v of bailey){
  applyOverlayVisibility(overlays,v.id,'walk');
  for(const other of bailey)assert.equal(overlays.get(other.id).object.visible,other.id===v.id);
  for(const spec of shared)assert.ok(overlays.get(spec.asset).object.visible);
  const overlay=overlays.get(v.id);
  for(const id of overlay.spec.hiddenOverlayIds)assert.equal(overlay.entries.find(e=>e.id===id).object.visible,false);
 }
 const sourceMaterials=new Map(Object.keys(bailey[0].materialBindings).map(id=>{const m=new MeshStandardMaterial();m.userData.source_id=id;return[id,m];}));
 const entries=[...sourceMaterials.values()].map(m=>({object:new Mesh(new BoxGeometry(1,1,1),m)}));
 const batches=[{object:new Mesh(new BoxGeometry(),entries[0].object.material)}];
 const before=entries.map(e=>e.object.material),batchBefore=batches[0].object.material;
 const binding=createPresentationMaterials(entries,batches,overlays,variants);
 for(const v of bailey){binding.apply(v.id);assert.ok(entries.some((e,i)=>e.object.material!==before[i]));assert.notEqual(batches[0].object.material,batchBefore);}
 binding.apply('caillou');for(let i=0;i<entries.length;i++)assert.equal(entries[i].object.material,before[i]);assert.equal(batches[0].object.material,batchBefore);
 applyOverlayVisibility(overlays,'caillou','walk');for(const v of bailey)assert.equal(overlays.get(v.id).object.visible,false);
 binding.dispose();
});

test('Compatible recoloring retains source relief and doorway depth bias',()=>{
 const source=new MeshStandardMaterial(),authored=new MeshStandardMaterial();source.userData.source_id='source.wood';authored.userData.source_id='mat.bailey.wood';
 source.normalMap=new Texture();source.roughnessMap=new Texture();source.normalScale.set(.2,.3);source.polygonOffset=true;source.polygonOffsetFactor=-1;
 const mesh=new Mesh(new BoxGeometry(),source),binding=createPresentationMaterials([{object:mesh}],[],new Map([['bailey',{entries:[{object:new Mesh(new BoxGeometry(),authored)}]}]]),[{id:'bailey',materialBindings:{'source.wood':'mat.bailey.wood'}}]);
 binding.apply('bailey');assert.equal(mesh.material.normalMap,source.normalMap);assert.equal(mesh.material.roughnessMap,source.roughnessMap);assert.deepEqual(mesh.material.normalScale.toArray(),[.2,.3]);assert.equal(mesh.material.polygonOffsetFactor,-1);
 binding.apply('caillou');assert.equal(mesh.material,source);binding.dispose();
});

test('Bailey soundbar support and traversable dining aisle match native geometry',async()=>{
 const meta=JSON.parse(await readFile(new URL('../public/assets/scene-meta.json',import.meta.url)));
 for(const v of meta.presentations.variants.filter(v=>v.id.startsWith('bailey_'))){
  const r=JSON.parse(await readFile(new URL(`../../build/bailey/${v.id}.json`,import.meta.url)));
  assert.ok(Math.abs(r.object_bounds.media_console.max[2]-.762)<1e-5);
  assert.ok(Math.abs(r.object_bounds.entry_console.max[2]-.82296)<1e-5);
  const northSeats=r.additionalColliders.filter(c=>c.id.includes('dining_chair')).map(c=>c.bounds[1]);
  const stools=r.additionalColliders.filter(c=>c.id.includes('retained_stool'));
  assert.equal(stools.length,3);
  const aisle=(Math.min(...stools.map(c=>c.bounds[0]))-Math.max(...northSeats))*meta.units.meters_per_foot;
  assert.ok(aisle>=.9,`${v.id} dining aisle ${aisle}m`);
  assert.ok(v.placementOverrides.length>10);assert.ok(v.excludedSourceColliderIndices.includes(44));
  const center=(3.9624+6.583680116271973)/2;
  assert.ok(Math.abs((r.object_bounds.media_console.min[0]+r.object_bounds.media_console.max[0])/2-center)<1e-5);
  assert.ok(Math.abs(r.object_bounds.sofa.min[1]-.204216-.03)<1e-5,'Sofa back sits 3 cm from wall');
  for(const id of ['source.mesh.000527','source.mesh.000531','source.mesh.000532']){
   const placed=v.placementOverrides.find(p=>p.rootSourceId===id);assert.ok(placed);
   assert.ok(Math.abs((placed.bounds.min[0]+placed.bounds.max[0])/2-center)<1e-5,'TV and soundbar align with half wall');
  }
  const seat=r.object_bounds.lounge_chair;
  const delta=[center,4.3434].map((target,i)=>target-(seat.min[i]+seat.max[i])/2),length=Math.hypot(...delta);
  assert.ok(delta.reduce((sum,d,i)=>sum+d*seat.forward[i],0)/length>.99,'Lounge chair faces TV');
  assert.ok(Math.abs((r.object_bounds.sofa.min[0]+r.object_bounds.sofa.max[0])/2-(center-.45))<1e-5,'Sofa shifts away from dining');
  assert.ok(Math.abs((r.object_bounds.coffee_table.min[0]+r.object_bounds.coffee_table.max[0])/2-(center-.45))<1e-5,'Coffee table centers on sofa');
 }
});


test('Bailey fruit plates are supported entirely by the authored dining tables',async()=>{
 const meta=JSON.parse(await readFile(new URL('../public/assets/scene-meta.json',import.meta.url)));
 for(const v of meta.presentations.variants.filter(v=>v.id.startsWith('bailey_'))){
  const b=v.placementOverrides.find(p=>p.rootSourceId==='source.mesh.000764').bounds;
  const round=v.id==='bailey_v2',cx=8.1,cz=round?-1.21:-1.16,top=round?.7925:.7975;
  assert.ok(Math.abs(b.min[1]-top)<1e-6);
  for(const x of [b.min[0],b.max[0]])for(const z of [b.min[2],b.max[2]]){
   if(round)assert.ok(Math.hypot(x-cx,z-cz)<.61);
   else {assert.ok(Math.abs(x-cx)<.925);assert.ok(Math.abs(z-cz)<.4);}
  }
 }
});
