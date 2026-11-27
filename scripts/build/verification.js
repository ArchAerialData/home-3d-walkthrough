// Local comparison harness. The source HTML is loaded unchanged except for the
// extraction harness's deterministic seed/frozen clock and observability hooks.
import { compareTextureAlpha, createMaterialUvAdapter } from './material_uv_adapter.js';
import { createRefinedLighting } from './refined_lighting.js';
const presets = [
  { id: 'doll', label: 'Dollhouse · original angle', mode: 'doll', eye: [19.8, 89.782, 29.077], target: [19.8, 0, 9] },
  { id: 'doll_oblique', label: 'Dollhouse · oblique', mode: 'doll', eye: [-20, 65, 67], target: [19.8, 0, 9] },
  { id: 'exterior_front', label: 'Exterior · front', mode: 'walk', eye: [65, 28, -52], target: [19.8, 4, 7] },
  { id: 'exterior_rear', label: 'Exterior · rear', mode: 'walk', eye: [-26, 30, 78], target: [19.8, 4, 15] },
  { id: 'living', label: 'Living', mode: 'walk', eye: [10.5, 5.4, 10], yaw: 90 },
  { id: 'entry', label: 'Entry', mode: 'walk', eye: [18.8, 5.4, 3], yaw: 180 },
  { id: 'dining', label: 'Dining', mode: 'walk', eye: [8.5, 5.4, 25], yaw: 90 },
  { id: 'kitchen', label: 'Kitchen', mode: 'walk', eye: [18, 5.4, 22], yaw: 180 },
  { id: 'hall', label: 'Hall', mode: 'walk', eye: [25.2, 5.4, 5], yaw: 180 },
  { id: 'bedroom_2', label: 'Bedroom 2', mode: 'walk', eye: [30, 5.4, 4], yaw: 270 },
  { id: 'guest_bath', label: 'Guest bath', mode: 'walk', eye: [31, 5.4, 15.8], yaw: 90 },
  { id: 'primary_bath', label: 'Primary bath', mode: 'walk', eye: [37.5, 5.4, 18.5], yaw: 0 },
  { id: 'primary_bedroom', label: 'Primary bedroom', mode: 'walk', eye: [34, 5.4, 24], yaw: 180 },
  { id: 'bedroom_3', label: 'Bedroom 3', mode: 'walk', eye: [27, 5.4, -6], yaw: 270 },
  { id: 'laundry_storage', label: 'Laundry / storage', mode: 'walk', eye: [35, 5.4, -13], yaw: 0 },
  { id: 'covered_porch', label: 'Covered porch · original start', mode: 'walk', eye: [16.5, 5.4, -6.5], yaw: 180 },
  { id: 'carport', label: 'Carport', mode: 'walk', eye: [20, 5.4, -22], yaw: 180 },
  { id: 'covered_patio', label: 'Covered patio', mode: 'walk', eye: [14, 5.4, 39], yaw: 0 },
  { id: 'uncovered_patio', label: 'Uncovered patio', mode: 'walk', eye: [33, 5.4, 39], yaw: 0 },
];

const byPreset = new Map(presets.map(preset => [preset.id, preset]));
const assetDefinitions = {
  baseline: { path: '/build/verify/roundtrip.glb', label: 'Original-material baseline', restoreSourceBump: true },
  mobile: { path: '/build/verify/materials-mobile.glb', label: 'Upgraded materials · mobile', restoreSourceBump: false },
  master: { path: '/build/verify/materials-desktop.glb', label: 'Upgraded materials · desktop (1K)', restoreSourceBump: false },
  refined_mobile: { path: '/build/verify/refined-mobile.glb', label: 'Refined materials · mobile', restoreSourceBump: false, tier: 'mobile' },
  refined_desktop: { path: '/build/verify/refined-desktop.glb', label: 'Refined materials · desktop', restoreSourceBump: false, tier: 'desktop' },
};
const status = document.querySelector('#status');
const assetSelect = document.querySelector('#asset');
const styleSelect = document.querySelector('#style');
const cameraSelect = document.querySelector('#camera');
const lightingSelect = document.querySelector('#lighting');
const contactSelect = document.querySelector('#contact-ao');
const displaySelect = document.querySelector('#display');
const doorSelect = document.querySelector('#door');
const toggleDoor = document.querySelector('#toggle-door');
const resetDoorButton = document.querySelector('#reset-doors');
const doorNote = document.querySelector('#door-note');
const views = document.querySelector('#views');

