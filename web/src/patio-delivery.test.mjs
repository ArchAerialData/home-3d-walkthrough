import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {validateOverlayModel} from './scene.js';
import {bindOverlayRigs} from './overlay-rigs.js';
import {navigationConfig,blocked,findSafePoint} from './navigation.js';

test('Actual patio delivery parses, validates and binds without a renderer',async()=>{
  // Resource stub only: texture decoding/rendering is explicitly outside this test.
  globalThis.self=globalThis;
  globalThis.createImageBitmap=async()=>({width:256,height:256,close(){}});
  globalThis.ProgressEvent=class {constructor(type,data){this.type=type;Object.assign(this,data);}};
  const meta=JSON.parse(await readFile(new URL('../public/assets/scene-meta.json',import.meta.url)));
  const variant=meta.presentations.variants.find(v=>v.id==='caillou'),spec=variant.overlays.find(o=>o.asset==='caillou_patio');
  const bytes=await readFile(new URL('../public/assets/caillou-patio.glb',import.meta.url));
  const loaded=await new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'');
  const verified=validateOverlayModel(loaded.scene,variant,new Set(meta.meshStates.map(m=>m.id)),spec);
  assert.equal(verified.triangles,64264);assert.equal(verified.entries.length,117);
  const rear=variant.additionalColliders.find(c=>c.id==='site.patio.fence_back').bounds;
  const k=meta.units.meters_per_foot,yard=meta.backyardFootprint;
  assert.ok(Math.abs((rear[2]+rear[3])*k/2-32.6*k-yard.rear_wall_to_fence_m)<1e-5);
  assert.ok(Math.abs((rear[1]-rear[0])*k-yard.rear_boundary_length_m-.11)<1e-5);
  const side=variant.additionalColliders.find(c=>c.id==='site.patio.fence_side').bounds;
  assert.ok(Math.abs((side[3]-side[2])*k-yard.side_return_length_m-.11)<1e-5);
  assert.ok(blocked(20,32.6+8/k,{...navigationConfig(meta),colliders:variant.additionalColliders},0)===false,'Expanded lawn is walkable');
  for(const key of ['folding_chairs_left','folding_chairs_right','folding_tables','folded_recliners','chainlink']){
    assert.ok(!verified.entries.some(e=>e.id.includes(key)));
    assert.ok(!variant.additionalColliders.some(c=>c.id.includes(key)));
  }
  const pivot=new T.Group();pivot.position.set(9,0,-3);pivot.rotation.y=-Math.PI/2;pivot.updateMatrixWorld(true);
  const overlays=new Map([['patio',{spec,object:loaded.scene}]]);
  const rig=bindOverlayRigs(overlays,new Map([['door.dining.1',pivot]]));pivot.updateMatrixWorld(true);
  const initial=rig.snapshot()[0];assert.equal(initial.meshIds.length,4);
  assert.ok(initial.currentWorld.every((v,i)=>Math.abs(v-initial.referenceWorld[i])<1e-5));
  pivot.rotation.y=0;pivot.updateMatrixWorld(true);assert.notDeepEqual(rig.snapshot()[0].currentWorld,initial.currentWorld);
  const nav=navigationConfig(meta);nav.colliders=[...nav.colliders,...variant.placementOverrides.flatMap(o=>o.additionalColliders||[]),...variant.additionalColliders];
  assert.ok(verified.entries.some(e=>e.id.includes('shed_walkway')));
  assert.ok(!variant.additionalColliders.some(c=>c.id.includes('shed_walkway')));
  for(let v=-.2;v<4.5;v+=.2)assert.equal(blocked(12.55/k,32.6+v/k,nav,0),false,'Shed left passage is clear');
  const sofa=variant.additionalColliders.find(c=>c.id==='site.patio.sofa').bounds;
  assert.ok(blocked((sofa[0]+sofa[1])/2,(sofa[2]+sofa[3])/2,nav,0));
  for(const id of ['covered_patio','uncovered_patio']){
    const room=nav.rooms.find(r=>r.id===id);assert.ok(findSafePoint({x:room.view.eye[0],z:room.view.eye[2]},nav,0,[],room.footprints),id+' has reachable room-selection destination');
  }
});
