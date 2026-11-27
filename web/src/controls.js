import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { angleDelta, findSafePoint, htmlToWorld, moveWithCollisions,
  navigationConfig, roomAt, segmentClear, styleIndex } from './navigation.js';

const MOVEMENT_KEYS = new Set(['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowLeft', 'ArrowDown', 'ArrowRight', 'ShiftLeft', 'ShiftRight']);
const clamp = (value, min, max) => Math.max(min, Math.min(max, value));
const editable = target => target?.closest?.('input,textarea,select,[contenteditable="true"]');

/** Phone-first walk/orbit input. The model remains in native glTF meters. */
export function createControls({ camera, canvas, joystick, knob, metadata,
  onModeChange = () => {}, onRoomChange = () => {}, onTap = () => {},
  getDoorObstacles = () => [], reducedMotion, initialMode = 'walk', initialStyle = 0 }) {
  const nav = navigationConfig(metadata), m = nav.metersPerFoot;
  const baseColliders=nav.colliders.map(collider=>({...collider,bounds:[...collider.bounds]}));
  let placementOverrides=[];
  const win = canvas.ownerDocument.defaultView, doc = canvas.ownerDocument;
  const media = win.matchMedia?.('(prefers-reduced-motion: reduce)');
  let reduce = reducedMotion ?? media?.matches ?? false;
  let mode = null, style = styleIndex(nav, initialStyle), disposed = false, currentRoom = null;
  let walk = { ...nav.camera.spawn }, transition = null;
  let walkEye = nav.camera.eye, walkFov = nav.camera.fov, walkReferenceAspect = null;
  let routeWorker = null, pendingRoute = null, routeToken = 0, routeTimer = null;
  try { routeWorker = new Worker(new URL('./navigation.js', import.meta.url), { type: 'module' }); } catch { /* Safe room teleports work without workers. */ }
  const keys = new Set(), pointers = new Map(), listeners = [];
  let lookPointer = null, stickPointer = null, multiTouch = false, stick = { x: 0, y: 0 };
  const oldTouchAction = canvas.style.touchAction, oldJoystickTouchAction = joystick?.style.touchAction;
  const oldKnobTransform = knob?.style.transform;
  canvas.style.touchAction = 'none';
  if (joystick) joystick.style.touchAction = 'none';
  const orbit = new OrbitControls(camera, canvas);
  orbit.enableDamping = !reduce; orbit.dampingFactor = .08;
  orbit.minDistance = 25 * m; orbit.maxDistance = 170 * m;
  orbit.minPolarAngle = .04; orbit.maxPolarAngle = Math.PI / 2 - .06;
  orbit.enablePan = true; orbit.screenSpacePanning = false;
  let savedOrbit = null;

  function listen(target, name, handler, options) {
    target?.addEventListener(name, handler, options);
    listeners.push(() => target?.removeEventListener(name, handler, options));
  }
  const dialogOpen = () => !!doc.querySelector('dialog[open]');
  let suspended=false;
  const inputPaused = () => suspended || doc.hidden || dialogOpen();
  function doors() { return getDoorObstacles() || []; }
  function emitRoom(force = false) {
    const found = roomAt(walk, nav.rooms);
    if (force || found.id !== currentRoom?.id) { currentRoom = found; onRoomChange({ id: found.id, label: found.label }); }
  }
  function applyWalkCamera() {
    applyWalkProjection();
    camera.position.fromArray(htmlToWorld([walk.x, walkEye, walk.z], m));
    // HTML yaw=0 looks west (-east); native glTF yaw=PI/2 has that direction.
    camera.rotation.set(walk.pitch, walk.yaw + Math.PI / 2, 0, 'YXZ');
  }
  function applyWalkProjection() {
    if(mode!=='walk')return;
    const factor=walkReferenceAspect?Math.max(1,walkReferenceAspect/camera.aspect):1;
    const fov=Math.min(120,2*Math.atan(Math.tan(walkFov*Math.PI/360)*factor)*180/Math.PI);
    if(camera.fov!==fov){camera.fov=fov;camera.updateProjectionMatrix();}
  }
  function centerKnob() {
    stick = { x: 0, y: 0 };
    if (knob) knob.style.transform = 'translate3d(0px,0px,0px)';
    if (joystick) joystick.dataset.active = 'false';
  }
  function release(element, pointerId) {
    try { if (pointerId !== null && element?.hasPointerCapture?.(pointerId)) element.releasePointerCapture(pointerId); } catch { /* Browser already canceled it. */ }
  }
  function cancelInput() {
    stopNavigation();
    keys.clear();
    for (const id of pointers.keys()) release(canvas, id);
    pointers.clear(); lookPointer = null; multiTouch = false;
    const id = stickPointer; stickPointer = null; release(joystick, id); centerKnob();
    if (!disposed && mode === 'orbit') {
      // Public disconnect/connect clears OrbitControls' captured pointer state,
      // including a right-button pan canceled by blur or a newly opened menu.
      orbit.disconnect(); orbit.connect(canvas); orbit.enabled = !inputPaused();
    }
  }
  function stopNavigation() {
    transition = null; pendingRoute = null; routeToken++;
    if (routeTimer !== null) { win.clearTimeout(routeTimer); routeTimer = null; }
  }
  function safeWalkPosition(preferred = walk, obstacles = doors()) {
    const current = roomAt(preferred, nav.rooms);
    return findSafePoint(preferred, nav, style, obstacles, current.footprints) ||
      findSafePoint(preferred, nav, style, obstacles) ||
      findSafePoint(nav.camera.spawn, nav, style, obstacles);
  }
  function defaultOrbit() {
    const o = nav.camera.orbit;
    orbit.target.fromArray(htmlToWorld(o.target, m));
    camera.position.fromArray(htmlToWorld([
      o.target[0] + o.radius * Math.sin(o.phi) * Math.sin(o.theta),
      o.target[1] + o.radius * Math.cos(o.phi),
      o.target[2] + o.radius * Math.sin(o.phi) * Math.cos(o.theta),
    ], m));
    camera.lookAt(orbit.target);
    orbit.update();
  }
  function setMode(next) {
    if (!['walk', 'orbit'].includes(next)) throw new Error(`Unknown viewer mode: ${next}`);
    if (next === mode) { if (next === 'walk') emitRoom(true); return; }
    cancelInput(); transition = null;
    if (mode === 'orbit') savedOrbit = { position: camera.position.clone(), target: orbit.target.clone() };
    mode = next; orbit.enabled = next === 'orbit';
    camera.fov = next === 'walk' ? walkFov : 42;
    camera.near = (next === 'walk' ? nav.camera.near : .1) * m;
    camera.far = nav.camera.far * m;
    camera.updateProjectionMatrix();
    if (next === 'walk') {
      const safe = safeWalkPosition();
      if (safe) Object.assign(walk, safe);
      applyWalkCamera(); emitRoom(true);
    } else if (savedOrbit) {
      camera.position.copy(savedOrbit.position); orbit.target.copy(savedOrbit.target); orbit.update();
    } else defaultOrbit();
    if (joystick) { joystick.hidden = next !== 'walk'; joystick.setAttribute('aria-disabled', String(next !== 'walk')); }
    onModeChange(next);
  }
  function setStyle(value) {
    style = styleIndex(nav, value); cancelInput(); transition = null;
    const safe = safeWalkPosition();
    if (safe) Object.assign(walk, safe);
    if (mode === 'walk') { applyWalkCamera(); emitRoom(true); }
  }
  function setPresentation(variant,baseStyle) {
    const overrides=variant?.placementOverrides||[],additional=[...overrides.flatMap(item=>item.additionalColliders||[]),...(variant?.additionalColliders||[])];
    if(overrides.some(item=>item.colliderOverrides?.length))throw new Error('Unsupported source collider override.');
    if(new Set(additional.map(item=>item.id)).size!==additional.length)throw new Error('Duplicate presentation collider.');
    for(const collider of additional){
      const b=collider.bounds;
      if(typeof collider.id!=='string'||!collider.id||collider.source_index!==undefined||!Array.isArray(b)||b.length!==4||!b.every(Number.isFinite)
        ||b[0]>b[1]||b[2]>b[3]||collider.style_mask!==(1<<baseStyle))throw new Error('Invalid presentation collision footprint.');
    }
    placementOverrides=structuredClone(overrides);
    const excluded=variant?.excludedSourceColliderIndices||[];
      if(excluded.some(i=>!Number.isInteger(i)||i<43||i>50))throw new Error('Only declared furniture colliders can be replaced.');
      nav.colliders=[...baseColliders.filter(c=>!excluded.includes(c.source_index)),...additional.map(collider=>({...collider,bounds:[...collider.bounds]}))];
    setStyle(baseStyle);
  }
  function goToRoom(id, { immediate = false } = {}) {
    const room = nav.rooms.find(item => item.id === id);
    if (!room?.view) return false;
    const obstacles = doors(), target = findSafePoint({ x: room.view.eye[0], z: room.view.eye[2] }, nav, style, obstacles, room.footprints);
    if (!target) return false;
    walkEye = nav.camera.eye; walkFov = nav.camera.fov; walkReferenceAspect = null;
    camera.fov = walkFov; camera.updateProjectionMatrix();
    setMode('walk'); cancelInput(); transition = null;
    const yaw = room.view.yaw, pitch = room.view.pitch || 0;
    const request = { token: routeToken, target, yaw, pitch, room };
    if (immediate || reduce) { startRoute(null, request); return true; }
    if (segmentClear(walk, target, nav, style, obstacles)) {
      startRoute([{ x: walk.x, z: walk.z }, target], request); return true;
    }
    if (routeWorker) {
      pendingRoute = request;
      routeTimer = win.setTimeout(() => { if (pendingRoute?.token === request.token) startRoute(null, request); }, 900);
      routeWorker.postMessage({ token: request.token, start: { x: walk.x, z: walk.z }, goal: target, nav, style, doors: obstacles });
    } else startRoute(null, request);
    return true;
  }
  function resumeWalkNear(pose){
    const target=findSafePoint({x:pose.eye[0],z:pose.eye[2]},nav,style,doors());
    if(!target)return false;
    if(!setWalkPose({...pose,eye:[target.x,pose.eye[1],target.z]}))return false;
    suspended=false;orbit.enabled=false;cancelInput();canvas.focus?.({preventScroll:true});return true;
  }
  function setWalkPose(pose) {
    if (pose?.frame !== 'html_feet' || !Array.isArray(pose.eye) || pose.eye.length !== 3 || !pose.eye.every(Number.isFinite)
      || !(pose.eye[1] > 0) || !Number.isFinite(pose.yaw) || !Number.isFinite(pose.pitch) || Math.abs(pose.pitch) > 1.35
      || !Number.isFinite(pose.fov) || pose.fov < 20 || pose.fov > 100
      || pose.referenceAspect!==undefined&&(!Number.isFinite(pose.referenceAspect)||pose.referenceAspect<=0)) throw new Error('Invalid captured walk pose.');
    const target = { x: pose.eye[0], z: pose.eye[2] };
    if (!segmentClear(target, target, nav, style, doors())) return false;
    cancelInput(); setMode('walk');
    Object.assign(walk, target, { yaw: pose.yaw, pitch: pose.pitch });
    walkEye = pose.eye[1]; walkFov = pose.fov; walkReferenceAspect = pose.referenceAspect??null;
    applyWalkCamera(); emitRoom(true); return true;
  }
  function matchesWalkPose(pose, tolerance = 1e-6) {
    return !!pose && pose.frame === 'html_feet' && Math.max(Math.abs(walk.x-pose.eye[0]), Math.abs(walkEye-pose.eye[1]),
      Math.abs(walk.z-pose.eye[2]), Math.abs(angleDelta(walk.yaw,pose.yaw)), Math.abs(walk.pitch-pose.pitch), Math.abs(walkFov-pose.fov)) <= tolerance;
  }
  function startRoute(path, request) {
    if (request.token !== routeToken || disposed || mode !== 'walk') return;
    if (routeTimer !== null) { win.clearTimeout(routeTimer); routeTimer = null; }
    pendingRoute = null;
    const { yaw, pitch, room } = request;
    // A door may have moved while the worker ran; never land inside its leaf.
    const target = findSafePoint(request.target, nav, style, doors(), room.footprints);
    if (!target) return;
    if (target.x !== request.target.x || target.z !== request.target.z) path = null;
    if (!path) {
      // Room selection is a teleport when no traversable route exists. Never
      // animate a straight line through walls or a newly closed door.
      Object.assign(walk, target, { yaw, pitch }); applyWalkCamera(); emitRoom(true);
      return;
    }
    const length = path.slice(1).reduce((sum, point, index) => sum + Math.hypot(point.x - path[index].x, point.z - path[index].z), 0);
    const duration = clamp(length / 24, .35, 3);
    // A repeated room choice can rotate in place without any travel segments.
    transition = { path, index: length <= 1e-8 ? path.length : 1, target, targetYaw: yaw, targetPitch: pitch,
      startYaw: walk.yaw, startPitch: walk.pitch, speed: length / duration, duration, elapsed: 0 };
  }
  if (routeWorker) {
    routeWorker.addEventListener('message', ({ data }) => {
      if (pendingRoute?.token === data.token) startRoute(data.path, pendingRoute);
    });
    routeWorker.addEventListener('error', () => {
      if (pendingRoute) startRoute(null, pendingRoute);
      routeWorker?.terminate(); routeWorker = null;
    });
  }
  function reset() {
    cancelInput(); transition = null;
    if (mode === 'orbit') { savedOrbit = null; defaultOrbit(); }
    else {
      walkEye = nav.camera.eye; walkFov = nav.camera.fov; walkReferenceAspect = null; camera.fov = walkFov; camera.updateProjectionMatrix();
      walk = { ...nav.camera.spawn };
      const safe = safeWalkPosition(); if (safe) Object.assign(walk, safe);
      applyWalkCamera(); emitRoom(true);
    }
  }
  function keyDown(event) {
    if (inputPaused() || editable(event.target)) { cancelInput(); return; }
    if (!MOVEMENT_KEYS.has(event.code) || mode !== 'walk') return;
    event.preventDefault(); keys.add(event.code); stopNavigation();
  }
  listen(win, 'keydown', keyDown);
  listen(win, 'keyup', event => keys.delete(event.code));
  listen(win, 'blur', cancelInput);
  listen(doc, 'visibilitychange', () => { if (doc.hidden) cancelInput(); });

  function pointerDown(event) {
    if (inputPaused() || mode === 'walk' && event.button !== 0 && event.pointerType === 'mouse') return;
    stopNavigation();
    pointers.set(event.pointerId, { x: event.clientX, y: event.clientY, startX: event.clientX, startY: event.clientY,
      primary: event.button === 0, dragged: false });
    if (pointers.size > 1) multiTouch = true;
    if (mode === 'walk' && lookPointer === null) {
      lookPointer = event.pointerId; canvas.setPointerCapture(event.pointerId);
    }
  }
  function pointerMove(event) {
    if (inputPaused()) { cancelInput(); return; }
    const point = pointers.get(event.pointerId); if (!point) return;
    const dx = event.clientX - point.x, dy = event.clientY - point.y;
    point.dragged ||= Math.hypot(event.clientX - point.startX, event.clientY - point.startY) > 6;
    point.x = event.clientX; point.y = event.clientY;
    if (mode === 'walk' && lookPointer === event.pointerId && point.dragged) {
      walk.yaw -= dx * .0045; walk.pitch = clamp(walk.pitch - dy * .0035, -1.35, 1.35);
      applyWalkCamera();
    }
  }
  function pointerEnd(event, canceled = false) {
    const point = pointers.get(event.pointerId);
    if (!point) return;
    const tap = !canceled && point.primary && !point.dragged && !multiTouch && !inputPaused();
    pointers.delete(event.pointerId);
    if (lookPointer === event.pointerId) lookPointer = null;
    if (!pointers.size) multiTouch = false;
    if (mode === 'walk') release(canvas, event.pointerId);
    if (tap) onTap({ clientX: event.clientX, clientY: event.clientY, mode, originalEvent: event });
  }
  listen(canvas, 'pointerdown', pointerDown);
  listen(canvas, 'pointermove', pointerMove);
  listen(canvas, 'pointerup', event => pointerEnd(event));
  listen(canvas, 'pointercancel', event => pointerEnd(event, true));
  listen(canvas, 'lostpointercapture', event => pointerEnd(event, true));
  listen(canvas, 'contextmenu', event => event.preventDefault());

  function stickMove(event) {
    if (event.pointerId !== stickPointer) return;
    if (inputPaused()) { cancelInput(); return; }
    const rect = joystick.getBoundingClientRect(), radius = Math.max(20, Math.min(rect.width, rect.height) * .34);
    const x = event.clientX - rect.left - rect.width / 2, y = event.clientY - rect.top - rect.height / 2;
    const length = Math.hypot(x, y), scale = length ? Math.min(1, length / radius) / length : 0;
    stick = { x: x * scale, y: y * scale };
    if (knob) knob.style.transform = `translate3d(${stick.x * radius}px,${stick.y * radius}px,0)`;
    event.preventDefault();
  }
  listen(joystick, 'pointerdown', event => {
    if (mode !== 'walk' || inputPaused() || stickPointer !== null) return;
    event.preventDefault(); event.stopPropagation(); stopNavigation();
    stickPointer = event.pointerId; joystick.setPointerCapture(event.pointerId); joystick.dataset.active = 'true'; stickMove(event);
  });
  listen(joystick, 'pointermove', stickMove);
  const endStick = event => {
    if (event.pointerId !== stickPointer) return;
    stickPointer = null; release(joystick, event.pointerId); centerKnob();
  };
  for (const event of ['pointerup', 'pointercancel', 'lostpointercapture']) listen(joystick, event, endStick);
  const observer = new win.MutationObserver(() => { if (dialogOpen()) cancelInput(); });
  observer.observe(doc.body, { subtree: true, attributes: true, attributeFilter: ['open'] });
  if (reducedMotion === undefined && media) listen(media, 'change', event => {
    reduce = event.matches; orbit.enableDamping = !reduce;
    if (reduce && transition) {
      Object.assign(walk, transition.target, { yaw: transition.targetYaw, pitch: transition.targetPitch });
      transition = null; applyWalkCamera(); emitRoom(true);
    }
  });

  function update(dt = 0) {
    if (disposed) return;
    if (inputPaused()) { cancelInput(); return; }
    const delta = clamp(Number.isFinite(dt) ? dt : 0, 0, .05);
    if (mode === 'orbit') { orbit.enabled = true; orbit.update(delta); return; }
    const obstacles = doors();
    if (pendingRoute) { applyWalkCamera(); emitRoom(); return; }
    if (transition) {
      const t = transition; t.elapsed = Math.min(t.duration, t.elapsed + delta);
      let distance = t.speed * delta;
      while (distance > 0 && t.index < t.path.length) {
        const target = t.path[t.index], length = Math.hypot(target.x - walk.x, target.z - walk.z);
        const fraction = length ? Math.min(1, distance / length) : 1;
        const next = { x: walk.x + (target.x - walk.x) * fraction, z: walk.z + (target.z - walk.z) * fraction };
        if (!segmentClear(walk, next, nav, style, obstacles)) { transition = null; break; }
        Object.assign(walk, next); distance -= length * fraction;
        if (fraction === 1) t.index++; else break;
      }
      const progress = t.elapsed / t.duration, eased = progress * progress * (3 - 2 * progress);
      walk.yaw = t.startYaw + angleDelta(t.startYaw, t.targetYaw) * eased;
      walk.pitch = t.startPitch + (t.targetPitch - t.startPitch) * eased;
      if (transition && t.elapsed >= t.duration && t.index >= t.path.length) {
        Object.assign(walk, t.target, { yaw: t.targetYaw, pitch: t.targetPitch }); transition = null;
      }
    } else {
      const magnitude = Math.hypot(stick.x, stick.y), deadzone = .12;
      const factor = magnitude > deadzone ? (magnitude - deadzone) / ((1 - deadzone) * magnitude) : 0;
      let forward = Number(keys.has('KeyW') || keys.has('ArrowUp')) - Number(keys.has('KeyS') || keys.has('ArrowDown')) - stick.y * factor;
      let side = Number(keys.has('KeyD') || keys.has('ArrowRight')) - Number(keys.has('KeyA') || keys.has('ArrowLeft')) + stick.x * factor;
      const length = Math.hypot(forward, side); if (length > 1) { forward /= length; side /= length; }
      const speed = (keys.has('ShiftLeft') || keys.has('ShiftRight') ? 11 : 6) * delta;
      const dx = (-Math.sin(walk.yaw) * forward + Math.cos(walk.yaw) * side) * speed;
      const dz = (-Math.cos(walk.yaw) * forward - Math.sin(walk.yaw) * side) * speed;
      if (dx || dz) Object.assign(walk, moveWithCollisions(walk, dx, dz, nav, style, obstacles));
    }
    applyWalkCamera(); emitRoom();
  }
  function dispose() {
    if (disposed) return;
    cancelInput(); disposed = true; observer.disconnect(); routeWorker?.terminate();
    for (const remove of listeners) remove();
    orbit.dispose(); canvas.style.touchAction = oldTouchAction;
    if (joystick) joystick.style.touchAction = oldJoystickTouchAction;
    if (knob) knob.style.transform = oldKnobTransform;
  }
  setMode(initialMode);
  function setVehicleBounds(bounds){
    const [x0,x1,z0,z1]=bounds;
    const collider=nav.colliders.find(c=>c.id==='caillou.lexus');
    if(collider)collider.bounds=[-z1/m,-z0/m,x0/m,x1/m];
    nav.bounds=[Math.min(nav.bounds[0],-220),Math.max(nav.bounds[1],368),Math.min(nav.bounds[2],-368),Math.max(nav.bounds[3],302)];
  }
  return { setMode, setStyle, setPresentation, goToRoom, setWalkPose, resumeWalkNear, matchesWalkPose, reset, update, resize:applyWalkProjection, dispose, cancelInput,
    setVehicleBounds,setSuspended(value){cancelInput();suspended=value;orbit.enabled=!value&&mode==='orbit';},
    snapshot: () => ({ mode, style: nav.styles.find(item => item.index === style).id, styleIndex: style,
      positionHtml: { ...walk, y: walkEye }, roomId: currentRoom?.id || null, navigating: !!transition || !!pendingRoute,
      routePending: !!pendingRoute,
      activeColliderIndices: nav.colliders.filter(item => item.style_mask & (1 << style)&&Number.isInteger(item.source_index)).map(item => item.source_index),
      activeAdditionalColliders:structuredClone(nav.colliders.filter(item=>item.style_mask&(1<<style)&&!Number.isInteger(item.source_index))),
      activeColliderIds:nav.colliders.filter(item=>item.style_mask&(1<<style)).map(item=>item.source_index??item.id),placementOverrides:structuredClone(placementOverrides),
      activeDoorObstacleCount: doors().filter(item => item.enabled !== false).length,
      collisionRadiusFeet: nav.camera.collision_radius, keysHeld: keys.size,
      joystick: { ...stick }, fieldOfView: camera.fov, walkBaseFieldOfView:walkFov, walkReferenceAspect,
      nearMeters: camera.near, farMeters: camera.far }),
    get mode() { return mode; }, get style() { return nav.styles.find(item => item.index === style).id; },
    get styleIndex() { return style; }, get currentRoom() { return currentRoom; },
    get isDragging() { return stickPointer !== null || [...pointers.values()].some(point => point.dragged); },
    get navigating() { return !!transition || !!pendingRoute; },
    get positionHtml() { return { ...walk, y: walkEye }; } };
}