const params = new URLSearchParams(location.search);
const assetId = Object.hasOwn(assetDefinitions, params.get('asset')) ? params.get('asset') : 'baseline';
const asset = assetDefinitions[assetId];
if (assetId !== 'baseline') {
  presets.push(
    { id: 'detail_oak', label: 'Material close-up · original oak floor', mode: 'walk', detail: 'floor', source_ids: ['source.mesh.000114'], fov: 50 },
    { id: 'detail_sofa', label: 'Material close-up · existing sofa cushion', mode: 'walk', detail: 'sofa', source_ids: ['source.mesh.000484', 'source.mesh.000989', 'source.mesh.001525'], fov: 50 },
    { id: 'detail_counter', label: 'Material close-up · existing kitchen counter', mode: 'walk', detail: 'counter', source_ids: ['source.mesh.000321'], fov: 50 },
  );
  for (const preset of presets) byPreset.set(preset.id, preset);
}
for (const preset of presets) cameraSelect.add(new Option(preset.label, preset.id));
assetSelect.value = assetId;
document.querySelector('#asset-heading').textContent = `Blender 5.3 · ${asset.label}`;
if (assetId !== 'baseline') {
  document.querySelector('h1').textContent = 'Original / upgraded material review';
  document.querySelector('#review-note').textContent = 'Material differences are intentional. Source lighting and cameras match; exported PBR maps use a local r128 compatibility adapter for independent detail UVs and shared textures. Source bump maps are not restored. This QA tool is not the production renderer or a phone performance test.';
}
let state = {
  style: ['0', '1', '2'].includes(params.get('s')) ? Number(params.get('s')) : 0,
  camera: byPreset.has(params.get('view')) ? params.get('view') : 'doll',
  display: ['both', 'original', 'blender'].includes(params.get('display')) ? params.get('display') : 'both',
  lighting: ['source', 'daylight'].includes(params.get('lighting')) ? params.get('lighting') : assetId.startsWith('refined_') ? 'daylight' : 'source',
  contactAO: params.get('ao') !== '0',
};
let original, roundtrip, importedMeshes = [], manifestById, counts, importedScene, mixer, materialUvAdapter, refinedLighting;
const helpers = [], doorRigs = new Map(), doorActions = new Map();
const materialSources = new Map(), alphaCache = new WeakMap();
const hiddenHelperKinds = new Set(['room', 'collision', 'spawn', 'camera']);
const doorAnimationTokens = new Map();
window.__verification = { ready: false, error: null, presets, state: { ...state },
  asset: { id: assetId, path: asset.path, label: asset.label, restores_source_bump: asset.restoreSourceBump } };

function waitForSource(frame) {
  return new Promise((resolve, reject) => {
    const began = performance.now();
    const timer = setInterval(() => {
      try {
        const win = frame.contentWindow;
        if (win.__source && win.__extractionManifest) {
          clearInterval(timer);
          const css = win.document.createElement('style');
          css.textContent = '#room,#toggle,#styles,#hint,#stick,#knob{display:none!important}';
          win.document.head.appendChild(css);
          resolve({ win, frame, ...win.__source, manifest: win.__extractionManifest });
        } else if (performance.now() - began > 60000) {
          clearInterval(timer); reject(new Error('Source harness did not initialize. Run npm run extract first.'));
        }
      } catch (error) { clearInterval(timer); reject(error); }
    }, 50);
  });
}

function loadScript(win, url) {
  return new Promise((resolve, reject) => {
    const script = win.document.createElement('script'); script.src = url;
    script.onload = resolve; script.onerror = () => reject(new Error(`Cannot load ${url}`));
    win.document.head.appendChild(script);
  });
}

function sourceId(object) { return object.userData?.source_id || (manifestById.has(object.name) ? object.name : null); }

function semanticName(object) { return object.userData?.semantic_name || object.name; }

function effectiveVisible(object) {
  for (let current = object; current; current = current.parent) if (!current.visible) return false;
  return true;
}

function restoreUnsupportedMaterialFlags(material, sourceMaterial) {
  if (!sourceMaterial) return;
  // Deliberately retain Blender's PBR texture/color/roughness/metalness values.
  // These source properties do not have equivalent core glTF material fields.
  for (const key of ['depthTest', 'depthWrite', 'colorWrite', 'polygonOffset',
    'polygonOffsetFactor', 'polygonOffsetUnits', 'premultipliedAlpha', 'dithering',
    'toneMapped', 'wireframe', 'visible']) material[key] = sourceMaterial[key];
  if (asset.restoreSourceBump && sourceMaterial.bumpMap) {
    material.bumpMap = sourceMaterial.bumpMap;
    material.bumpScale = sourceMaterial.bumpScale;
  }
  for (const slot of ['map', 'emissiveMap', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'alphaMap']) {
    if (material[slot] && sourceMaterial[slot]) {
      material[slot].anisotropy = sourceMaterial[slot].anisotropy;
      material[slot].needsUpdate = true;
    }
  }
  material.needsUpdate = true;
}

