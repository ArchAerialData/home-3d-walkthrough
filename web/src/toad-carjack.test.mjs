import test from 'node:test';
import assert from 'node:assert/strict';
import {createCarjack,CARJACK} from './toad-carjack.js';
import {stepDriving,vehiclePoint} from './driving.js';
function fixture({blocked=false,ejectable=true}={}){
 let s={x:0,z:0,yaw:0,speed:0,steer:0,roll:0},player=true,finished=0,ejected=0;
 const world={bounds:[-100,100,-100,100],obstacles:blocked?[[-5,5,3,4]]:[]};
 const vehicle={get state(){return s;},halt(){s={...s,speed:0};},step(i,dt){s=stepDriving(s,i,dt,world);},setMoving(){}};
 const prank=createCarjack({house:{vehicle,setDoorTarget(){},getDoorObstacles:()=>[]},k:1,
  getNav:()=>({bounds:[-100,100,-100,100],camera:{collision_radius:.2},colliders:[]}),
  isPlayerDriving:()=>player,eject:()=>{if(!ejectable)return false;player=false;ejected++;return true;},
  onFinish:()=>finished++,routeWorker:{postMessage(){}}});
 return {prank,vehicle,get finished(){return finished;},get ejected(){return ejected;}};
}
test('fast retaliation takes the car once, parks nearby, and returns to normal',()=>{
 const f=fixture();f.prank.begin();let p={x:30,y:0,z:0},elapsed=0;
 for(;elapsed<12&&f.prank.active;elapsed+=.05){const r=f.prank.update(.05,p);if(r)p=r.position;}
 assert.equal(f.ejected,1);assert.equal(f.finished,1);assert.equal(f.prank.phase,'idle');
 assert.ok(elapsed<10);assert.ok(f.vehicle.state.z>1&&f.vehicle.state.z<11);assert.equal(f.vehicle.state.speed,0);
 for(let i=0;i<200;i++)f.prank.update(.05,p);assert.equal(f.ejected,1);
 assert.ok(CARJACK.sprint>=8);
});
test('joyride respects an obstacle and ends instead of staying stuck',()=>{
 const f=fixture({blocked:true});f.prank.begin();let p=vehiclePoint(f.vehicle.state,1.8,.15);
 for(let t=0;t<10;t+=.05){const r=f.prank.update(.05,p);if(r)p=r.position;}
 assert.equal(f.finished,1);assert.ok(f.vehicle.state.z<.6);assert.equal(f.vehicle.state.speed,0);
});
test('failed safe player exit never transfers car ownership',()=>{
 const f=fixture({ejectable:false});f.prank.begin();const p=vehiclePoint(f.vehicle.state,1.8,.15);
 for(let t=0;t<3;t+=.05)f.prank.update(.05,p);
 assert.equal(f.ejected,0);assert.equal(f.prank.driving,false);assert.equal(f.vehicle.state.z,0);
 f.prank.cancel();assert.equal(f.prank.active,false);
});
test('banish/reclaim cancellation stops a moving stolen car',()=>{
 const f=fixture();f.prank.begin();let p=vehiclePoint(f.vehicle.state,1.8,.15);
 for(let t=0;t<2;t+=.05){const r=f.prank.update(.05,p);if(r)p=r.position;}
 assert.equal(f.prank.driving,true);f.prank.cancel();assert.equal(f.vehicle.state.speed,0);assert.equal(f.prank.active,false);
});
