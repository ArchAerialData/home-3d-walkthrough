import test from 'node:test';
import assert from 'node:assert/strict';
import {vehicleImpact,beginRagdoll,stepRagdoll} from './toad-ragdoll.js';
test('vehicle contact follows its oriented footprint and direction, including reverse',()=>{
 assert.equal(vehicleImpact({x:0,z:0},{x:0,z:0,yaw:0,speed:0}),null);
 assert.equal(vehicleImpact({x:4,z:0},{x:0,z:0,yaw:0,speed:8}),null);
 assert.ok(vehicleImpact({x:0,z:2},{x:0,z:0,yaw:0,speed:8}).vz>0);
 assert.ok(vehicleImpact({x:0,z:-2},{x:0,z:0,yaw:0,speed:-3}).vz<0);
 assert.ok(vehicleImpact({x:2,z:0},{x:0,z:0,yaw:Math.PI/2,speed:5}).vx>0);
});
test('impact tumbles with independent limbs, bounces and settles without sinking',()=>{
 let s=beginRagdoll({x:0,y:0,z:0},{vx:6,vz:1,vy:6,spin:5});let height=0,limbs=false;
 for(let i=0;i<400;i++){s=stepRagdoll(s,1/60);height=Math.max(height,s.y);limbs ||= new Set(s.joints.map(j=>j.angle)).size>1;assert.ok(s.y>=0);assert.ok(s.joints.every(j=>Number.isFinite(j.angle)&&Math.abs(j.angle)<=1.3));}
 assert.ok(height>1);assert.ok(limbs);assert.ok(s.bounces>=2);assert.ok(s.grounded);assert.equal(s.rest,0);assert.ok(Math.abs(s.roll)<.01);
});
test('solid boundaries bounce the torso and large deltas stay bounded',()=>{
 const s=beginRagdoll({x:0,y:1,z:0},{vx:10,vz:0,vy:2,spin:5});const n=stepRagdoll(s,100,()=>false);
 assert.equal(n.x,0);assert.ok(n.vx<0);assert.equal(n.age,.05);
});