async function loadRoundtrip() {
  const T = roundtrip.win.THREE;
  await loadScript(roundtrip.win, '/node_modules/three/examples/js/loaders/GLTFLoader.js');
  const sourceObjects = new Map(), sourceMaterials = new Map();
  roundtrip.scene.traverse(object => {
    const id = sourceId(object);
    if (id) sourceObjects.set(id, object);
    if (object.isMesh) {
      for (const material of Array.isArray(object.material) ? object.material : [object.material]) {
        sourceMaterials.set(material.name, material);
      }
    }
  });
  const gltf = await new Promise((resolve, reject) => new T.GLTFLoader().load(asset.path, resolve, undefined, reject));
  importedScene = gltf.scene;
  if (assetId !== 'baseline') materialUvAdapter = createMaterialUvAdapter(T, gltf.parser);
  const restoredMaterials = new Set(), unexpectedMeshes = [];
  gltf.scene.traverse(object => {
    const kind = object.userData?.helper_kind;
    if (hiddenHelperKinds.has(kind)) helpers.push(object);
    if (kind === 'door_pivot') {
      const id = object.userData.door_id;
      if (!id || doorRigs.has(id)) throw new Error(`Invalid or duplicate door pivot: ${semanticName(object)}`);
      doorRigs.set(id, object);
    }
    // Source lights/labels are retained in both panes; ignore their imported
    // counterparts and all generated validation helpers in the rendered proof.
    if (object.isLight) object.visible = false;
    if (!object.isMesh) return;
    let carrier = object;
    while (carrier && !sourceId(carrier)) carrier = carrier.parent;
    const id = carrier && sourceId(carrier);
    const sourceObject = sourceObjects.get(id);
    const meta = manifestById.get(id);
    if (!sourceObject?.isMesh || !meta) {
      let helperCarrier = object;
      while (helperCarrier && !hiddenHelperKinds.has(helperCarrier.userData?.helper_kind)) helperCarrier = helperCarrier.parent;
      if (!helperCarrier) unexpectedMeshes.push(semanticName(object));
      object.visible = false; return;
    }
    object.castShadow = sourceObject.castShadow;
    object.receiveShadow = sourceObject.receiveShadow;
    object.renderOrder = sourceObject.renderOrder;
    object.frustumCulled = sourceObject.frustumCulled;
    for (const material of Array.isArray(object.material) ? object.material : [object.material]) {
      if (restoredMaterials.has(material)) continue;
      const sourceMaterial = sourceMaterials.get(material.userData?.source_id || material.name);
      restoreUnsupportedMaterialFlags(material, sourceMaterial);
      if (sourceMaterial) materialSources.set(material, sourceMaterial);
      restoredMaterials.add(material);
    }
    importedMeshes.push({ object, meta, sourceId: id });
  });
  if (unexpectedMeshes.length) throw new Error(`Unmapped non-helper meshes in imported asset: ${unexpectedMeshes.slice(0, 8).join(', ')}`);
  // Apply only after all source render metadata has been restored, and before the
  // first imported render. Baseline materials never enter this compatibility path.
  if (materialUvAdapter) for (const { object } of importedMeshes) materialUvAdapter.apply(object);
  // Original HTML = north/up/east feet. Blender roundtrip glTF = east/up/south
  // metres. Rotate Y -90 degrees and scale back to original units for comparison.
  const root = new T.Group(); root.name = 'verification_roundtrip_root';
  const metersPerFoot = roundtrip.manifest.units?.meters_per_foot;
  if (!(metersPerFoot > 0)) throw new Error('Missing source unit conversion. Regenerate the extraction manifest.');
  root.rotation.y = -Math.PI / 2; root.scale.setScalar(1 / metersPerFoot);
  root.add(gltf.scene);
  roundtrip.scene.traverse(object => { if (object.isMesh) object.visible = false; });
  // Visibility is driven explicitly from original metadata, not glTF defaults.
  gltf.scene.traverse(object => { if (!object.isMesh && !object.isLight) object.visible = true; });
  helpers.forEach(object => { object.visible = false; });
  roundtrip.scene.add(root);
  mixer = new T.AnimationMixer(gltf.scene);
  for (const clip of gltf.animations) {
    if (!/^door\.[a-z0-9_]+\.\d+\.open$/.test(clip.name)) continue;
    const id = clip.name.slice(0, -'.open'.length);
    if (doorActions.has(id)) throw new Error(`Duplicate door animation: ${clip.name}`);
    const action = mixer.clipAction(clip);
    action.setLoop(T.LoopOnce, 1); action.clampWhenFinished = true;
    action.play(); action.paused = true; action.time = clip.duration;
    doorActions.set(id, { action, clip, progress: 1 });
  }
  mixer.update(0);
  if (doorRigs.size || doorActions.size) {
    for (const id of doorRigs.keys()) if (!doorActions.has(id)) throw new Error(`Door pivot is missing its clip: ${id}`);
    for (const id of doorActions.keys()) if (!doorRigs.has(id)) throw new Error(`Door clip is missing its pivot: ${id}`);
    doorSelect.replaceChildren();
    for (const [id, pivot] of doorRigs) doorSelect.add(new Option(pivot.userData.label || id, id));
    doorSelect.disabled = toggleDoor.disabled = resetDoorButton.disabled = false;
  }
  const expected = new Set(roundtrip.manifest.nodes.filter(node => node.type === 'Mesh').map(node => node.source_id));
  const actual = new Set(importedMeshes.map(item => item.sourceId));
  const missing = [...expected].filter(id => !actual.has(id));
  counts = { expected: expected.size, actual: actual.size, missing };
  if (missing.length) throw new Error(`${missing.length} source mesh IDs missing from roundtrip (${missing.slice(0, 5).join(', ')}).`);
}

