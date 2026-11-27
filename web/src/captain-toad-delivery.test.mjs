import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {segmentClear} from './navigation.js';
import {DRIVE_START,stepDriving,drivingWorld} from './driving.js';
import {vehicleImpact} from './toad-ragdoll.js';
test('Toad starts farther outdoors directly reachable from the parked Lexus',()=>{
 const m=JSON.parse(readFileSync(new URL('../public/assets/scene-meta.json',import.meta.url)));
 for(const c of Object.values(m.captainToad.circuits)){
  const start=c.legs[0].path[0],point={x:start.z*m.units.meters_per_foot,z:-start.x*m.units.meters_per_foot};
  assert.ok(Math.hypot(point.x-DRIVE_START.x,point.z-DRIVE_START.z)>5);
  let car={...DRIVE_START},contact=false;
  for(let i=0;i<100;i++){car=stepDriving(car,{throttle:1},.05,drivingWorld(m));if(vehicleImpact(point,car)){contact=true;break;}}
  assert.ok(contact,'Straight drive from spawn reaches Toad without a turn');
 }
});
test('Captain Toad preserves the skin, three distinct clips and a small asset budget',()=>{
 const b=readFileSync(new URL('../public/assets/captain-toad.glb',import.meta.url));
 const g=JSON.parse(b.subarray(20,20+b.readUInt32LE(12)));
 assert.ok(b.length<600000);assert.equal(g.skins[0].joints.length,29);
 assert.deepEqual(g.animations.map(a=>a.name).sort(),['captain_toad.idle','captain_toad.run','captain_toad.walk']);
 assert.ok(g.animations.every(a=>a.channels.some(c=>c.target.path==='rotation')));
});
test('all four complete roaming circuits avoid their variant furniture',()=>{
 const m=JSON.parse(readFileSync(new URL('../public/assets/scene-meta.json',import.meta.url)));
 assert.equal(Object.keys(m.captainToad.circuits).length,4);
 for(const c of Object.values(m.captainToad.circuits))for(const [i,leg]of c.legs.entries()){
  assert.ok(leg.path.slice(1).every((p,j)=>segmentClear(leg.path[j],p,c.nav,0)));
  assert.deepEqual(leg.path.at(-1),c.legs[(i+1)%c.legs.length].path[0]);
 }
});
