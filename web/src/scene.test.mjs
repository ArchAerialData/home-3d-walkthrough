import test from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import {validateSceneGeometry,validateOverlayModel,resolvePresentation,initialPresentation,presentationShareUrl} from './scene.js';

function fixture(){
  const object=new T.Mesh(new T.BoxGeometry(1,2,3));object.updateMatrixWorld(true);
  const entry={id:'source.mesh.000109',object,meta:{triangles:12,bounds:{min:[-.5,-1,-1.5],max:[.5,1,1.5]}}};
  const metadata={expected:{triangles:12,originalTriangles:12,botanicalMeshes:0}};
  return{entry,metadata};
}
test('Untouched source meshes retain strict per-object bounds and triangle checks',()=>{
  const{entry,metadata}=fixture();assert.equal(validateSceneGeometry([entry],metadata).botanicalMeshes,0);
  entry.object.position.x=.001;entry.object.updateMatrixWorld(true);
  assert.throws(()=>validateSceneGeometry([entry],metadata),/bounds contract/);
  entry.object.position.x=0;entry.object.updateMatrixWorld(true);entry.meta.triangles=11;
  assert.throws(()=>validateSceneGeometry([entry],metadata),/triangle contract/);
});
test('Explicit botanical geometry has separately reported actual and original counts, without relaxed bounds',()=>{
  const{entry,metadata}=fixture();entry.meta.botanical=true;
  metadata.expected.botanicalMeshes=1;metadata.expected.originalTriangles=252;
  metadata.botanicalOverrides={[entry.id]:{bounds:structuredClone(entry.meta.bounds),triangles:12,primitiveCount:1,originalTriangles:252}};
  const result=validateSceneGeometry([entry],metadata);
  assert.equal(result.triangles,12);assert.equal(result.originalTriangles,252);assert.equal(result.botanicalMeshes,1);
  entry.object.position.z=.001;entry.object.updateMatrixWorld(true);
  assert.throws(()=>validateSceneGeometry([entry],metadata),/bounds contract/);
});
test('Undeclared replacement IDs, missing replacements and changed primitive counts fail',()=>{
  const{entry,metadata}=fixture();entry.meta.botanical=true;
  assert.throws(()=>validateSceneGeometry([entry],metadata),/Undeclared/);
  metadata.expected.botanicalMeshes=1;
  metadata.botanicalOverrides={[entry.id]:{bounds:entry.meta.bounds,triangles:12,primitiveCount:2}};
  assert.throws(()=>validateSceneGeometry([entry],metadata),/Botanical triangle/);
  metadata.botanicalOverrides[entry.id].primitiveCount=1;
  assert.throws(()=>validateSceneGeometry([],metadata),/inventory/);
});

const presentations={styles:[{id:'oxblood_olive',index:0},{id:'teal_rust',index:1},{id:'sage',index:2}],rooms:[{id:'living'},{id:'kitchen'}],
  presentations:{default:'caillou',variants:[{id:'caillou',label:"Caillou's Plan",baseStyle:0,asset:'caillou',hideSourceIds:['frame','screen'],
    defaultWalkPose:{frame:'html_feet',eye:[4.7,5.4,16.749],yaw:-1.6,pitch:0,fov:72,referenceAspect:837/840}}]}};