function setCamera(pane, preset) {
  preset = resolvePreset(preset);
  pane.setStyle(state.style);
  pane.setMode(preset.mode);
  const width = pane.frame.clientWidth, height = pane.frame.clientHeight;
  if (width < 1 || height < 1) return;
  pane.renderer.setPixelRatio(1);
  pane.renderer.setSize(width, height);
  pane.cam.aspect = width / height;
  pane.cam.fov = preset.fov || original.manifest.runtime.camera.fov;
  pane.cam.position.set(...preset.eye);
  pane.cam.up.set(0, 1, 0);
  if (preset.target) pane.cam.lookAt(new pane.win.THREE.Vector3(...preset.target));
  else pane.cam.rotation.set(0, preset.yaw * Math.PI / 180, 0, 'YXZ');
  pane.cam.updateProjectionMatrix();
  pane.cam.updateMatrixWorld(true);
  pane.scene.updateMatrixWorld(true);
}

function resolvePreset(preset) {
  if (!preset.detail) return preset;
  const id = preset.source_ids.length === 1 ? preset.source_ids[0] : preset.source_ids[state.style];
  const bounds = manifestById.get(id)?.bounds_world;
  if (!bounds) throw new Error(`Missing original bounds for material camera: ${id}`);
  const mid = bounds.min.map((value, axis) => (value + bounds.max[axis]) / 2);
  let eye, target;
  if (preset.detail === 'floor') {
    target = [bounds.min[0] + (bounds.max[0] - bounds.min[0]) * 0.30, bounds.max[1], bounds.min[2] + (bounds.max[2] - bounds.min[2]) * 0.52];
    eye = [target[0] + 2.8, target[1] + 1.2, target[2] - 0.2];
  } else if (preset.detail === 'sofa') {
    const front = state.style === 2 ? -1 : 1;
    target = [mid[0] + front * 0.65, bounds.max[1], mid[2]];
    eye = [target[0] + front * 2.1, target[1] + 1.5, target[2] - 0.6];
  } else {
    target = [bounds.min[0] + 0.65, bounds.max[1], mid[2] - 0.5];
    eye = [target[0] - 2.3, target[1] + 1.4, target[2] - 0.8];
  }
  return { ...preset, source_id: id, eye, target };
}

function applyState(next = {}) {
  if (next.style !== undefined && ![0, 1, 2].includes(Number(next.style))) throw new Error('Style must be 0, 1, or 2.');
  if (next.camera !== undefined && !byPreset.has(next.camera)) throw new Error('Unknown camera preset.');
  if (next.display !== undefined && !['both', 'original', 'blender'].includes(next.display)) throw new Error('Unknown display mode.');
  if (next.lighting !== undefined && !['source', 'daylight'].includes(next.lighting)) throw new Error('Unknown lighting mode.');
  if ((next.lighting || state.lighting) === 'daylight' && !refinedLighting) throw new Error('Load daylight with await __verification.setLighting("daylight") first.');
  state = { ...state, ...next, style: Number(next.style ?? state.style) };
  styleSelect.value = String(state.style); cameraSelect.value = state.camera; displaySelect.value = state.display;
  lightingSelect.value = state.lighting; contactSelect.value = state.contactAO ? 'on' : 'off';
  views.dataset.display = state.display;
  const preset = byPreset.get(state.camera);
  if (original && roundtrip) {
    setCamera(original, preset); setCamera(roundtrip, preset);
    const styleId = roundtrip.manifest.styles[state.style].id;
    for (const { object, meta } of importedMeshes) {
      object.visible = meta.visible !== false && (!meta.style_id || meta.style_id === styleId) &&
        (!meta.roof_member || preset.mode === 'walk') && (!meta.wall_a_member || state.style === 0);
    }
    helpers.forEach(object => { object.visible = false; });
    refinedLighting?.apply(state.lighting === 'daylight', state.contactAO);
    original.renderer.render(original.scene, original.cam);
    renderRoundtrip();
  }
  const url = new URL(location.href);
  url.searchParams.set('s', state.style); url.searchParams.set('view', state.camera); url.searchParams.set('display', state.display);
  url.searchParams.set('lighting', state.lighting); url.searchParams.set('ao', state.contactAO ? '1' : '0');
  history.replaceState(null, '', url);
  window.__verification.state = { ...state };
  return { ...state };
}

function visibilityInventory() {
  const expected = new Set();
  original.scene.traverse(object => {
    if (object.isMesh && effectiveVisible(object)) expected.add(sourceId(object));
  });
  const actual = new Set(importedMeshes.filter(item => effectiveVisible(item.object)).map(item => item.sourceId));
  const missing = [...expected].filter(id => !actual.has(id));
  const unexpected = [...actual].filter(id => !expected.has(id));
  return { original_visible_source_meshes: expected.size, blender_visible_source_meshes: actual.size,
    missing, unexpected, pass: !missing.length && !unexpected.length };
}

