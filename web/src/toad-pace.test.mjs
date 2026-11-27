import test from 'node:test';import assert from 'node:assert/strict';
import {distanceFromCircuit,approachSpeed,TOAD_PACE} from './toad-pace.js';
test('catch-up measures distance from route segments, not only destinations',()=>{
 const c={nav:{metersPerFoot:.3048},legs:[{path:[{x:0,z:0},{x:100,z:0}]}]};
 assert.equal(distanceFromCircuit({x:50,z:0},c),0);
 assert.ok(distanceFromCircuit({x:50,z:20},c)>4);
 assert.ok(distanceFromCircuit({x:50,z:4},c)<1.5);
});
test('walking accelerates smoothly and catch-up settles to normal pace without overshoot',()=>{
 let speed=approachSpeed(0,TOAD_PACE.walk,.05);assert.ok(speed>0&&speed<TOAD_PACE.walk);
 for(let i=0;i<60;i++)speed=approachSpeed(speed,TOAD_PACE.catchUp,.05);
 assert.equal(speed,TOAD_PACE.catchUp);
 for(let i=0;i<60;i++)speed=approachSpeed(speed,TOAD_PACE.walk,.05);
 assert.equal(speed,TOAD_PACE.walk);assert.ok(TOAD_PACE.door<TOAD_PACE.walk);
});
