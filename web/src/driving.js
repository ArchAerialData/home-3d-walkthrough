import * as T from 'three';

// Meters, glTF East/Up/South. The paved footprint is the authored context roads.
export const DRIVE_START={x:-12.89304,z:-.3048,yaw:-Math.PI/2,speed:0,steer:0,roll:0};
export const DRIVE_AREAS=[[-20.1,-8.32,-2.4384,1.8288],[-26.85,-19.85,-33,17],[-19.9,36,13.2,20.15]];
export const DEFAULT_WORLD={bounds:[-44,53,-56,44],obstacles:[[-.3,10.2,-14,.3],[21.7,29.7,-28,10]]};
export function drivingWorld(metadata){
  const k=metadata.units.meters_per_foot,convert=b=>[b[2]*k,b[3]*k,-b[1]*k,-b[0]*k];
  const obstacles=metadata.navigation.colliders.filter(c=>c.style_mask&1).map(c=>convert(c.bounds));
  obstacles.push(...metadata.presentations.variants.find(v=>v.id==='caillou').additionalColliders.filter(c=>c.id!=='caillou.lexus').map(c=>convert(c.bounds)));
  obstacles.push([21.7,29.7,-28,10]);
  for(const [x,n,r]of [[-14,10,.3],[-15,20,.3],[-10,29,.3],[20.5,-6,.3],[30,12,.3],[31,3,.3],[15,-8,.3],[-19.2,7,.1],[8,-12.5,.1],[19,2,.06],[19,8,.06],[19,14,.06],[10.3,2,.06],[10.3,14,.06]])obstacles.push([x-r,x+r,-n-r,-n+r]);
  return {bounds:metadata.contextVerification?.worldBounds||DEFAULT_WORLD.bounds,obstacles};
}
export function vehiclePoint(s,side,forward){return {x:s.x+Math.cos(s.yaw)*side+Math.sin(s.yaw)*forward,z:s.z-Math.sin(s.yaw)*side+Math.cos(s.yaw)*forward};}
export function canDrive(s,world=DEFAULT_WORLD){
  const corners=[[-1.04,-2.44],[-1.04,2.44],[1.04,-2.44],[1.04,2.44]].map(([a,b])=>vehiclePoint(s,a,b));
  const [bx0,bx1,bz0,bz1]=world.bounds;
  if(corners.some(p=>p.x<bx0||p.x>bx1||p.z<bz0||p.z>bz1))return false;
  // Separating-axis test for car OBB against thin fences/walls and tree trunks.
  for(const [x0,x1,z0,z1]of world.obstacles){
    const axes=[[1,0],[0,1],[Math.cos(s.yaw),-Math.sin(s.yaw)],[Math.sin(s.yaw),Math.cos(s.yaw)]];
    const box=[{x:x0,z:z0},{x:x1,z:z0},{x:x0,z:z1},{x:x1,z:z1}];
    if(axes.every(([x,z])=>{const a=corners.map(p=>p.x*x+p.z*z),b=box.map(p=>p.x*x+p.z*z);return Math.max(...a)>Math.min(...b)&&Math.max(...b)>Math.min(...a);}))return false;
  }return true;
}
export function stepDriving(state,input,dt,world=DEFAULT_WORLD){
  let s={...state},hit=false;const steps=Math.max(1,Math.ceil(Math.min(.1,Math.max(0,dt))*120)),h=Math.min(.1,Math.max(0,dt))/steps;
  for(let i=0;i<steps;i++){
    const target=Math.max(-1,Math.min(1,input.steer||0))*.65;
    s.steer+=Math.max(-h*2,Math.min(h*2,target-s.steer));
    const throttle=Math.max(-1,Math.min(1,input.throttle||0));
    if(input.brake||!throttle){const drag=(input.brake?9:1.3)*h;s.speed=Math.sign(s.speed)*Math.max(0,Math.abs(s.speed)-drag);}
    else s.speed=Math.max(-3,Math.min(8,s.speed+throttle*2.8*h));
    const candidate={...s,yaw:s.yaw+s.speed/2.8*Math.tan(s.steer)*h};
    candidate.x+=Math.sin(candidate.yaw)*s.speed*h;candidate.z+=Math.cos(candidate.yaw)*s.speed*h;
    if(canDrive(candidate,world)){candidate.roll+=s.speed*h/.36;s=candidate;}else{
      // Slide along an obstacle instead of locking both axes on first contact.
      const slideX={...candidate,z:s.z},slideZ={...candidate,x:s.x};
      const slide=[slideX,slideZ].find(p=>Math.hypot(p.x-s.x,p.z-s.z)>1e-7&&canDrive(p,world));
      if(slide){slide.roll+=Math.hypot(slide.x-s.x,slide.z-s.z)*Math.sign(s.speed)/.36;s=slide;s.speed*=.98;}else s.speed=0;
      hit=true;
    }
  }return {...s,hit,braking:!!input.brake||((input.throttle||0)*state.speed<-.05),reversing:s.speed<-.05||((input.throttle||0)<0&&s.speed<=.05)};
}
export function vehicleBounds(s){const p=[[-1.1,-2.46],[-1.1,2.46],[1.1,-2.46],[1.1,2.46]].map(([a,b])=>vehiclePoint(s,a,b));return [Math.min(...p.map(p=>p.x)),Math.max(...p.map(p=>p.x)),Math.min(...p.map(p=>p.z)),Math.max(...p.map(p=>p.z))];}
export function curbHeight(s){
  let height=0;for(const side of [-.81,.81])for(const forward of [-1.4,1.4]){
    const p=vehiclePoint(s,side,forward),distances=[];
    if(p.z>=-33&&p.z<=17){distances.push(Math.abs(p.x+27));if(p.z< -2.4384||p.z>1.8288)distances.push(Math.abs(p.x+19.83));}
    if(p.x>=-19.5&&p.x<=35.5)distances.push(Math.abs(p.z-13.12),Math.abs(p.z-20.28));
    height+=Math.max(0,.11*(1-Math.min(...distances)/.24))/4;
  }return height;
}