function helperContract() {
  // The same harness also supports the earlier unchanged extraction stage.
  // Prepared-scene interaction QA independently requires all helpers/9 clips.
  if (helpers.length === 0 && doorRigs.size === 0) return {
    pass: true, failures: [], stage: 'baseline', rooms: 0, collisions: 0,
    spawn_points: 0, cameras: 0, door_pivots: 0, door_clips: 0, hidden_helpers: 0,
  };
  const failures = [], roomHelpers = helpers.filter(object => object.userData.helper_kind === 'room');
  const collisionHelpers = helpers.filter(object => object.userData.helper_kind === 'collision');
  const spawnHelpers = helpers.filter(object => object.userData.helper_kind === 'spawn');
  const cameraHelpers = helpers.filter(object => object.userData.helper_kind === 'camera');
  const sourceColliders = original.manifest.runtime.colliders;
  const sourceObjects = new Map(); original.scene.traverse(object => { const id = sourceId(object); if (id) sourceObjects.set(id, object); });
  const labels = new Set(original.manifest.runtime.rooms.map(room => room[0]));
  if (roomHelpers.length !== labels.size) failures.push(`Room helper count ${roomHelpers.length}, expected ${labels.size}.`);
  const roomLabels = roomHelpers.map(object => object.userData.label);
  if (new Set(roomLabels).size !== roomLabels.length || roomLabels.some(label => !labels.has(label))) failures.push('Room helper labels differ from source rooms.');
  if (spawnHelpers.length !== 1 || semanticName(spawnHelpers[0]) !== 'spawn.default') failures.push('Expected one spawn.default helper.');
  const cameraNames = new Set(cameraHelpers.map(semanticName));
  for (const room of roomHelpers) if (!room.userData.room_id || !cameraNames.has(`cam.${room.userData.room_id}`)) failures.push(`Room camera missing for ${semanticName(room)}.`);
  if (collisionHelpers.length !== sourceColliders.length) failures.push(`Collision helper count ${collisionHelpers.length}, expected ${sourceColliders.length}.`);
  const seen = new Set(), active = [];
  const expectedActive = sourceColliders.flatMap((collider, index) => !collider.group_id || sourceObjects.get(collider.group_id)?.visible ? [index] : []);
  for (const object of helpers) {
    if (effectiveVisible(object)) failures.push(`Helper is visible: ${semanticName(object)}`);
    if (object.userData.viewer_hidden !== true) failures.push(`Helper lacks viewer_hidden=true: ${semanticName(object)}`);
  }
  for (const object of collisionHelpers) {
    const data = object.userData, index = data.source_collision_index;
    if (!Number.isInteger(index) || !sourceColliders[index] || seen.has(index)) { failures.push(`Invalid/duplicate collision index on ${semanticName(object)}`); continue; }
    seen.add(index);
    const expected = sourceColliders[index];
    let bounds;
    try { bounds = JSON.parse(data.source_bounds_json); } catch { failures.push(`Invalid collision bounds JSON on ${semanticName(object)}`); }
    if (!Array.isArray(bounds) || bounds.length !== 4 || bounds.some((value, i) => Math.abs(value - expected.bounds[i]) > 1e-9)) failures.push(`Collision bounds differ on ${semanticName(object)}`);
    if ((data.visibility_group_source_id || '') !== (expected.group_id || '')) failures.push(`Collision visibility group differs on ${semanticName(object)}`);
    if (data.collision_semantics !== 'horizontal_aabb_2d') failures.push(`Collision semantics missing on ${semanticName(object)}`);
    if (!Number.isInteger(data.active_style_mask)) failures.push(`Collision style mask missing on ${semanticName(object)}`);
    if (data.active_style_mask & (1 << state.style)) active.push(index);
  }
  active.sort((a, b) => a - b);
  if (JSON.stringify(active) !== JSON.stringify(expectedActive)) failures.push('Active collision indices differ from source runtime for this style.');
  return { pass: failures.length === 0, failures, rooms: roomHelpers.length, collisions: collisionHelpers.length,
    spawn_points: spawnHelpers.length, cameras: cameraHelpers.length,
    door_pivots: doorRigs.size, door_clips: doorActions.size,
    active_collision_indices: active, expected_active_collision_indices: expectedActive,
    hidden_helpers: helpers.length };
}

function renderRoundtrip() {
  roundtrip.scene.updateMatrixWorld(true);
  if (state.lighting === 'daylight') refinedLighting.render();
  else roundtrip.renderer.render(roundtrip.scene, roundtrip.cam);
}

async function ensureRefinedLighting() {
  if (refinedLighting) return;
  await loadScript(roundtrip.win, '/node_modules/three/examples/js/loaders/RGBELoader.js');
  const response = await fetch('/config/refined-lighting.json');
  if (!response.ok) throw new Error('Cannot load the persisted refined lighting configuration.');
  refinedLighting = await createRefinedLighting({ THREE: roundtrip.win.THREE, pane: roundtrip,
    meshes: importedMeshes, importedScene, config: await response.json(),
    tier: asset.tier || (assetId === 'master' ? 'desktop' : 'mobile') });
}