test('Caillou is the default while numeric layout links and explicit room overrides retain meaning',()=>{
  const initial=initialPresentation(presentations,'');assert.equal(initial.value,'caillou');assert.equal(initial.style,0);assert.ok(initial.pose);
  for(const index of[0,1,2]){const linked=initialPresentation(presentations,`?style=${index}`);assert.equal(linked.style,index);assert.equal(linked.variant,null);assert.equal(linked.pose,undefined);}
  const room=initialPresentation(presentations,'?style=caillou&room=kitchen&mode=orbit');
  assert.equal(room.roomId,'kitchen');assert.equal(room.pose,null);assert.equal(room.mode,'orbit');assert.equal(room.value,'caillou');
  assert.equal(initialPresentation(presentations,'?style=unknown').value,'caillou');
  assert.throws(()=>resolvePresentation(presentations,'unknown'),/Unknown/);
});
test('Single-display lock resolves every legacy link and API request to Caillou and reverses with the flag',()=>{
  const locked=structuredClone(presentations);locked.presentations.singleDisplay=true;
  for(const request of[undefined,null,0,1,2,'0','1','2','oxblood_olive','teal_rust','sage','caillou','unknown']){
    const resolved=resolvePresentation(locked,request);assert.equal(resolved.value,'caillou');assert.equal(resolved.style,0);assert.equal(resolved.variant.id,'caillou');
  }
  for(const style of['0','1','2','unknown']){
    const linked=initialPresentation(locked,`?style=${style}`);assert.equal(linked.value,'caillou');assert.ok(linked.pose);
    const room=initialPresentation(locked,`?style=${style}&room=kitchen&mode=orbit`);assert.equal(room.value,'caillou');assert.equal(room.roomId,'kitchen');assert.equal(room.pose,null);assert.equal(room.mode,'orbit');
  }
  locked.presentations.singleDisplay=false;
  for(const style of[0,1,2]){const restored=resolvePresentation(locked,style);assert.equal(restored.style,style);assert.equal(restored.variant,null);}
  assert.equal(resolvePresentation(locked).value,'caillou');
});
test('Shared default-TV links preserve the variant without forcing the ordinary living-room camera',()=>{
  const href=presentationShareUrl('https://example.test/?room=living',{value:'caillou',roomId:'living',mode:'walk',atDefaultPose:true});
  const url=new URL(href);assert.equal(url.searchParams.get('style'),'caillou');assert.equal(url.searchParams.has('room'),false);
  assert.ok(initialPresentation(presentations,url.search).pose);
  const ordinary=new URL(presentationShareUrl(href,{value:'1',roomId:'kitchen',mode:'orbit'}));
  assert.equal(ordinary.searchParams.get('style'),'1');assert.equal(ordinary.searchParams.get('room'),'kitchen');assert.equal(ordinary.searchParams.get('mode'),'orbit');
});
function overlayFixture(){
  const model=new T.Group();
  for(const id of['frame','screen']){const object=new T.Mesh(new T.BoxGeometry(1,1,.1),new T.MeshStandardMaterial());
    object.material.userData={source_id:`mat.caillou.tv_${id}`,overlay_material_id:`mat.caillou.tv_${id}`};
    object.userData={overlay_id:`caillou.tv.${id}`,replaces_source_id:id};model.add(object);}
  return{model,variant:presentations.presentations.variants[0],sourceIds:new Set(['frame','screen','unrelated'])};
}
test('Small overlay validates exactly one replacement for each original TV component',()=>{
  const f=overlayFixture(),result=validateOverlayModel(f.model,f.variant,f.sourceIds);
  assert.equal(result.entries.length,2);assert.equal(result.triangles,24);
  assert.deepEqual(result.entries.map(n=>n.replacesSourceId),['frame','screen']);
  for(const mutate of[
    f=>{f.model.children[0].userData.source_id='frame';},
    f=>{f.model.children[1].userData.replaces_source_id='frame';},
    f=>{f.model.remove(f.model.children[1]);},
    f=>{f.model.add(new T.PointLight());},
  ]){const broken=overlayFixture();mutate(broken);assert.throws(()=>validateOverlayModel(broken.model,broken.variant,broken.sourceIds));}
});

test('Declared additions are independent of hidden furniture and reject undeclared or missing meshes',()=>{
  const f=overlayFixture();f.variant={...f.variant,hideSourceIds:['frame','screen','unrelated']};
  for(const object of f.model.children)delete object.userData.replaces_source_id;
  const spec={replacesSourceIds:[],addedOverlayIds:['caillou.tv.frame','caillou.tv.screen']};
  assert.equal(validateOverlayModel(f.model,f.variant,f.sourceIds,spec).entries.length,2);
  assert.throws(()=>validateOverlayModel(f.model,f.variant,f.sourceIds,{...spec,addedOverlayIds:['caillou.tv.frame']}),/Undeclared/);
  assert.throws(()=>validateOverlayModel(f.model,f.variant,f.sourceIds,{...spec,addedOverlayIds:[...spec.addedOverlayIds,'missing']}),/inventory/);
  f.model.children[0].userData.replaces_source_id='unrelated';
  assert.throws(()=>validateOverlayModel(f.model,f.variant,f.sourceIds,spec),/replacement/);
});
