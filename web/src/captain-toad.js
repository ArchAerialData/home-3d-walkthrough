import {createCarjack} from './toad-carjack.js';
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {segmentClear,findSafePoint} from './navigation.js';
import {vehicleImpact,beginRagdoll,stepRagdoll} from './toad-ragdoll.js';
import {createToadAudio} from './toad-audio.js';
import {summonPoint} from './toad-summon.js';
import {TOAD_PACE,distanceFromCircuit,approachSpeed} from './toad-pace.js';

/** One skinned character, three authored clips, prevalidated routes; no physics loop. */
export async function createCaptainToad({scene,metadata,house,isPlayerDriving=()=>false,onCarjack=()=>false,onNotice=()=>{}}){
 const record=metadata.assets.captainToad;if(!record)return null;
 const audio=createToadAudio();let listenerDistance=0;
 const response=await fetch('/assets/'+record.url);if(!response.ok)throw new Error('Captain Toad unavailable');
 const bytes=await response.arrayBuffer();
 const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('');
 if(bytes.byteLength!==record.bytes||hash!==record.sha256)throw new Error('Captain Toad integrity mismatch');
 const gltf=await new GLTFLoader().parseAsync(bytes,'/assets/');
 const root=new T.Group();root.name='Captain Toad';const tumble=new T.Group();tumble.position.y=.45;gltf.scene.position.y=-.45;tumble.add(gltf.scene);root.add(tumble);scene.add(root);
 root.traverse(o=>{if(o.isMesh){o.castShadow=false;o.receiveShadow=true;o.frustumCulled=false;}});
 const mixer=new T.AnimationMixer(gltf.scene),actions=Object.fromEntries(gltf.animations.map(c=>[c.name.split('.').at(-1),mixer.clipAction(c)]));
 let playing=null,enabled=true,circuit,leg=0,index=1,pause=2,owned=new Set(),position={x:4,z:-25},blockedTime=0,pending=false,generation=0;
 let path=[],ragdoll=null,cooldown=0,catchingUp=false,movementSpeed=0;const k=metadata.units.meters_per_foot;
 let retaliate=false;
 const chaseWorker=new Worker(new URL('./navigation.js',import.meta.url),{type:'module'});
 const prank=createCarjack({house,k,getNav:()=>({...circuit.nav,colliders:circuit.nav.colliders.filter(c=>!c.id?.includes('lexus'))}),isPlayerDriving,eject:onCarjack,onNotice,routeWorker:chaseWorker,onFinish:()=>{summonNear(house.vehicle.state);cooldown=2;}});
 const limbs=['ArmL','ArmR','ElbowL','ElbowR','LegL','LegR','KneeL','KneeR','Head'].map(name=>gltf.scene.getObjectByName(name));
 let limbRest=[];
 const worker=new Worker(new URL('./navigation.js',import.meta.url),{type:'module'});
 worker.onmessage=({data})=>{if(data.token!==generation)return;pending=false;if(data.path){path=data.path;index=1;blockedTime=0;}};
 function animate(name){if(name===playing)return;const next=actions[name];next.reset().fadeIn(.2).play();if(playing)actions[playing].fadeOut(.2);playing=name;}
 function setPresentation(variant){
  prank.cancel();retaliate=false;generation++;pending=false;ragdoll=null;catchingUp=false;movementSpeed=0;tumble.rotation.set(0,0,0);circuit=metadata.captainToad.circuits[variant?.id];root.visible=!!circuit&&enabled;
  // Variant furniture may now occupy the previous route: restart outdoors.
  if(circuit){leg=0;index=1;path=circuit.legs[0].path;position={...path[0]};pause=3;sync();}animate('idle');mixer.update(.2);
 }
 function routingNav(){
  const nav={...circuit.nav,colliders:circuit.nav.colliders.filter(c=>!c.id?.includes('lexus'))},b=house.vehicle?.bounds();
  if(b)nav.colliders=[...nav.colliders,{id:'current.vehicle',style_mask:1,bounds:[(-b[3]-.15)/k,(-b[2]+.15)/k,(b[0]-.15)/k,(b[1]+.15)/k]}];
  return nav;
 }
 function sync(){root.position.set(position.z*k,0,-position.x*k);}
 function summonNear(viewer){
  if(!circuit)return false;
  prank.cancel();retaliate=false;
  const p=summonPoint(viewer,circuit.nav,house.getDoorObstacles(),house.vehicle?.bounds());if(!p)return false;
  position=p;ragdoll=null;catchingUp=false;movementSpeed=0;tumble.rotation.set(0,0,0);cooldown=1;blockedTime=0;sync();
  leg=circuit.legs.map((l,i)=>({i,d:Math.hypot(l.path.at(-1).x-p.x,l.path.at(-1).z-p.z)})).sort((a,b)=>a.d-b.d)[0].i;
  path=[{...p},{...circuit.legs[leg].path.at(-1)}];index=1;pause=.4;pending=true;generation++;
  worker.postMessage({token:generation,start:position,goal:path.at(-1),nav:routingNav(),style:0,doors:[]});
  animate('idle');mixer.update(.2);audio.play('recover',0);return true;
 }
 function update(dt,viewer,vehicleState=house.vehicle?.state){
  if(!circuit||!enabled||!root.visible)return;
  if(viewer)listenerDistance=root.position.distanceTo(viewer);
  dt=Math.min(.05,Math.max(0,dt));cooldown=Math.max(0,cooldown-dt);
  if(prank.active){
   const result=prank.update(dt,{x:root.position.x,y:root.position.y,z:root.position.z});
   if(result){root.position.set(result.position.x,result.position.y||0,result.position.z);position={x:-root.position.z/k,z:root.position.x/k};if(result.yaw!==undefined)root.rotation.y=result.yaw;animate(result.animation);actions[playing].setEffectiveTimeScale(result.animation==='run'?2.4:1);mixer.update(dt);}
   return;
  }
  const impact=!ragdoll&&cooldown===0&&vehicleImpact(root.position,vehicleState);
  if(impact){retaliate=isPlayerDriving();audio.play('impact',listenerDistance);ragdoll=beginRagdoll({x:root.position.x,y:root.position.y,z:root.position.z},impact);limbRest=limbs.map(b=>b?.quaternion.clone());generation++;pending=false;}
  if(ragdoll){
   const previousBounces=ragdoll.bounces;
   ragdoll=stepRagdoll(ragdoll,dt,(a,b)=>segmentClear({x:-a.z/k,z:a.x/k},{x:-b.z/k,z:b.x/k},circuit.nav,0));
   if(ragdoll.bounces>previousBounces)audio.play('land',listenerDistance);
   root.position.set(ragdoll.x,ragdoll.y,ragdoll.z);tumble.rotation.x=ragdoll.roll;tumble.rotation.z=Math.sin(ragdoll.age*4)*.35*(ragdoll.grounded?ragdoll.rest:1);
   limbs.forEach((b,i)=>{if(b&&limbRest[i])b.quaternion.copy(limbRest[i]).multiply(new T.Quaternion().setFromAxisAngle(new T.Vector3(i%2?1:0,0,i%2?0:1),ragdoll.joints[i].angle));});
   if(ragdoll.grounded&&ragdoll.rest===0){
    position=findSafePoint({x:-ragdoll.z/k,z:ragdoll.x/k},circuit.nav,0)||position;sync();tumble.rotation.set(0,0,0);ragdoll=null;cooldown=3;pause=.25;movementSpeed=0;
    catchingUp=distanceFromCircuit(position,circuit)>4;
    if(catchingUp){leg=circuit.legs.map((l,i)=>({i,d:Math.hypot(l.path.at(-1).x-position.x,l.path.at(-1).z-position.z)})).sort((a,b)=>a.d-b.d)[0].i;path=[{...position},{...circuit.legs[leg].path.at(-1)}];index=1;}
    pending=true;generation++;worker.postMessage({token:generation,start:position,goal:path.at(-1),nav:routingNav(),style:0,doors:house.getDoorObstacles()});
    audio.play('recover',listenerDistance);animate('idle');mixer.update(.2);
    if(retaliate&&isPlayerDriving()){generation++;pending=false;pause=0;prank.begin();}retaliate=false;
   }
   return;
  }
  const doors=house.roamingDoors();
  for(const d of doors){
   const distance=Math.hypot(root.position.x-d.position[0],root.position.z-d.position[2]);
   if(distance<1.35&&d.target<.5){house.setDoorTarget(d.id,1);owned.add(d.id);}
   if(owned.has(d.id)&&distance>1.9&&(!viewer||Math.hypot(viewer.x-d.position[0],viewer.z-d.position[2])>1.9)){house.setDoorTarget(d.id,0);owned.delete(d.id);}
  }
  if(pause>0||pending){pause=Math.max(0,pause-dt);movementSpeed=0;animate('idle');mixer.update(dt);return;}
  let target=path[index];if(!target){leg=(leg+1)%circuit.legs.length;path=circuit.legs[leg].path;index=1;pause=circuit.legs[leg].pause;target=path[index];if(pause>0){movementSpeed=0;animate('idle');mixer.update(dt);return;}}
  const dx=target.x-position.x,dz=target.z-position.z,distance=Math.hypot(dx,dz);
  const nearDoor=doors.some(d=>Math.hypot(root.position.x-d.position[0],root.position.z-d.position[2])<1.8);
  if(catchingUp&&distanceFromCircuit(position,circuit)<1.5)catchingUp=false;
  const running=(circuit.legs[leg].run||catchingUp)&&!nearDoor;
  const targetSpeed=nearDoor?TOAD_PACE.door:catchingUp?TOAD_PACE.catchUp:running?TOAD_PACE.run:TOAD_PACE.walk;
  movementSpeed=approachSpeed(movementSpeed,targetSpeed,dt);
  const travel=Math.min(distance,movementSpeed/k*dt);
  const next={x:position.x+dx/Math.max(distance,1e-6)*travel,z:position.z+dz/Math.max(distance,1e-6)*travel};
  const obstacles=house.getDoorObstacles().filter(d=>!d.id.includes('lexus')&&!d.id.includes('rx2012'));
  const vehicle=house.vehicle?.bounds();let carBlocked=false;
  if(vehicle)carBlocked=next.z*k>vehicle[0]-.4&&next.z*k<vehicle[1]+.4&&-next.x*k>vehicle[2]-.4&&-next.x*k<vehicle[3]+.4;
  const viewerNear=viewer&&Math.hypot(next.z*k-viewer.x,-next.x*k-viewer.z)<.6;
  // Stop before the leaf's routing margin, so the worker's start remains valid.
  const movementDoors=obstacles.map(d=>({...d,halfThickness:d.halfThickness+.06}));
  if(carBlocked||viewerNear||!segmentClear(position,next,routingNav(),0,movementDoors)){
   movementSpeed=0;animate('idle');blockedTime+=dt;
   // A leaf at its open pose can still project into a route. Replan off-thread.
   if(blockedTime>1.5&&!pending&&!viewerNear&&doors.every(d=>Math.abs(d.progress-d.target)<.01)){
    pending=true;generation++;worker.postMessage({token:generation,start:position,goal:path.at(-1),nav:routingNav(),style:0,doors:obstacles});blockedTime=0;
   }
  }else{
   blockedTime=0;position=next;sync();const angle=Math.atan2(dz,-dx);root.rotation.y+=Math.atan2(Math.sin(angle-root.rotation.y),Math.cos(angle-root.rotation.y))*Math.min(1,dt*9);
   animate(running?'run':'walk');actions[playing].setEffectiveTimeScale(movementSpeed/(running?1.45:.62));if(distance<=travel+.005)index++;
  }
  mixer.update(dt);
 }
 return {update,setPresentation,summonNear,audio,get isDriving(){return prank.driving;},releaseCar(){if(prank.active){prank.cancel();summonNear(house.vehicle.state);}},setEnabled(value){if(!value){prank.cancel();retaliate=false;}enabled=value;audio.setPresent(value);root.visible=!!circuit&&enabled;if(!enabled){animate('idle');generation++;pending=false;}},snapshot:()=>({enabled,carjack:prank.phase,visible:root.visible,muted:audio.muted,position:root.position.toArray(),animation:ragdoll?'ragdoll':playing,leg,index,blockedTime,pending,openedDoors:[...owned]}),root,
  dispose(){prank.cancel();chaseWorker.terminate();audio.dispose();worker.terminate();mixer.stopAllAction();scene.remove(root);}};
}
