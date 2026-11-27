import {createCaptainToad} from './captain-toad.js';
import * as THREE from 'three';
import { loadScene, resolvePresentation, initialPresentation, presentationShareUrl } from './scene.js';
import { createControls } from './controls.js';
import { selectRenderQuality } from './render-quality.js';
import { vehiclePoint } from './driving.js';
import './style.css';

const $ = selector => document.querySelector(selector);
const canvas = $('#viewer');
const menu = $('#viewer-menu');
const touch = matchMedia('(pointer: coarse)').matches;
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
const camera = new THREE.PerspectiveCamera(70, innerWidth / innerHeight, 0.025, 150);
const scene = new THREE.Scene();
const raycaster = new THREE.Raycaster();
let captainToad;
let renderer, house, controls, activeDoor, frameId, previousTime = 0, lastDoorProbe = 0, hintTimer, toastTimer;
let currentStyle = 0;
let driverLookPointer=null;
let inputKind=touch?'touch':'keyboard';document.body.dataset.input=inputKind;
let driveCollapsed=touch;
let driving=false;const driveKeys=new Set(),drivePointers=new Map();
let currentVariant = null;
let inspectionCamera = null;
let renderQuality = null;
const allowInspection = new URLSearchParams(location.search).get('qa') === '1'
  && ['127.0.0.1', 'localhost', '[::1]'].includes(location.hostname);
const stillReview=allowInspection&&new URLSearchParams(location.search).get('still')==='1';
const qa = window.__viewer = { ready: false, error: null };
document.body.dataset.mode = 'walk';

function toast(message) {
  $('#toast').textContent = message;
  $('#toast').classList.add('visible');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $('#toast').classList.remove('visible'), 2800);
}
function showHint() {
  $('#hint').textContent = controls?.mode === 'orbit'
    ? (touch ? 'Drag to rotate · Pinch to zoom' : 'Drag to rotate · Scroll to zoom · Right-drag to pan')
    : (touch ? 'Thumb control to move · Drag to look · Tap doors' : 'Drag to look · WASD to walk · Click doors');
  $('#hint').classList.remove('dismissed');
  clearTimeout(hintTimer);
  hintTimer = setTimeout(() => $('#hint').classList.add('dismissed'), 8000);
}
function showMenu(focusRoom = false) {
  if(driving){clearDriveInput();house.vehicle.halt();}
  if (!menu.open) menu.showModal();
  $('#menu-toggle').setAttribute('aria-expanded', 'true');
  if (focusRoom) $('#room-select').focus();
}
function hideMenu() { menu.close(); }
menu.addEventListener('close', () => $('#menu-toggle').setAttribute('aria-expanded', 'false'));
menu.addEventListener('click', event => {
  const rect = menu.getBoundingClientRect();
  if (event.target === menu && (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom)) hideMenu();
});
$('#menu-toggle').addEventListener('click', () => showMenu());
$('#room-button').addEventListener('click', () => showMenu(true));
$('#menu-close').addEventListener('click', hideMenu);
$('#retry').addEventListener('click', () => location.reload());
$('#help-toggle').addEventListener('click', () => {
  const visible = $('#help-content').hidden;
  $('#help-content').hidden = !visible;
  $('#help-toggle').setAttribute('aria-expanded', String(visible));
});
$('#fullscreen').addEventListener('click', async () => {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await $('#app').requestFullscreen();
    hideMenu();
  } catch { toast('Full screen is unavailable in this browser.'); }
});
if (!document.fullscreenEnabled) $('#fullscreen').hidden = true;
$('#share-link').addEventListener('click', async () => {
  try { await navigator.clipboard.writeText(shareUrl()); toast('Link copied with this room and layout.'); }
  catch { toast('Copy the address from your browser to share this home.'); }
});
function shareUrl(){
  const url=new URL(location.href);url.searchParams.set('time',$('#time-select').value);
  return presentationShareUrl(url.href,{value:currentVariant?.id??String(currentStyle),
    roomId:controls.currentRoom?.id??controls.currentRoom,mode:controls.mode,
    atDefaultPose:!!currentVariant&&controls.matchesWalkPose(currentVariant.defaultWalkPose)});
}
$('#time-select').addEventListener('change',()=>{house?.setTimeOfDay($('#time-select').value);});