export function createVehicle(overlay,rig,signals=null,world=DEFAULT_WORLD){
  const root=overlay.object,origin=new T.Vector3(DRIVE_START.x,0,DRIVE_START.z),wheels=[];
  root.updateMatrixWorld(true);
  for(const record of rig.wheels){
    const steer=new T.Group(),spin=new T.Group();steer.position.fromArray(record.center);root.add(steer);steer.add(spin);
    for(const id of record.ids){const object=overlay.entries.find(e=>e.id===id)?.object;if(!object)throw new Error('Missing authored wheel '+id);spin.attach(object);}
    wheels.push({steer,spin,front:record.front});
  }
  const brakeMaterials=new Set(),reverseMaterials=new Set();
  for(const binding of rig.signalBindings||[]){
    const object=overlay.entries.find(e=>e.id===binding.id)?.object;
    if(!object)throw new Error('Missing fitted signal '+binding.id);
    object.material=object.material.clone();
    // Preserve the original lens texture and geometry. Only light its fitted surface.
    object.material.emissiveMap=object.material.map;
    (binding.role==='reverse'?reverseMaterials:brakeMaterials).add(object.material);
  }
  let state={...DRIVE_START},view='chase',lookYaw=0,lookPitch=0;
  function signalLights(){for(const m of brakeMaterials){m.emissive.set(0xff0802);m.emissiveIntensity=state.braking?1.4:0;}for(const m of reverseMaterials){m.emissive.set(0xfff4dc);m.emissiveIntensity=state.reversing?1.2:0;}}
  function apply(next){state=next;const angle=next.yaw-DRIVE_START.yaw;root.rotation.y=angle;
    root.position.copy(origin).applyAxisAngle(new T.Vector3(0,1,0),angle).negate().add(new T.Vector3(next.x,0,next.z));
    root.position.y=curbHeight(next);
    for(const w of wheels){w.steer.rotation.y=w.front?next.steer:0;w.spin.rotation.z=next.roll;}
    root.updateMatrixWorld(true);
    signalLights();
  }
  return {get state(){return {...state,view};},step(input,dt){apply(stepDriving(state,input,dt,world));return state;},halt(){apply({...state,speed:0,braking:false,reversing:false});},reset(){apply({...DRIVE_START});},
    setView(value){view=value==='driver'?'driver':'chase';lookYaw=lookPitch=0;return view;},look(dx,dy){lookYaw=T.MathUtils.clamp(lookYaw-dx*.004,-1.3,1.3);lookPitch=T.MathUtils.clamp(lookPitch-dy*.003,-.5,.5);},
    setMoving(moving){for(const e of overlay.entries)e.object.castShadow=!moving&&e.object.userData.overlay_cast_shadow!==false;},
    camera(camera,snap=false){
      camera.near=view==='driver'?.025:.12;camera.fov=view==='driver'?78:60;camera.updateProjectionMatrix();
      if(view==='driver'){
        const eye=new T.Vector3(...rig.driverEye).applyMatrix4(root.matrixWorld);camera.position.copy(eye);
        const a=state.yaw+lookYaw;camera.lookAt(eye.clone().add(new T.Vector3(Math.sin(a)*Math.cos(lookPitch),Math.sin(lookPitch),Math.cos(a)*Math.cos(lookPitch))));
      }else{const behind=vehiclePoint(state,0,-7.4),target=new T.Vector3(state.x,1.1,state.z);const desired=new T.Vector3(behind.x,3.5,behind.z);camera.position.lerp(desired,snap?1:.15);camera.lookAt(target);}
    },
    hit(raycaster){return root.visible&&raycaster.intersectObjects(overlay.entries.map(e=>e.object),false)[0];},bounds:()=>vehicleBounds(state)};
}
