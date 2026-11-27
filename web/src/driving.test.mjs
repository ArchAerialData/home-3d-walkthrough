import test from 'node:test';import assert from 'node:assert/strict';
import {DRIVE_START,canDrive,stepDriving,vehicleBounds,vehiclePoint,curbHeight,drivingWorld} from './driving.js';
import {readFile} from 'node:fs/promises';
test('Driving crosses grass and curbs, accelerates/reverses and stops at world edge',()=>{
 let s={...DRIVE_START};assert.ok(canDrive(s));
 for(let i=0;i<120;i++)s=stepDriving(s,{throttle:1},1/60);
 assert.ok(s.x<DRIVE_START.x-3);assert.ok(s.speed>0);assert.ok(s.roll>0);
 for(let i=0;i<120;i++)s=stepDriving(s,{brake:true},1/60);
 assert.equal(s.speed,0);
 const stopped=s.x;for(let i=0;i<60;i++)s=stepDriving(s,{throttle:-1},1/60);
 assert.ok(s.x>stopped);assert.ok(s.speed<0);
 for(let i=0;i<1200;i++){s=stepDriving(s,{throttle:1},1/30);assert.ok(canDrive(s));}
 assert.equal(s.speed,0);assert.ok(s.hit);assert.ok(s.x<-40&&s.x>-44);
});
test('Full vehicle footprint blocks solids and drainage but permits open grass',()=>{
 for(const [x,z]of [[0,0],[25,0],[-44,-5],[54,-5]])assert.equal(canDrive({...DRIVE_START,x,z}),false);
 for(const [x,z,yaw]of [[-23.3,-10,0],[5,16.7,Math.PI/2],[-30,-10,0],[37,16,0],[15,-5,0]])assert.ok(canDrive({...DRIVE_START,x,z,yaw}));
 const s={...DRIVE_START,yaw:.7},bounds=vehicleBounds(s);
 for(const a of [-1.1,1.1])for(const b of [-2.46,2.46]){const p=vehiclePoint(s,a,b);assert.ok(p.x>=bounds[0]&&p.x<=bounds[1]&&p.z>=bounds[2]&&p.z<=bounds[3]);}
});
test('Authored scene obstacles retain clear driveway and grass; brake/reverse signals follow intent',async()=>{
 const meta=JSON.parse(await readFile(new URL('../public/assets/scene-meta.json',import.meta.url))),world=drivingWorld(meta);
 assert.ok(canDrive(DRIVE_START,world));assert.ok(canDrive({...DRIVE_START,x:-32,z:6},world));
 assert.equal(canDrive({...DRIVE_START,x:25,z:0},world),false);
 assert.ok(curbHeight({...DRIVE_START,x:-20.64,z:-10,yaw:0})>0);
 assert.equal(stepDriving({...DRIVE_START,speed:2},{throttle:-1},.1).braking,true);
 assert.equal(stepDriving({...DRIVE_START,speed:2},{throttle:-1},.1).reversing,false);
 assert.equal(stepDriving(DRIVE_START,{throttle:-1},.1).reversing,true);
 assert.equal(stepDriving(DRIVE_START,{brake:true},.1).braking,true);
});
test('Steering follows travel direction, frame delta is capped and no input slows the car',()=>{
 const s={...DRIVE_START,x:-23,z:0,yaw:0,speed:2};
 const left=stepDriving(s,{steer:1,throttle:1},.05),right=stepDriving(s,{steer:-1,throttle:1},.05);
 assert.ok(left.yaw>0);assert.ok(right.yaw<0);
 assert.ok(stepDriving({...s,speed:-2},{steer:1,throttle:-1},.05).yaw<0);
 assert.deepEqual(stepDriving(s,{},100),stepDriving(s,{},.1));assert.ok(stepDriving(s,{},.1).speed<s.speed);
});

test('Expanded streets and fields remain drivable; nearby houses and poles block cars',async()=>{
 const meta=JSON.parse(await readFile(new URL('../public/assets/scene-meta.json',import.meta.url))),world=drivingWorld(meta);
 for(const [x,z]of [[-23.4,-80],[-80,16.7],[65,-55],[-95,-35],[80,40]])assert.ok(canDrive({...DRIVE_START,x,z,yaw:0},world));
 for(const [x,z]of [[-7,-39],[-44,-34],[46,-38],[-91,-8]])assert.equal(canDrive({...DRIVE_START,x,z},world),false);
 assert.deepEqual(world.bounds,[-112,92,-112,67]);
});