async function setLighting(mode) {
  if (mode === 'daylight') await ensureRefinedLighting();
  applyState({ lighting: mode });
  document.querySelector('#review-note').textContent = mode === 'daylight' ?
    'Original HTML remains on the left. Refined daylight on the right uses the saved lighting recipe, sky reflections, one shadowed sun and contact shading. Geometry and staging remain unchanged. Local QA; phone performance is unverified.' :
    'Both panes use original source lighting. Exported PBR maps retain independent detail UVs; this local review does not measure phone performance.';
  return refinedLighting?.report() || { mode: 'source' };
}

function renderBoth() { original.renderer.render(original.scene, original.cam); renderRoundtrip(); }

function refreshDoorControls() {
  const selected = doorActions.get(doorSelect.value);
  toggleDoor.textContent = selected?.progress > 0.5 ? 'Close selected door' : 'Open selected door';
  const changed = [...doorActions.values()].filter(door => door.progress < 0.999999).length;
  doorNote.textContent = changed ? `${changed} Blender door${changed === 1 ? '' : 's'} moved from the source-open pose. The original remains unchanged.` :
    'All Blender doors match their original open poses. Controls exercise the exported animation clips.';
}

function setDoorProgress(id, progress, { render = true, cancelAnimation = true } = {}) {
  const door = doorActions.get(id);
  if (!door) throw new Error(`Unknown door: ${id}`);
  if (!Number.isFinite(progress) || progress < 0 || progress > 1) throw new Error('Door progress must be between 0 and 1.');
  if (cancelAnimation) doorAnimationTokens.set(id, (doorAnimationTokens.get(id) || 0) + 1);
  door.action.enabled = true; door.action.paused = true;
  door.action.time = door.clip.duration * progress; door.progress = progress;
  mixer.update(0); roundtrip.scene.updateMatrixWorld(true);
  if (render) renderRoundtrip();
  refreshDoorControls();
  return { id, progress };
}

function resetDoors({ render = true } = {}) {
  for (const id of doorActions.keys()) setDoorProgress(id, 1, { render: false });
  if (render && roundtrip) renderRoundtrip();
}

