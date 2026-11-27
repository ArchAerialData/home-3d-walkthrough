import test from 'node:test';import assert from 'node:assert/strict';import {readFileSync} from 'node:fs';
import {summonPoint} from './toad-summon.js';
import {blocked,findSafePoint,segmentClear} from './navigation.js';
const meta=JSON.parse(readFileSync(new URL('../public/assets/scene-meta.json',import.meta.url)));
test('summoning finds connected clear space near visitors in every layout',()=>{
 for(const c of Object.values(meta.captainToad.circuits))for(const raw of [{x:18.8,z:3},{x:8.5,z:25},{x:4,z:-60}]){
  const origin=findSafePoint(raw,c.nav,0),k=c.nav.metersPerFoot;
  const p=summonPoint({x:origin.z*k,z:-origin.x*k},c.nav);
  assert.ok(p);assert.equal(blocked(p.x,p.z,c.nav,0),false);assert.ok(segmentClear(origin,p,c.nav,0));assert.ok(Math.hypot(p.x-origin.x,p.z-origin.z)*k<=3.6+.001);
 }
});
test('summoning on expanded fields stays near the visitor and out of vehicles',()=>{
 const nav=meta.captainToad.circuits.caillou.nav,car=[-81,-79,48,52],viewer={x:-80,z:50};
 const p=summonPoint(viewer,nav,[],car);assert.ok(p);const x=p.z*nav.metersPerFoot,z=-p.x*nav.metersPerFoot;
 assert.ok(Math.hypot(x-viewer.x,z-viewer.z)<=3.6+.001);assert.ok(x<car[0]-.5||x>car[1]+.5||z<car[2]-.5||z>car[3]+.5);
});
test('summoning fails gracefully when no clear nearby floor exists',()=>{
 const base=meta.captainToad.circuits.caillou.nav;
 assert.equal(summonPoint({x:0,z:0},{...base,colliders:[{bounds:[-100,100,-100,100],style_mask:1}]}),null);
});
