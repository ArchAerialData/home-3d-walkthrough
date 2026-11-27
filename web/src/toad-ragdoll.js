/** Small bounded cartoon ragdoll solver: ballistic torso + damped limb joints. */
export function vehicleImpact(point,car){
 if(!car||Math.abs(car.speed)<.7)return null;
 const dx=point.x-car.x,dz=point.z-car.z,c=Math.cos(car.yaw),s=Math.sin(car.yaw);
 const side=dx*c-dz*s,forward=dx*s+dz*c;
 if(Math.abs(side)>1.42||Math.abs(forward)>2.8)return null;
 const sign=Math.sign(car.speed),force=Math.min(10,2+Math.abs(car.speed)*1.1);
 return {vx:s*sign*force+Math.sign(side)*c*1.1,vz:c*sign*force-Math.sign(side)*s*1.1,vy:Math.min(7,3+Math.abs(car.speed)*.5),spin:sign*(3+Math.abs(car.speed)*.45)};
}
export function beginRagdoll(point,impact){return {...point,...impact,age:0,bounces:0,grounded:false,rest:0,roll:0,
 joints:Array.from({length:9},(_,i)=>({angle:0,velocity:(i%2?1:-1)*(2+i*.35)}))};}
export function stepRagdoll(input,delta,clear=()=>true){
 const s={...input,joints:input.joints.map(j=>({...j}))},dt=Math.max(0,Math.min(.05,delta));s.age+=dt;
 if(!s.grounded){
  s.vy-=9.81*dt;const nx=s.x+s.vx*dt,nz=s.z+s.vz*dt;
  if(clear({x:s.x,z:s.z},{x:nx,z:nz})){s.x=nx;s.z=nz;}else{s.vx*=-.35;s.vz*=-.35;}
  s.y+=s.vy*dt;s.roll+=s.spin*dt;
  if(s.y<=0){s.y=0;s.bounces++;s.vy=Math.abs(s.vy)*.3;s.vx*=.5;s.vz*=.5;s.spin*=.5;
   for(const j of s.joints)j.velocity+=s.spin*(j.velocity<0?-1:1);
   if(s.bounces>=3||s.vy<.8){s.grounded=true;s.rest=1.1;}}
 }else{s.rest=Math.max(0,s.rest-dt);s.roll*=Math.exp(-dt*5);}
 for(const [i,j] of s.joints.entries()){
  const target=s.grounded?0:Math.sin(s.age*3+i)*.65;
  j.velocity+=((target-j.angle)*(s.grounded?35:7)-j.velocity*(s.grounded?7:1.4))*dt;j.angle+=j.velocity*dt;
  const limit=i===8?.45:1.3;j.angle=Math.max(-limit,Math.min(limit,j.angle));
 }
 return s;
}
