import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {validateOverlayModel} from './scene.js';
import {createOverlayDoors} from './overlay-doors.js';
import {applyOverlayVisibility} from './overlay-visibility.js';
import {createVehicle,DRIVE_START} from './driving.js';
test('Actual Lexus delivery: four independent outward doors, reversible visibility and driveway bounds',async()=>{
 globalThis.self=globalThis;globalThis.createImageBitmap=async()=>({width:1,height:1,close(){}});globalThis.ProgressEvent=class{};
 const meta=JSON.parse(await readFile(new URL('../public/assets/scene-meta.json',import.meta.url)));
 const variant=meta.presentations.variants.find(v=>v.id==='caillou'),spec=variant.overlays.find(o=>o.asset==='caillou_lexus');
 const bytes=await readFile(new URL('../public/assets/caillou-lexus.glb',import.meta.url));
 const loaded=await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'');
 const verified=validateOverlayModel(loaded.scene,variant,new Set(meta.meshStates.map(m=>m.id)),spec);
 assert.equal(verified.entries.length,106);assert.equal(verified.triangles,510619);assert.ok(bytes.length<13000000);
 const glass=verified.entries.filter(e=>e.object.material.userData.vehicle_surface==='glass');
 assert.equal(glass.length,18);
 for(const {object} of glass){assert.equal(object.material.metalness,0);assert.ok(object.material.transparent);assert.ok(object.material.opacity>=.1&&object.material.opacity<=.2);assert.equal(object.material.transmission||0,0);assert.equal(object.material.map,null);assert.equal(object.userData.overlay_cast_shadow,false);}
 const cabin=verified.entries.filter(e=>e.object.material.userData.vehicle_surface==='cabin');
 assert.ok(cabin.length>=20);
 for(const {object} of cabin){assert.equal(object.material.metalness,0);assert.ok(object.material.roughness>.6);assert.ok(object.material.map);}
 loaded.scene.updateMatrixWorld(true);
 const steering=verified.entries.find(e=>e.object.userData.original_asset_name==='steeringwheel.001').object;
 const steeringCenter=new T.Box3().setFromObject(steering).getCenter(new T.Vector3());
 const forward=new T.Vector3(-1,0,0),left=new T.Vector3(0,1,0).cross(forward);
 const centerline=new T.Vector3(steeringCenter.x,steeringCenter.y,-meta.units.meters_per_foot);
 assert.ok(steeringCenter.clone().sub(centerline).dot(left)>.25,'Steering is physically left when facing the vehicle nose');
 assert.equal(meta.lexusVerification.detail.model_year,2012);
 const overlay={...verified,spec,object:loaded.scene,animations:loaded.animations,variantId:'caillou'},overlays=new Map([['car',overlay]]),doors=new Map();
 const mixers=createOverlayDoors(overlays,doors);assert.equal(doors.size,4);loaded.scene.updateMatrixWorld(true);
 const matrices=()=>new Map(verified.entries.map(e=>[e.id,e.object.matrixWorld.toArray()]));
 const initial=matrices();
 for(const door of doors.values()){
  assert.equal(door.defaultProgress,0);
  const leaf=door.components.find(e=>e.object.userData.door_component==='leaf').object;
  const center=()=>new T.Box3().setFromObject(leaf).getCenter(new T.Vector3());
  const closed=center();door.action.time=door.clip.duration;mixers.forEach(m=>m.update(0));loaded.scene.updateMatrixWorld(true);
  const opened=center();assert.ok(closed.distanceTo(opened)>.3);
  // glTF +Z points toward local car +X, so each side moves outward.
  assert.ok(door.id.includes('left')?opened.z>closed.z+.2:opened.z<closed.z-.2);
  for(const entry of verified.entries)if(entry.object.userData.door_id!==door.id)assert.deepEqual(entry.object.matrixWorld.toArray(),initial.get(entry.id));
  door.action.time=0;mixers.forEach(m=>m.update(0));loaded.scene.updateMatrixWorld(true);
 }
 applyOverlayVisibility(overlays,'caillou','walk');assert.ok(loaded.scene.visible);
 applyOverlayVisibility(overlays,null,'walk');assert.equal(loaded.scene.visible,false);
 const c=variant.additionalColliders.find(c=>c.id==='caillou.lexus');assert.ok(c.bounds[0]>-6&&c.bounds[1]<8&&c.bounds[2]>-57.3&&c.bounds[3]<-27.3);
 assert.equal(variant.overlays.some(o=>o.asset==='caillou_lexus_signals'),false,'No floating lamp overlay');
 const signals=null;
 const beforeRig=matrices(),car=createVehicle(overlay,meta.vehicleRig,signals);loaded.scene.updateMatrixWorld(true);
 for(const e of verified.entries){const before=beforeRig.get(e.id);assert.ok(e.object.matrixWorld.toArray().every((v,i)=>Math.abs(v-before[i])<1e-5),'Wheel binding preserves initial geometry');}
 assert.equal(meta.vehicleRig.wheels.length,4);
 for(const wheel of meta.vehicleRig.wheels)assert.equal(wheel.front,wheel.center[0]<DRIVE_START.x);
 const bumper=verified.entries.find(e=>e.object.userData.original_asset_name==='bumper_f.001').object;
 assert.ok(new T.Box3().setFromObject(bumper).getCenter(new T.Vector3()).x<DRIVE_START.x,'Forward points toward actual front bumper');
 car.step({throttle:1},.1);assert.ok(car.state.x<DRIVE_START.x);car.reset();loaded.scene.updateMatrixWorld(true);
 for(const e of verified.entries){const before=beforeRig.get(e.id);assert.ok(e.object.matrixWorld.toArray().every((v,i)=>Math.abs(v-before[i])<1e-5),'Reset restores authored car pose');}
 const fitted=meta.vehicleRig.signalBindings.map(b=>({...b,object:verified.entries.find(e=>e.id===b.id).object}));
 assert.equal(fitted.length,3);
 car.step({brake:true},.1);for(const e of fitted)assert.equal(e.object.material.emissiveIntensity,e.role==='brake'?1.4:0);
 car.step({throttle:-1},.1);for(const e of fitted)assert.equal(e.object.material.emissiveIntensity,e.role==='reverse'?1.2:0);
 car.halt();for(const e of fitted)assert.equal(e.object.material.emissiveIntensity,0);
 car.reset();const camera=new T.PerspectiveCamera();car.setView('driver');car.camera(camera,true);
 assert.ok(camera.position.distanceTo(new T.Vector3(...meta.vehicleRig.driverEye))<1e-5);assert.equal(camera.fov,78);
 const direction=camera.getWorldDirection(new T.Vector3());assert.ok(direction.x<-.99);
 car.look(100,20);car.camera(camera);assert.ok(camera.getWorldDirection(new T.Vector3()).distanceTo(direction)>.1);
 car.setView('chase');car.camera(camera,true);assert.ok(camera.position.distanceTo(new T.Vector3(DRIVE_START.x,0,DRIVE_START.z))>7);
});