function animateDoor(id, open) {
  const door = doorActions.get(id);
  if (!door) throw new Error(`Unknown door: ${id}`);
  const token = (doorAnimationTokens.get(id) || 0) + 1;
  doorAnimationTokens.set(id, token);
  const from = door.progress, to = open ? 1 : 0, began = performance.now();
  const duration = Math.max(1, door.clip.duration * Math.abs(to - from) * 1000);
  const step = now => {
    if (doorAnimationTokens.get(id) !== token) return;
    // A RAF timestamp can precede a click's performance.now() within the same
    // frame. Clamp both ends so that first callback cannot overshoot progress 1.
    const fraction = Math.max(0, Math.min(1, (now - began) / duration));
    setDoorProgress(id, from + (to - from) * fraction, { cancelAnimation: false });
    if (fraction < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

function doorInfo() {
  return [...doorRigs].map(([id, pivot]) => ({ id, pivot_name: semanticName(pivot),
    clip_name: doorActions.get(id)?.clip.name, duration: doorActions.get(id)?.clip.duration,
    progress: doorActions.get(id)?.progress, open_deg: pivot.userData.open_deg,
    source_component_ids: JSON.parse(pivot.userData.source_component_ids || '[]'),
    tracks: doorActions.get(id)?.clip.tracks.map(track => track.name) || [] }));
}

function sourceTransforms() {
  roundtrip.scene.updateMatrixWorld(true);
  return Object.fromEntries(importedMeshes.map(item => [item.sourceId, item.object.matrixWorld.toArray()]));
}

function sourceBounds(ids) {
  const T = roundtrip.win.THREE, wanted = new Set(ids), bounds = new Map();
  roundtrip.scene.updateMatrixWorld(true);
  const vertex = new T.Vector3();
  for (const item of importedMeshes) {
    if (!wanted.has(item.sourceId)) continue;
    const box = bounds.get(item.sourceId) || new T.Box3();
    const positions = item.object.geometry.getAttribute('position');
    for (let i = 0; i < positions.count; i++) box.expandByPoint(vertex.fromBufferAttribute(positions, i).applyMatrix4(item.object.matrixWorld));
    bounds.set(item.sourceId, box);
  }
  return Object.fromEntries([...bounds].map(([id, box]) => [id, { min: box.min.toArray(), max: box.max.toArray() }]));
}

function geometryContract() {
  const expected = original.manifest.nodes.filter(node => node.geometry);
  const measured = sourceBounds(expected.map(node => node.source_id));
  let maxBoundsErrorM = 0, triangles = 0;
  const failures = [];
  const triangleCounts = new Map();
  for (const item of importedMeshes) {
    const geometry = item.object.geometry;
    const count = (geometry.index ? geometry.index.count : geometry.getAttribute('position').count) / 3;
    triangleCounts.set(item.sourceId, (triangleCounts.get(item.sourceId) || 0) + count);
    triangles += count;
  }
  for (const node of expected) {
    const actual = measured[node.source_id];
    const errorM = actual ? Math.max(...['min', 'max'].flatMap(key => node.bounds_world[key].map((value, i) =>
      Math.abs(value - actual[key][i]) * roundtrip.manifest.units.meters_per_foot))) : Infinity;
    maxBoundsErrorM = Math.max(maxBoundsErrorM, errorM);
    if (errorM > 1e-4) failures.push(`${node.source_id}: bounds exceed 0.0001 m tolerance.`);
    if (triangleCounts.get(node.source_id) !== node.geometry.triangle_count) failures.push(`${node.source_id}: triangle count differs from source.`);
  }
  return { pass: failures.length === 0, failures, source_meshes: expected.length,
    imported_source_meshes: new Set(importedMeshes.map(item => item.sourceId)).size,
    triangles, expected_triangles: expected.reduce((total, node) => total + node.geometry.triangle_count, 0),
    max_bounds_error_m: maxBoundsErrorM, tolerance_m: 1e-4,
    scope: 'Source mesh identity, original-pose world bounds and per-source triangle counts. Full mesh/UV fingerprint validation is performed in Blender.' };
}

function materialStatistics() {
  const textureSlots = ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap', 'alphaMap', 'bumpMap'];
  const loadedMaterials = new Set(), activeMaterials = new Set();
  for (const { object } of importedMeshes) {
    for (const material of Array.isArray(object.material) ? object.material : [object.material]) {
      loadedMaterials.add(material);
      if (effectiveVisible(object)) activeMaterials.add(material);
    }
  }
  const textureSummary = materials => {
    const textures = new Set(), images = new Map();
    for (const material of materials) for (const slot of textureSlots) if (material[slot]) textures.add(material[slot]);
    let estimatedBytes = 0, unknownDimensions = 0;
    for (const texture of textures) {
      const image = texture.image || texture.source?.data;
      const width = image?.width || image?.videoWidth || 0, height = image?.height || image?.videoHeight || 0;
      if (!width || !height) unknownDimensions++;
      const bytes = Math.ceil(width * height * 4 * (texture.generateMipmaps ? 4 / 3 : 1));
      estimatedBytes += bytes;
      if (image && !images.has(image)) images.set(image, { width, height, estimated_rgba8_bytes_with_mips: bytes });
    }
    return { texture_instances: textures.size, unique_image_objects: images.size,
      unknown_dimension_textures: unknownDimensions,
      estimated_texture_instance_rgba8_bytes_with_mips: estimatedBytes,
      estimated_unique_image_rgba8_bytes_with_mips: [...images.values()].reduce((sum, image) => sum + image.estimated_rgba8_bytes_with_mips, 0),
      dimensions: [...images.values()].reduce((summary, image) => {
        const key = `${image.width}x${image.height}`; summary[key] = (summary[key] || 0) + 1; return summary;
      }, {}) };
  };
  const materialRecords = [...loadedMaterials].map(material => ({ name: material.name,
    source_id: material.userData?.source_id || null, source_material_id: material.userData?.source_material_id || null,
    material_upgrade_version: material.userData?.material_upgrade_version || null,
    material_profile: material.userData?.material_profile || null,
    roughness: material.roughness, metalness: material.metalness,
    slots: Object.fromEntries(textureSlots.filter(slot => material[slot]).map(slot => {
      const texture = material[slot], image = texture.image || texture.source?.data;
      return [slot, { width: image?.width || 0, height: image?.height || 0,
        repeat: texture.repeat.toArray(), offset: texture.offset.toArray(), rotation: texture.rotation,
        encoding: texture.encoding, generated_mipmaps: texture.generateMipmaps }];
    })) }));
  const renderer = roundtrip.renderer.info;
  const adapter = materialUvAdapter?.report() || null;
  const shaderErrors = (renderer.programs || []).filter(program => program.diagnostics?.runnable === false)
    .map(program => ({ name: program.name, diagnostics: program.diagnostics }));
  return { asset_id: assetId, style_id: original.manifest.styles[state.style].id,
    loaded_material_count: loadedMaterials.size, active_material_count: activeMaterials.size,
    loaded: textureSummary(loadedMaterials), active: textureSummary(activeMaterials), materials: materialRecords,
    uv_adapter: adapter, shader_errors: shaderErrors,
    renderer: { draw_calls: refinedLighting?.lastRender?.draw_calls ?? renderer.render.calls,
      triangles: refinedLighting?.lastRender?.triangles ?? renderer.render.triangles,
      points: renderer.render.points, lines: renderer.render.lines,
      draw_count_scope: 'Main rendered pass from three.js r128; excludes shadow-map passes and is not an FPS measurement.',
      qa_context_allocated_textures: renderer.memory.textures,
      memory_scope: 'QA context count includes original runtime textures/labels/shadows; asset estimates above isolate imported source meshes.' },
    estimate_caveat: 'RGBA8 plus full mip-chain estimates, not measured device VRAM. Texture-instance sum is conservative; unique-image sum is a lower-bound reference. Geometry, render targets, shadows, decoding, source QA duplication and driver overhead are additional.' };
}

function imageAlphaContract() {
  const inspect = image => {
    if (alphaCache.has(image)) return alphaCache.get(image);
    const width = image.width, height = image.height;
    if (!(width > 0 && height > 0)) throw new Error('Cannot inspect an unloaded material image.');
    const canvas = document.createElement('canvas'); canvas.width = width; canvas.height = height;
    const ctx = canvas.getContext('2d', { willReadFrequently: true }); ctx.drawImage(image, 0, 0);
    const data = ctx.getImageData(0, 0, width, height).data;
    const alpha = new Uint8Array(width * height);
    let min = 255, max = 0, nonopaque = 0;
    for (let pixel = 0; pixel < alpha.length; pixel++) {
      const value = data[pixel * 4 + 3]; alpha[pixel] = value;
      min = Math.min(min, value); max = Math.max(max, value); if (value < 255) nonopaque++;
    }
    const result = { width, height, min, max, nonopaque, alpha }; alphaCache.set(image, result); return result;
  };
  const checks = [], failures = [];
  let checkedMaps = 0;
  for (const [material, source] of materialSources) for (const slot of ['map', 'emissiveMap']) {
    if (!source[slot]?.image) continue;
    checkedMaps++;
    const expected = inspect(source[slot].image);
    if (!expected.nonopaque) continue;
    const actual = material[slot]?.image ? inspect(material[slot].image) : null;
    const comparison = compareTextureAlpha(expected, actual, source[slot].flipY, material[slot]?.flipY);
    const pass = !!actual?.nonopaque && (!comparison.same_dimensions || comparison.max_alpha_error === 0);
    const summary = value => value ? { width: value.width, height: value.height,
      alpha_min: value.min, alpha_max: value.max, nonopaque_pixels: value.nonopaque } : null;
    const check = { source_id: material.userData?.source_id, material: material.name, slot, pass,
      original: summary(expected), exported: summary(actual), source_flip_y: source[slot].flipY,
      exported_flip_y: material[slot]?.flipY, ...comparison };
    checks.push(check); if (!pass) failures.push(check);
  }
  return { pass: !failures.length, checked_material_maps: checkedMaps, nonopaque_source_maps: checks.length, failures, checks,
    scope: 'Original basecolor/emissive image alpha retained. Same-size images require identical alpha pixels after declared texture flipY orientation; resized images must retain nonopaque coverage.' };
}

styleSelect.addEventListener('change', () => applyState({ style: styleSelect.value }));
lightingSelect.addEventListener('change', async () => {
  try { await setLighting(lightingSelect.value); }
  catch (error) { status.textContent = error.message; status.classList.add('error'); console.error(error); }
});
contactSelect.addEventListener('change', () => applyState({ contactAO: contactSelect.value === 'on' }));
assetSelect.addEventListener('change', () => {
  const url = new URL(location.href); url.searchParams.set('asset', assetSelect.value); location.assign(url);
});
cameraSelect.addEventListener('change', () => applyState({ camera: cameraSelect.value }));
displaySelect.addEventListener('change', () => applyState({ display: displaySelect.value }));
doorSelect.addEventListener('change', refreshDoorControls);
toggleDoor.addEventListener('click', () => { const door = doorActions.get(doorSelect.value); if (door) animateDoor(doorSelect.value, door.progress <= 0.5); });
resetDoorButton.addEventListener('click', () => resetDoors());
let resizeTimer;
window.addEventListener('resize', () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(() => applyState(), 80); });

try {
  [original, roundtrip] = await Promise.all([
    waitForSource(document.querySelector('#original')),
    waitForSource(document.querySelector('#blender')),
  ]);
  manifestById = new Map(roundtrip.manifest.nodes.map(node => [node.source_id, node]));
  const orbit = original.manifest.runtime.camera.orbit;
  byPreset.get('doll').eye = [orbit.target[0] + orbit.radius * Math.sin(orbit.phi) * Math.sin(orbit.theta),
    orbit.radius * Math.cos(orbit.phi), orbit.target[2] + orbit.radius * Math.sin(orbit.phi) * Math.cos(orbit.theta)];
  byPreset.get('doll').target = [...orbit.target];
  status.textContent = `Source ready. Loading ${asset.label.toLowerCase()}…`;
  await loadRoundtrip();
  if (state.lighting === 'daylight') await ensureRefinedLighting();
  applyState();
  if (state.lighting === 'daylight') await setLighting('daylight');
  const helperSummary = helperContract();
  status.textContent = `Ready · ${counts.expected}/${counts.actual} source meshes · ${helperSummary.rooms} rooms · ${helperSummary.collisions} collision proxies · ${doorActions.size} door clips`;
  refreshDoorControls();
  Object.assign(window.__verification, { ready: true, setState: applyState, counts, inventory: visibilityInventory,
    helpers: helperContract, doors: doorInfo, setDoorProgress, resetDoors, sourceTransforms, sourceBounds,
    metersPerFoot: roundtrip.manifest.units.meters_per_foot, sourceSha256: original.manifest.source_sha256,
    geometry: geometryContract, materialStatistics, imageAlpha: imageAlphaContract,
    setLighting, renderBoth, lighting: () => refinedLighting?.report() || { mode: 'source' } });
} catch (error) {
  const message = error.message || String(error);
  status.textContent = message; status.classList.add('error');
  window.__verification.error = message;
  console.error(error);
}