function setMode(mode) {
  if(driving&&!exitCar())return;
  clearInspectionCamera();
  clearDoorFocus();
  controls.setMode(mode);
}
function clearDoorFocus() { activeDoor = null; lastDoorProbe = 0; $('#door-action').hidden = true; }
function updateMode(mode) {
  clearDoorFocus();
  house?.setMode(mode);
  document.body.dataset.mode = mode;
  $('#mode-walk').setAttribute('aria-pressed', String(mode === 'walk'));
  $('#mode-orbit').setAttribute('aria-pressed', String(mode === 'orbit'));
  if (mode === 'orbit') $('#room-name').textContent = 'Whole home';
  showHint();
}
function updateRoom(room) {
  const id = typeof room === 'string' ? room : room?.id;
  const label = typeof room === 'string' ? room.replaceAll('_', ' ') : room?.label;
  if (controls?.mode !== 'orbit' && label) $('#room-name').textContent = label;
  if (id) $('#room-select').value = id;
}
function setRoom(id) {
  clearInspectionCamera();
  clearDoorFocus();
  if (!controls.goToRoom(id)) { toast('That room is currently blocked. Open its door and try again.'); return false; }
  hideMenu();
  showHint();
  return true;
}
async function setStyle(value) {
  if(driving){clearDriveInput();house.vehicle.halt();}
  clearInspectionCamera();
  clearDoorFocus();
  const resolved=resolvePresentation(house.metadata,value);
  $('#style-select').disabled=true;
  try {await house.setStyle(resolved.value);}finally{$('#style-select').disabled=house.metadata.presentations?.singleDisplay===true;}
  currentStyle=resolved.style;currentVariant=resolved.variant;
  controls.setPresentation(currentVariant,currentStyle);
  captainToad?.setPresentation(currentVariant);
  if(house.vehicle)controls.setVehicleBounds(house.vehicle.bounds());
  if(driving){controls.setSuspended(true);house.vehicle.camera(camera,true);}
  $('#style-select').value = resolved.value;
  $('#style-caption').textContent = currentVariant?.caption??house.metadata.styles[currentStyle].caption;
}
function reset() {
  clearInspectionCamera();
  clearDoorFocus();
  house.resetDoors?.();
  if(currentVariant?.defaultWalkPose){
    if(!controls.setWalkPose(currentVariant.defaultWalkPose))throw new Error('Default presentation camera intersects a collision.');
  }else controls.reset();
  house.setMode(controls.mode);
  hideMenu();
  showHint();
}
function toggleDoor(hit) {
  return house.toggleDoor(hit);
}
function onTap({ clientX, clientY }) {
  if(driving)return;
  const rect = canvas.getBoundingClientRect();
  raycaster.setFromCamera(new THREE.Vector2((clientX - rect.left) / rect.width * 2 - 1, -(clientY - rect.top) / rect.height * 2 + 1), camera);
  const hit = house.raycastDoor(raycaster);
  if (hit) toggleDoor(hit);
  else if(house.vehicle?.hit(raycaster)?.distance<5)enterCar();
}
function clearDriveInput(){driveKeys.clear();drivePointers.clear();driverLookPointer=null;syncDrivePressed();}
function syncDrivePressed(){const held=new Set([...driveKeys].map(k=>driveMap[k]).concat([...drivePointers.values()]));for(const b of document.querySelectorAll('[data-drive]'))b.classList.toggle('held',held.has(b.dataset.drive));}
function updateDriveGuide(){
 const fpv=house?.vehicle?.state.view==='driver';
 $('#drive-view-label').textContent=fpv?'Chase view':'First-person view';
 $('#drive-view-name').textContent=fpv?'Driver seat - First person':'Chase camera';
 $('#center-look').hidden=!fpv;
 $('#drive-guide-text').textContent=inputKind==='touch'
 ? (fpv?'Drag the view to look. Tap Center view to face forward. Hold steering + a pedal together.':'Hold steering + a pedal together. Tap First-person view to sit inside.')
 : (fpv?'Drag mouse to look / R centers view / C changes camera / E parks & exits':'WASD or arrows drive / Space brakes / C first person / E parks & exits');
}
function updateCarPrompt(){const car=house?.vehicle?.state;$('#enter-car').hidden=driving||captainToad?.isDriving||menu.open||controls?.mode!=='walk'||!car||Math.hypot(camera.position.x-car.x,camera.position.z-car.z)>4;}
addEventListener('pointerdown',e=>{inputKind=e.pointerType==='touch'?'touch':'keyboard';document.body.dataset.input=inputKind;updateDriveGuide();},{capture:true});
function centerDriverLook(){if(!driving||house.vehicle.state.view!=='driver')return;house.vehicle.setView('driver');house.vehicle.camera(camera,true);if(stillReview)house.render(camera);}
$('#center-look').addEventListener('click',centerDriverLook);
function updateDriveCollapse(){
 $('#drive-controls').dataset.collapsed=String(driveCollapsed);
 $('#drive-collapse').textContent=driveCollapsed?'Controls':'Hide controls';
 $('#drive-collapse').setAttribute('aria-expanded',String(!driveCollapsed));
}
$('#drive-collapse').addEventListener('click',()=>{clearDriveInput();house.vehicle.halt();driveCollapsed=!driveCollapsed;updateDriveCollapse();});
function driveUI(){
  updateDriveCollapse();
  document.body.dataset.driving=String(driving);$('#drive-controls').hidden=!driving;
  $('#joystick').hidden=driving||controls.mode!=='walk';
  for(const id of ['room-select','reset-view','drive-menu'])$('#'+id).disabled=driving;
  updateDriveGuide();updateCarPrompt();
  $('#hint').textContent=driving?'WASD / arrows · Space brake · C camera · E exit · Drag to look in Driver view':$('#hint').textContent;
  if(driving){$('#hint').classList.remove('dismissed');clearTimeout(hintTimer);$('#room-name').textContent='Driving · Lexus RX350';}
  else showHint();
}
function enterCar(){
  if(driving||!house?.vehicle)return;
  captainToad?.releaseCar();
  hideMenu();clearInspectionCamera();controls.setMode('walk');controls.setSuspended(true);clearDoorFocus();clearDriveInput();
  for(const d of house.metadata.lexusVerification.doors)house.setDoorProgress(d.id,0);
  driving=true;house.vehicle.halt();house.vehicle.setMoving(true);renderer.shadowMap.needsUpdate=true;
  camera.fov=60;camera.updateProjectionMatrix();house.vehicle.camera(camera,true);driveUI();
  if(stillReview)house.render(camera);
}
function exitCar(){
  if(!driving)return true;
  clearDriveInput();house.vehicle.halt();controls.setVehicleBounds(house.vehicle.bounds());
  const s=house.vehicle.state,k=house.metadata.units.meters_per_foot;
  for(const [side,forward]of [[2.2,0],[-2.2,0],[0,-3.5],[0,3.5],[3,0],[-3,0]]){
    const p=vehiclePoint(s,side,forward),yaw=Math.atan2(p.x-s.x,p.z-s.z)-Math.PI/2;
    if(!controls.resumeWalkNear({frame:'html_feet',eye:[-p.z/k,5.4,p.x/k],yaw,pitch:0,fov:72}))continue;
    driving=false;controls.setSuspended(false);house.vehicle.setMoving(false);renderer.shadowMap.needsUpdate=true;driveUI();if(stillReview)house.render(camera);return true;
  }
  toast('No clear exit here. Move onto open road or grass and try again.');return false;
}
$('#drive-menu').addEventListener('click',enterCar);$('#enter-car').addEventListener('click',enterCar);
$('#exit-car').addEventListener('click',exitCar);
function toggleDriveView(){if(!driving)return;const view=house.vehicle.setView(house.vehicle.state.view==='driver'?'chase':'driver');updateDriveGuide();house.vehicle.camera(camera,true);if(stillReview)house.render(camera);}
$('#drive-view').addEventListener('click',toggleDriveView);
canvas.addEventListener('pointerdown',e=>{if(!driving||house.vehicle.state.view!=='driver'||menu.open)return;driverLookPointer={id:e.pointerId,x:e.clientX,y:e.clientY};canvas.setPointerCapture(e.pointerId);});
canvas.addEventListener('pointermove',e=>{if(!driving||menu.open||driverLookPointer?.id!==e.pointerId)return;house.vehicle.look(e.clientX-driverLookPointer.x,e.clientY-driverLookPointer.y);driverLookPointer={id:e.pointerId,x:e.clientX,y:e.clientY};});
for(const type of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(type,()=>{driverLookPointer=null;});
$('#reset-car').addEventListener('click',()=>{captainToad?.releaseCar();clearDriveInput();house.vehicle.reset();house.vehicle.camera(camera,true);toast('Car returned to the driveway.');});
const driveMap={KeyW:'forward',ArrowUp:'forward',KeyS:'reverse',ArrowDown:'reverse',KeyA:'left',ArrowLeft:'left',KeyD:'right',ArrowRight:'right',Space:'brake'};
addEventListener('keydown',e=>{
  if(e.target.closest?.('input,select,textarea')||menu.open)return;
  inputKind='keyboard';document.body.dataset.input=inputKind;updateDriveGuide();
  if(e.code==='KeyR'&&!e.repeat&&driving){e.preventDefault();centerDriverLook();}
  if(e.code==='KeyE'&&!e.repeat){e.preventDefault();updateCarPrompt();if(driving)exitCar();else if(!$('#enter-car').hidden)enterCar();}
  if(e.code==='KeyC'&&!e.repeat&&driving)toggleDriveView();
  if(driving&&driveMap[e.code]){e.preventDefault();driveKeys.add(e.code);syncDrivePressed();}
});
addEventListener('keyup',e=>{driveKeys.delete(e.code);syncDrivePressed();});
for(const button of document.querySelectorAll('[data-drive]')){
  button.addEventListener('pointerdown',e=>{if(!driving)return;e.preventDefault();button.setPointerCapture(e.pointerId);drivePointers.set(e.pointerId,button.dataset.drive);syncDrivePressed();});
  for(const type of ['pointerup','pointercancel','lostpointercapture'])button.addEventListener(type,e=>{drivePointers.delete(e.pointerId);syncDrivePressed();});
}
for(const type of ['blur','pagehide'])addEventListener(type,()=>{clearDriveInput();if(driving)house.vehicle.halt();});
document.addEventListener('visibilitychange',()=>{clearDriveInput();if(driving)house.vehicle.halt();});
function resize() {
  const width = stillReview?720:canvas.clientWidth, height = stillReview?480:canvas.clientHeight;
  camera.aspect = width / height;
  controls?.resize();
  if(driving)camera.fov=house.vehicle.state.view==='driver'?78:60;
  camera.updateProjectionMatrix();
  if(renderer){
    renderQuality=selectRenderQuality({width,height,devicePixelRatio,touch,maxTextureSize:renderer.capabilities.maxTextureSize});
    renderer.setPixelRatio(stillReview?1:renderQuality.pixelRatio);
  }
  renderer?.setSize(width, height, false);
  house?.resize(width, height);
}
function setInspectionCamera({position,target,fov=45}) {
  if(!allowInspection)throw new Error('Inspection cameras require local QA mode.');
  const vector=value=>Array.isArray(value)&&value.length===3&&value.every(Number.isFinite);
  if(!vector(position)||!vector(target)||!Number.isFinite(fov)||fov<10||fov>90
    ||new THREE.Vector3().fromArray(position).distanceTo(new THREE.Vector3().fromArray(target))<.001)throw new Error('Invalid inspection camera.');
  inspectionCamera??={position:camera.position.clone(),quaternion:camera.quaternion.clone(),fov:camera.fov};
  controls.cancelInput();clearDoorFocus();camera.position.fromArray(position);camera.lookAt(new THREE.Vector3().fromArray(target));
  camera.fov=fov;camera.updateProjectionMatrix();house.render(camera);return true;
}
function clearInspectionCamera() {
  if(!inspectionCamera)return false;
  camera.position.copy(inspectionCamera.position);camera.quaternion.copy(inspectionCamera.quaternion);camera.fov=inspectionCamera.fov;
  camera.updateProjectionMatrix();inspectionCamera=null;controls?.cancelInput();return true;
}
function frame(time) {
  if(!stillReview)frameId = requestAnimationFrame(frame);
  const dt = Math.min((time - previousTime) / 1000 || 0, 0.05);
  previousTime = time;
  if (document.hidden) return;
  if (!menu.open && !inspectionCamera){
    if(driving){
      const held=new Set([...driveKeys].map(k=>driveMap[k]).concat([...drivePointers.values()]));
      const s=house.vehicle.step({throttle:Number(held.has('forward'))-Number(held.has('reverse')),steer:Number(held.has('left'))-Number(held.has('right')),brake:held.has('brake')},dt);
      house.vehicle.camera(camera);$('#drive-speed').textContent=`${Math.round(Math.abs(s.speed)*2.237)} mph${s.speed<0?' · Reverse':''}${s.hit?' · Obstacle':''}`;
    }else controls.update(dt);
  }
  house.update(dt);
  if(!menu.open)captainToad?.update(dt,camera.position);if(house.vehicle)controls.setVehicleBounds(house.vehicle.bounds());
  house.render(camera);
  if (!driving && controls.mode === 'walk' && !menu.open && !inspectionCamera && time - lastDoorProbe > 160) {
    lastDoorProbe = time;
    raycaster.setFromCamera(new THREE.Vector2(0, 0), camera);
    activeDoor = house.raycastDoor(raycaster);
  } else if (controls.mode !== 'walk' || menu.open || inspectionCamera) activeDoor = null;
  $('#door-action').hidden = !activeDoor;
  if(driving){activeDoor=null;$('#door-action').hidden=true;}
  updateCarPrompt();
  if(!$('#enter-car').hidden)$('#door-action').hidden=true;
  if (activeDoor) $('#door-action').textContent = activeDoor.open ? 'Close door' : 'Open door';
}
$('#door-action').addEventListener('click', () => { if (activeDoor) toggleDoor(activeDoor); });
$('#mode-walk').addEventListener('click', () => setMode('walk'));
$('#mode-orbit').addEventListener('click', () => setMode('orbit'));
$('#room-select').addEventListener('change', event => setRoom(event.target.value));
$('#style-select').addEventListener('change', async event => { try{await setStyle(event.target.value);hideMenu();}catch(error){toast('Could not load this version. Please try again.');console.error(error);} });
$('#reset-view').addEventListener('click', reset);
addEventListener('resize', resize);
canvas.addEventListener('webglcontextlost', event => {
  event.preventDefault();
  cancelAnimationFrame(frameId);
  $('#interface').hidden = true;
  $('#loading').hidden = false;
  $('#loading').classList.remove('finished');
  $('#loading-label').textContent = 'The graphics session was interrupted. Reload to continue exploring.';
  $('#retry').hidden = false;
});

async function start() {
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, powerPreference: 'high-performance' });
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    resize();
    house = await loadScene({ renderer, scene, assetBase: '/assets/', onProgress: value => {
      const fraction = typeof value === 'number' ? value : value?.fraction ?? (value?.loaded / value?.total);
      if (Number.isFinite(fraction)) {
        $('#loading-progress').style.width = `${Math.min(98, fraction * 100)}%`;
        $('#loading-label').textContent = fraction < 0.98 ? `Loading your home · ${Math.round(fraction * 100)}%` : 'Setting the light';
      }
    }});
    const metadata = house.metadata;
    const time=new URLSearchParams(location.search).get('time')==='day'?'day':'night';
    $('#time-select').value=time;house.setTimeOfDay(time);
    for (const room of metadata.rooms ?? []) $('#room-select').add(new Option(room.label ?? room.name ?? room.id, room.id));
    const singleDisplay=metadata.presentations?.singleDisplay===true;
    for(const variant of metadata.presentations?.variants||[])if(!singleDisplay||variant.id===metadata.presentations.default)$('#style-select').add(new Option(variant.label,variant.id));
    if(!singleDisplay&&!metadata.presentations?.hideOriginalStyles)for (const [index, style] of (metadata.styles ?? []).entries()) $('#style-select').add(new Option(style.label ?? style.name ?? style.id, String(index)));
    $('#layout-controls').hidden=singleDisplay;$('#style-select').disabled=singleDisplay;
    controls = createControls({ camera, canvas, joystick: $('#joystick'), knob: $('#joystick-knob'), metadata, reducedMotion, onModeChange: updateMode, onRoomChange: updateRoom, onTap, getDoorObstacles: () => house.getDoorObstacles?.() ?? [] });
    const initial=initialPresentation(metadata,location.search);
    await setStyle(initial.value);
    if(initial.pose){if(!controls.setWalkPose(initial.pose))throw new Error('Default presentation camera intersects a collision.');}
    else controls.goToRoom(initial.roomId, { immediate: true });
    setMode(initial.mode);
    captainToad=await createCaptainToad({scene,metadata,house,isPlayerDriving:()=>driving,onCarjack:()=>exitCar(),onNotice:toast});captainToad?.setPresentation(currentVariant);
    try{if(localStorage.getItem('captain-toad-banished')==='true'){captainToad?.setEnabled(false);$('#toad-toggle').setAttribute('aria-pressed','false');$('#toad-toggle').textContent='Summon Toad';}}catch{}
    $('#toad-sound').textContent=captainToad?.audio.muted?'Enable Toad sounds':'Mute Toad sounds';$('#toad-sound').setAttribute('aria-pressed',String(!captainToad?.audio.muted));
    resize();
    renderer.compile(scene, camera);
    house.render(camera);
    $('#interface').hidden = false;
    $('#loading-progress').style.width = '100%';
    $('#loading').classList.add('finished');
    setTimeout(() => { $('#loading').hidden = true; }, reducedMotion ? 0 : 450);
    Object.assign(qa, {
      ready: true, setStyle, setMode, setRoom, reset, toggleDoor, shareUrl,enterCar,exitCar,
      ...(allowInspection?{setInspectionCamera,clearInspectionCamera,setDepthSeparation:enabled=>house.setDepthSeparation(enabled)}:{}),
      sourceTransforms: () => house.sourceTransforms(),
      sourceBounds: ids => house.sourceBounds(ids),
      sourceBaseTransforms:()=>house.sourceBaseTransforms(),
      sourceBaseBounds:()=>house.sourceBaseBounds(),
      materialAudit: () => house.materialAudit(),
      overlayMaterialAudit: id => house.overlayMaterialAudit(id),
      navigationSnapshot: () => controls.snapshot(),
      setDoorProgress: (id, progress) => house.setDoorProgress(id, progress),
      snapshot: () => {
        const runtime = house.snapshot();
        return {
        ...runtime,
        driving,vehicle:house.vehicle?.state,captainToad:captainToad?.snapshot(),
        style: currentStyle, mode: controls.mode, room: controls.currentRoom,
        inspection: !!inspectionCamera,
        camera: { position: camera.position.toArray(), quaternion: camera.quaternion.toArray(), fov: camera.fov },
        render: { ...runtime.renderStats, textures: renderer.info.memory.textures, pixelRatio: renderer.getPixelRatio(),
          drawingBuffer:renderer.getDrawingBufferSize(new THREE.Vector2()).toArray(),quality:renderQuality },
        navigation: controls.snapshot?.() ?? null,
        };
      },
    });
    if(stillReview){
      const panel=document.createElement('div');panel.style.cssText='position:fixed;top:80px;left:12px;z-index:100;display:flex;gap:8px';
      for(const [name,input]of [['Forward 1s',{throttle:1}],['Left 1s',{throttle:1,steer:1}],['Reverse 1s',{throttle:-1}],['Brake',{brake:true}]]){
        const button=document.createElement('button');button.textContent=name;button.onclick=()=>{if(!driving)return;for(let i=0;i<60;i++)house.vehicle.step(input,1/60);house.vehicle.camera(camera,true);house.render(camera);$('#drive-speed').textContent=JSON.stringify(house.vehicle.state);};panel.append(button);
      }
      for(const [label,seconds] of [['Toad',0],['Toad step',2],['Toad tour',30]]){const btn=document.createElement('button');btn.textContent=label;btn.onclick=()=>{for(let t=0;t<seconds;t+=.05){house.update(.05);captainToad.update(.05,null);}const p=captainToad.root.position;setInspectionCamera({position:[p.x+1.5,1.2,p.z+2.5],target:[p.x,.45,p.z],fov:40});btn.title=JSON.stringify({...captainToad.snapshot(),doors:house.roamingDoors()});};panel.append(btn);}
      const bump=document.createElement('button');bump.textContent='Toad bump';bump.onclick=()=>{captainToad.setPresentation(currentVariant);const p=captainToad.root.position;captainToad.update(.05,null,{x:p.x,z:p.z-2,yaw:0,speed:7});for(let t=0;t<.4;t+=.05)captainToad.update(.05,null);setInspectionCamera({position:[p.x+2,2,p.z+4],target:[p.x,p.y+.4,p.z],fov:50});bump.title=JSON.stringify(captainToad.snapshot());};panel.append(bump);
      const prankReview=document.createElement('button');prankReview.textContent='Carjack cycle';prankReview.onclick=async()=>{enterCar();captainToad.setPresentation(currentVariant);const p=captainToad.root.position;captainToad.update(.05,null,{x:p.x,z:p.z-2,yaw:0,speed:7});const phases=new Set();for(let i=0;i<500;i++){house.update(.05);captainToad.update(.05,null);phases.add(captainToad.snapshot().carjack);if(i%10===0)await new Promise(r=>setTimeout(r,0));}const car=house.vehicle.state;prankReview.title=JSON.stringify({phases:[...phases],driving,car,toad:captainToad.snapshot()});setInspectionCamera({position:[car.x+5,4,car.z+6],target:[car.x,.7,car.z],fov:65});};panel.append(prankReview);
      const diningReview=document.createElement('button');diningReview.textContent='Dining night';diningReview.onclick=()=>setInspectionCamera({position:[8.1,2,-.3],target:[8.1,.8,-1.16],fov:65});panel.append(diningReview);
      const frontReview=document.createElement('button');frontReview.textContent='Front night';frontReview.onclick=()=>{house.setTimeOfDay('night');setInspectionCamera({position:[-6,1.65,-5],target:[-15,1,-2],fov:70});};panel.append(frontReview);
      const closedTour=document.createElement('button');closedTour.textContent='Toad closed doors';closedTour.onclick=()=>{captainToad.setPresentation(currentVariant);for(const d of house.roamingDoors())house.setDoorProgress(d.id,0);closedTour.title=JSON.stringify(house.roamingDoors());};panel.append(closedTour);
      const touchPreview=document.createElement('button');touchPreview.textContent='Touch preview';touchPreview.onclick=()=>{inputKind='touch';document.body.dataset.input=inputKind;updateDriveGuide();};panel.append(touchPreview);
      const lamps=document.createElement('button');lamps.textContent='Rear lamps';lamps.onclick=()=>{if(!driving)return;house.vehicle.reset();house.vehicle.step({brake:true},0);setInspectionCamera({position:[-8.4,1.4,1.2],target:[-10.7,1.05,-.3048],fov:45});};panel.append(lamps);
      const streets=document.createElement('button');streets.textContent='New streets';streets.onclick=()=>{setInspectionCamera({position:[-78,28,-88],target:[-18,0,-25],fov:62});};panel.append(streets);
      const night=document.createElement('button');night.textContent='Night roads';night.onclick=()=>{house.setTimeOfDay('night');setInspectionCamera({position:[-43,7,-54],target:[-23,0,-44],fov:65});};panel.append(night);
      const driveway=document.createElement('button');driveway.textContent='Driveway trees';driveway.onclick=()=>setInspectionCamera({position:[-29,5,24],target:[-7,2,0],fov:65});panel.append(driveway);
      document.body.append(panel);
    }else frameId = requestAnimationFrame(frame);
    showHint();
  } catch (error) {
    qa.error = String(error?.message ?? error);
    console.error(error);
    $('#loading-label').textContent = 'This home couldn’t load. Check your connection and use a browser with WebGL 2 support.';
    $('#retry').hidden = false;
  }
}
$('#toad-sound').addEventListener('click',()=>{const muted=!captainToad.audio.muted;captainToad.audio.unlock();captainToad.audio.setMuted(muted);$('#toad-sound').textContent=muted?'Enable Toad sounds':'Mute Toad sounds';$('#toad-sound').setAttribute('aria-pressed',String(!muted));});
$('#toad-toggle').addEventListener('click',()=>{const on=$('#toad-toggle').getAttribute('aria-pressed')!=='true';captainToad?.setEnabled(on);if(on&&!captainToad?.summonNear(driving?house.vehicle.state:camera.position))toast('No clear spot nearby — Toad resumed his route.');$('#toad-toggle').setAttribute('aria-pressed',String(on));$('#toad-toggle').textContent=on?'Banish Toad':'Summon Toad';try{localStorage.setItem('captain-toad-banished',String(!on));}catch{}if(stillReview)house.render(camera);});
start();
