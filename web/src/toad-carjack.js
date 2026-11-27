import {vehiclePoint} from './driving.js';
import {segmentClear} from './navigation.js';

export const CARJACK={sprint:10,rideSeconds:5,rideDistance:10,doorSeconds:.45};
const door='door.rx2012_left.1';
/** A short, cancellable prank; the normal vehicle solver still owns collisions. */
export function createCarjack({house,getNav,k,isPlayerDriving,eject,onFinish,onNotice,routeWorker}){
 let phase='idle',age=0,doorTime=0,rideStart=null,route=[],requestAge=1,token=0,waiting=false;
 const html=p=>({x:-p.z/k,z:p.x/k});
 routeWorker.onmessage=({data})=>{if(data.token!==token)return;waiting=false;route=data.path?.slice(1)||[];};
 function cancel(){if(phase==='ride'||phase==='exit'){house.vehicle.halt();house.vehicle.setMoving(false);}house.setDoorTarget(door,0);phase='idle';age=0;token++;waiting=false;route=[];}
 function begin(){cancel();phase='chase';onNotice?.('Toad is coming for your car!');}
 function update(dt,p){
  if(phase==='idle')return null;
  age+=dt;const car=house.vehicle.state,nav=getNav();
  if(phase==='chase'){
   if(!isPlayerDriving()||age>20){cancel();onFinish();return null;}
   const goal=vehiclePoint(car,1.8,.15),distance=Math.hypot(goal.x-p.x,goal.z-p.z);
   if(distance<.55&&Math.abs(car.speed)<1.2){
    house.setDoorTarget(door,1);doorTime+=dt;
    if(doorTime>=CARJACK.doorSeconds&&eject()){
     phase='ride';age=0;rideStart={x:car.x,z:car.z};house.setDoorTarget(door,0);house.vehicle.setMoving(true);onNotice?.('Toad took the Lexus! He’ll park nearby in a moment.');
    }
    return {position:p,animation:'idle'};
   }
   doorTime=0;house.setDoorTarget(door,0);requestAge+=dt;
   const doors=house.getDoorObstacles().filter(d=>!d.id.includes('rx2012')&&!d.id.includes('lexus'));
   const corners=[[-1.1,-2.46],[-1.1,2.46],[1.1,2.46],[1.1,-2.46]].map(([a,b])=>html(vehiclePoint(car,a,b)));
   for(let i=0;i<4;i++){const a=corners[i],b=corners[(i+1)%4];doors.push({id:'moving-car-'+i,a:[a.x,a.z],b:[b.x,b.z],halfThickness:0});}
   let target=goal;
   if(!segmentClear(html(p),html(goal),nav,0,doors)){
    if(!waiting&&requestAge>.4){waiting=true;requestAge=0;routeWorker.postMessage({token:++token,start:html(p),goal:html(goal),nav,style:0,doors});}
    while(route.length&&Math.hypot(route[0].z*k-p.x,-route[0].x*k-p.z)<.25)route.shift();
    if(!route.length)return {position:p,animation:'idle'};
    target={x:route[0].z*k,z:-route[0].x*k};
   }
   const d=Math.hypot(target.x-p.x,target.z-p.z),step=Math.min(d,CARJACK.sprint*dt);
   const next={x:p.x+(target.x-p.x)/Math.max(d,1e-6)*step,y:0,z:p.z+(target.z-p.z)/Math.max(d,1e-6)*step};
   if(!segmentClear(html(p),html(next),nav,0,doors))return {position:p,animation:'idle'};
   return {position:next,animation:'run',yaw:Math.atan2(target.x-p.x,target.z-p.z)};
  }
  if(phase==='ride'){
   const traveled=Math.hypot(car.x-rideStart.x,car.z-rideStart.z);
   if(age>=CARJACK.rideSeconds||traveled>=CARJACK.rideDistance||(age>.8&&car.hit)){
    house.vehicle.halt();house.vehicle.setMoving(false);phase='exit';age=0;house.setDoorTarget(door,1);
   }else house.vehicle.step({throttle:car.speed<2.8?1:0,steer:0},dt);
  }
  const seat=vehiclePoint(house.vehicle.state,.43,.25);
  if(phase==='exit'&&age>=CARJACK.doorSeconds){cancel();onFinish();return null;}
  return {position:{...seat,y:.52},animation:'idle',yaw:house.vehicle.state.yaw,seated:true};
 }
 return {begin,cancel,update,get active(){return phase!=='idle';},get driving(){return phase==='ride'||phase==='exit';},get phase(){return phase;}};
}
