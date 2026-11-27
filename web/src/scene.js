import * as T from 'three';
import { createPresentationMaterials } from './presentation-materials.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { createStaticBatches } from './render-batching.js';
import { createDaylight } from './render-lighting.js';
import { createVehicle,drivingWorld } from './driving.js';
import { createPostRenderer } from './render-post.js';
import { createMaterialAudit } from './render-materials.js';
import { createVariantPlacements } from './placements.js';
import { applyClarityTextures } from './texture-clarity.js';
import { createDepthSeparation } from './render-depth.js';
import { bindOverlayRigs } from './overlay-rigs.js';
import { applyOverlayVisibility } from './overlay-visibility.js';
import { createOverlayDoors } from './overlay-doors.js';

const helperKinds=new Set(['room','collision','spawn','camera']);
const textureSlots=['map','normalMap','roughnessMap','metalnessMap','aoMap','emissiveMap','alphaMap'];
function sourceId(object){for(let p=object;p;p=p.parent)if(p.userData.source_id)return p.userData.source_id;return null;}
function ancestorHelper(object){for(let p=object;p;p=p.parent)if(helperKinds.has(p.userData.helper_kind))return true;return false;}
function effectiveVisible(object){for(let p=object;p;p=p.parent)if(!p.visible)return false;return true;}
function measuredBounds(object){
  const box=new T.Box3(),point=new T.Vector3(),positions=object.geometry.attributes.position;
  for(let i=0;i<positions.count;i++)box.expandByPoint(point.fromBufferAttribute(positions,i).applyMatrix4(object.matrixWorld));
  return{min:box.min.toArray(),max:box.max.toArray()};
}
export function resolvePresentation(metadata,value=metadata.presentations?.default??0){
  if(metadata.presentations?.singleDisplay===true){
    value=metadata.presentations.default;
    if(!metadata.presentations.variants?.some(item=>item.id===value))throw new Error('Single-display presentation requires a valid default variant.');
  }
  const variant=metadata.presentations?.variants?.find(item=>item.id===value)||null;
  const index=variant?variant.baseStyle:typeof value==='string'&&!/^[012]$/.test(value)?metadata.styles.findIndex(s=>s.id===value):Number(value);
  if(![0,1,2].includes(index)||!metadata.styles.some(s=>s.index===index))throw new Error('Unknown layout.');
  return{style:index,variant,value:variant?.id??String(index)};
}
export function initialPresentation(metadata,search){
  const params=new URLSearchParams(search),requested=params.get('style');
  const explicit=/^[012]$/.test(requested)||metadata.presentations?.variants?.some(v=>v.id===requested);
  const resolved=resolvePresentation(metadata,explicit?requested:undefined);
  const room=(metadata.rooms??metadata.navigation.rooms).find(item=>item.id===params.get('room'));
  return{...resolved,roomId:room?.id||'living',pose:!room?resolved.variant?.defaultWalkPose:null,mode:params.get('mode')==='orbit'?'orbit':'walk'};
}
export function presentationShareUrl(href,{value,roomId,mode,atDefaultPose=false}){
  const url=new URL(href);url.searchParams.set('style',String(value));url.searchParams.set('mode',mode);
  if(atDefaultPose)url.searchParams.delete('room');else url.searchParams.set('room',roomId||'living');
  return url.href;
}
export function validateOverlayModel(model,variant,sourceIds,spec={replacesSourceIds:variant.hideSourceIds}){
  const replacementIds=spec.replacesSourceIds||[],additionIds=spec.addedOverlayIds||[];
  const wanted=new Set(replacementIds),additions=new Set(additionIds),seen=new Set(),identities=new Set(),seenAdditions=new Set(),entries=[];
  if(wanted.size!==replacementIds.length||additions.size!==additionIds.length||(!wanted.size&&!additions.size)
    ||[...wanted].some(id=>!sourceIds.has(id)||!variant.hideSourceIds.includes(id)))throw new Error('Invalid overlay replacement source IDs.');
  model.updateMatrixWorld(true);
  const combined=new T.Box3();let triangles=0;
  model.traverse(object=>{
    if(object.isLight||object.isCamera||object.userData.source_id)throw new Error('Overlay must not add source identities, lights or cameras.');
    if(!object.isMesh)return;
    const id=object.userData.overlay_id,replaces=object.userData.replaces_source_id;
    if(!id||identities.has(id))throw new Error('Overlay mesh identity must occur exactly once.');
    if(replaces){if(!wanted.has(replaces)||seen.has(replaces)||additions.has(id))throw new Error('Overlay mesh replacement must occur exactly once.');seen.add(replaces);}
    else{if(!additions.has(id))throw new Error('Undeclared overlay addition.');seenAdditions.add(id);}
    if(!object.geometry.attributes.position||Array.isArray(object.material)||object.isSkinnedMesh)throw new Error('Unsupported overlay mesh.');
    const materialId=object.material.userData.overlay_material_id;
    if(!materialId||object.material.userData.source_id!==materialId||!materialId.startsWith(`mat.${variant.id}.`))throw new Error('Overlay material identity missing.');
    identities.add(id);const bounds=measuredBounds(object),count=(object.geometry.index?.count??object.geometry.attributes.position.count)/3;
    if(!Number.isInteger(count)||count<=0||[...bounds.min,...bounds.max].some(v=>!Number.isFinite(v)))throw new Error('Invalid overlay geometry.');
    combined.expandByPoint(new T.Vector3().fromArray(bounds.min));combined.expandByPoint(new T.Vector3().fromArray(bounds.max));triangles+=count;
    entries.push({id,object,replacesSourceId:replaces,triangles:count,bounds});
  });
  if(seen.size!==wanted.size||seenAdditions.size!==additions.size)throw new Error('Overlay replacement inventory mismatch.');
  return{entries,triangles,bounds:{min:combined.min.toArray(),max:combined.max.toArray()}};
}
/** Both untouched meshes and declared replacements use the same strict tolerance.
 * Only hash-verified, staged botanical IDs may have a different expected shape. */
export function validateSceneGeometry(entries,metadata){
  const overrides=metadata.botanicalOverrides||{},declared=Object.keys(overrides);
  if(declared.length!==(metadata.expected.botanicalMeshes||0))throw new Error('Botanical replacement inventory mismatch.');
  let triangles=0,maxBoundsError=0,maxUntouchedBoundsError=0,maxBotanicalBoundsError=0,botanicalMeshes=0;const baseBounds={};
  for(const entry of entries){
    const override=overrides[entry.id],isBotanical=!!override;
    if(!!entry.meta.botanical!==isBotanical)throw new Error(`Undeclared geometry replacement: ${entry.id}`);
    const actual=measuredBounds(entry.object),count=(entry.object.geometry.index?.count??entry.object.geometry.attributes.position.count)/3;
    baseBounds[entry.id]=actual;
    if(count!==entry.meta.triangles)throw new Error(`Source triangle contract failed: ${entry.id}`);
    if(override&&(override.triangles!==count||override.primitiveCount!==1))throw new Error(`Botanical triangle contract failed: ${entry.id}`);
    let error=0;for(const side of['min','max'])for(let i=0;i<3;i++){
      if(override&&entry.meta.bounds[side][i]!==override.bounds[side][i])throw new Error(`Botanical bounds metadata differs: ${entry.id}`);
      error=Math.max(error,Math.abs(actual[side][i]-entry.meta.bounds[side][i]));
    }
    if(!Number.isFinite(error)||error>1e-4)throw new Error(`Source geometry bounds contract failed: ${entry.id}`);
    triangles+=count;maxBoundsError=Math.max(maxBoundsError,error);
    if(isBotanical){botanicalMeshes++;maxBotanicalBoundsError=Math.max(maxBotanicalBoundsError,error);}
    else maxUntouchedBoundsError=Math.max(maxUntouchedBoundsError,error);
  }
  if(botanicalMeshes!==declared.length||triangles!==metadata.expected.triangles)throw new Error('Source geometry inventory/triangle contract failed.');
  if(botanicalMeshes&&triangles>=220000)throw new Error('Botanical triangle budget exceeded.');
  return{triangles,originalTriangles:metadata.expected.originalTriangles??triangles,maxBoundsError,maxUntouchedBoundsError,maxBotanicalBoundsError,botanicalMeshes,baseBounds};
}
async function fetchAsset(url,record,progress){
  const response=await fetch(url);if(!response.ok)throw new Error(`Asset unavailable (${response.status}): ${record.url}`);
  let buffer;
  if(response.body){const reader=response.body.getReader(),chunks=[];let received=0;for(;;){const{done,value}=await reader.read();if(done)break;chunks.push(value);received+=value.length;progress?.(received/record.bytes);}
    const all=new Uint8Array(received);let offset=0;for(const part of chunks){all.set(part,offset);offset+=part.length;}buffer=all.buffer;
  }else buffer=await response.arrayBuffer();
  if(buffer.byteLength!==record.bytes)throw new Error(`Asset byte count differs: ${record.url}`);
  if(!globalThis.crypto?.subtle)throw new Error('A secure browser context is required for asset integrity verification.');
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',buffer)),b=>b.toString(16).padStart(2,'0')).join('');
  if(hash!==record.sha256)throw new Error(`Asset integrity check failed: ${record.url}`);
  return buffer;
}

export async function loadScene({renderer,scene,onProgress=()=>{},assetBase='/assets/'}){
  const base=new URL(assetBase,location.href),response=await fetch(new URL('scene-meta.json',base));
  if(!response.ok)throw new Error('Scene metadata unavailable.');
  const metadata=await response.json();
  if(metadata.schema_version!==1||metadata.frame!=='gltf_meters_east_up_south')throw new Error('Unsupported scene metadata.');
  metadata.rooms??=metadata.navigation.rooms;
  const variants=metadata.presentations?.variants||[];
  const overlayPlans=variants.flatMap(variant=>(variant.overlays||[{asset:variant.asset,replacesSourceIds:variant.hideSourceIds}]).map(spec=>({variant,spec})));
  if(new Set(variants.map(v=>v.id)).size!==variants.length||new Set(overlayPlans.map(p=>p.spec.asset)).size!==overlayPlans.length)throw new Error('Duplicate presentation or overlay asset.');
  for(const{variant,spec}of overlayPlans){resolvePresentation(metadata,variant.id);if(!metadata.assets.overlays?.[spec.asset])throw new Error('Presentation overlay asset missing.');}
  const initialVariant=initialPresentation(metadata,location.search).variant?.id;
  const initialOverlays=overlayPlans.filter(p=>!p.variant.lazy||p.variant.id===initialVariant);
  onProgress(.01);
  const [modelBuffer,environmentBuffer,overlayBuffers,clarityImages]=await Promise.all([
    fetchAsset(new URL(metadata.assets.model.url,base),metadata.assets.model,f=>onProgress(.01+.86*Math.min(f,1))),
    fetchAsset(new URL(metadata.assets.environment.url,base),metadata.assets.environment),
    Promise.all(initialOverlays.map(async({variant,spec})=>({variant,spec,buffer:await fetchAsset(new URL(metadata.assets.overlays[spec.asset].url,base),metadata.assets.overlays[spec.asset])}))),
    Promise.all((metadata.clarity?.textures||[]).map(async record=>{
      const buffer=await fetchAsset(new URL(record.url,base),record);
      return[record.url,await createImageBitmap(new Blob([buffer]),{imageOrientation:'none',premultiplyAlpha:'none',colorSpaceConversion:'none'})];
    })),
  ]);
  onProgress(.89);
  const gltf=await new GLTFLoader().parseAsync(modelBuffer,base.href),model=gltf.scene;
  const byMeta=new Map(metadata.meshStates.map(m=>[m.id,m])),entries=[],helpers=[],materials=new Set(),pivots=new Map();
  model.traverse(object=>{
    if(object.isLight){object.visible=false;return;}
    if(helperKinds.has(object.userData.helper_kind)){helpers.push(object);object.visible=false;return;}
    if(object.userData.helper_kind==='door_pivot')pivots.set(object.userData.door_id,object);
    if(!object.isMesh){object.visible=true;return;}
    if(ancestorHelper(object)){object.visible=false;return;}
    const id=sourceId(object),meta=byMeta.get(id);if(!meta)throw new Error(`Unmapped scene mesh: ${object.name}`);
    object.castShadow=meta.castShadow;object.receiveShadow=meta.receiveShadow;object.renderOrder=meta.renderOrder;object.frustumCulled=meta.frustumCulled;
    entries.push({id,object,meta});
    for(const material of Array.isArray(object.material)?object.material:[object.material]){
      if(materials.has(material))continue;materials.add(material);
      Object.assign(material,metadata.materialFlags[material.userData.source_id]||{});
      for(const slot of textureSlots)if(material[slot])material[slot].anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());
      material.needsUpdate=true;
    }
  });
  const clarity=applyClarityTextures(materials,metadata.clarity?.textures||[],new Map(clarityImages),renderer.capabilities.getMaxAnisotropy());
  const sourceIds=new Set(entries.map(e=>e.id));
  if(sourceIds.size!==metadata.expected.sourceMeshes||sourceIds.size!==entries.length||metadata.meshStates.some(m=>!sourceIds.has(m.id)))throw new Error('Source mesh inventory mismatch.');
  scene.add(model);
  const overlays=new Map(),overlayMaterials=new Set();
  async function installOverlay({variant,spec,buffer}){
    const parsed=await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(buffer,base.href);
    if(parsed.animations.length!==(spec.animatedDoors||[]).length)throw new Error('Unexpected presentation animations.');
    const overlay=parsed.scene,verified=validateOverlayModel(overlay,variant,sourceIds,spec),localMaterials=new Set();
    for(const entry of verified.entries){
      entry.object.castShadow=entry.object.userData.overlay_cast_shadow!==false;entry.object.receiveShadow=true;
      const material=entry.object.material;localMaterials.add(material);overlayMaterials.add(material);
      const reuse=entry.object.userData.reuse_source_material;
      if(reuse){const original=[...materials].find(m=>m.userData.source_id===reuse);if(!original)throw new Error('Missing shared surface material');entry.object.material=original;}
      if(material.transparent)material.depthWrite=false;
      for(const slot of textureSlots)if(material[slot])material[slot].anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());
    }
    overlay.visible=false;scene.add(overlay);
    overlays.set(spec.asset,{...verified,spec,animations:parsed.animations,variantId:variant.id,object:overlay,asset:metadata.assets.overlays[spec.asset],audit:createMaterialAudit(localMaterials)});
  }
  for(const plan of overlayBuffers)await installOverlay(plan);
  const mixer=new T.AnimationMixer(model),doors=new Map();
  for(const clip of gltf.animations){
    const id=clip.name.replace(/\.open$/,'');if(!pivots.has(id))throw new Error(`Unknown animation: ${clip.name}`);
    const action=mixer.clipAction(clip);action.setLoop(T.LoopOnce,1);action.clampWhenFinished=true;action.play();action.paused=true;action.time=clip.duration;
    const components=entries.filter(e=>e.object.userData.door_id===id);
    doors.set(id,{id,clip,action,pivot:pivots.get(id),components,progress:1,target:1});
  }
  if(doors.size!==metadata.expected.doorClips||pivots.size!==doors.size)throw new Error('Door rig inventory mismatch.');
  const overlayMixers=createOverlayDoors(overlays,doors);
  function evaluateDoors(){mixer.update(0);overlayMixers.forEach(m=>m.update(0));scene.updateMatrixWorld(true);}
  mixer.update(0);scene.updateMatrixWorld(true);
  const overlayRigs=bindOverlayRigs(overlays,pivots);scene.updateMatrixWorld(true);
  const vehicle=metadata.vehicleRig?createVehicle(overlays.get('caillou_lexus'),metadata.vehicleRig,null,drivingWorld(metadata)):null;
  const geometry=validateSceneGeometry(entries,metadata),{triangles,originalTriangles,maxBoundsError}=geometry;
  const baseTransforms=Object.fromEntries(entries.map(entry=>[entry.id,entry.object.matrixWorld.toArray()]));
  const placements=createVariantPlacements(model,entries,variants,metadata.units.meters_per_foot);
  const hdr=new HDRLoader().createDataTexture(environmentBuffer),pmrem=new T.PMREMGenerator(renderer);
  const environment=pmrem.fromEquirectangular(hdr);hdr.dispose();pmrem.dispose();
  const lighting=createDaylight(renderer,scene,metadata,environment.texture,entries);
  const depthSeparation=createDepthSeparation(entries);
  const batching=createStaticBatches(scene,entries,new Set([...metadata.fanIds,...variants.flatMap(v=>v.hideSourceIds),...placements.excludedSourceIds]));
  const presentationMaterials=createPresentationMaterials(entries,batching.batches,overlays,variants);
  const post=createPostRenderer(renderer,scene,metadata.lighting.recipe.contact_ao,metadata.units.meters_per_foot);
  let style=0,mode='walk',variant=null,replacedIds=new Set();
  const baseVisible=meta=>meta.visible&&!!(meta.styleMask&(1<<style))&&(!meta.roof||mode==='walk');
  const visible=meta=>baseVisible(meta)&&!replacedIds.has(meta.id);
  function applyVisibility(){
    for(const entry of entries)entry.object.visible=!entry.batch&&visible(entry.meta);
    for(const batch of batching.batches)batch.object.visible=visible(batch.meta);
    applyOverlayVisibility(overlays,variant?.id,mode);
    overlayRigs.setVisibility();
    helpers.forEach(h=>{h.visible=false;});lighting.setVisibility(style,mode);scene.updateMatrixWorld(true);
    renderer.shadowMap.needsUpdate=true;
  }
  function evictLazy(except){
    for(const[id,overlay]of overlays){
      if(!variants.find(v=>v.id===overlay.variantId)?.lazy||overlay.variantId===except)continue;
      if(overlay.animations.length||overlay.spec.rigs?.length)throw new Error('Lazy overlays must be static');
      scene.remove(overlay.object);
      const local=new Set(overlay.entries.map(e=>e.object.material)),textures=new Set([...local].flatMap(m=>textureSlots.map(s=>m[s]).filter(Boolean)));
      const images=new Set([...textures].map(t=>t.image));
      for(const g of new Set(overlay.entries.map(e=>e.object.geometry)))g.dispose();
      for(const m of local){m.dispose();overlayMaterials.delete(m);}
      textures.forEach(t=>t.dispose());images.forEach(i=>i?.close?.());overlays.delete(id);
    }
  }
  let selectionRevision=0;
  async function setStyle(value){
    const revision=++selectionRevision,resolved=resolvePresentation(metadata,value);
    for(const plan of overlayPlans.filter(p=>p.variant.id===resolved.variant?.id))if(!overlays.has(plan.spec.asset)){
      const record=metadata.assets.overlays[plan.spec.asset];
      await installOverlay({...plan,buffer:await fetchAsset(new URL(record.url,base),record)});
    }
    if(revision!==selectionRevision)return style;
    style=resolved.style;variant=resolved.variant;
    replacedIds=new Set(variant?.hideSourceIds||[]);placements.apply(variant?.id);presentationMaterials.apply(variant?.id);
    evictLazy(variant?.id);applyVisibility();return style;
  }
  function setMode(value){if(!['walk','orbit'].includes(value))throw new Error('Unknown view mode.');mode=value;applyVisibility();return mode;}
  function setDoorProgress(id,progress){const door=doors.get(id);if(!door||!Number.isFinite(progress))return false;
    door.progress=Math.max(0,Math.min(1,progress));door.target=door.progress;door.action.time=door.clip.duration*door.progress;evaluateDoors();renderer.shadowMap.needsUpdate=true;return true;}
  function setDoorTarget(id,value){const d=doors.get(id);if(!d)return false;d.target=value?1:0;return true;}
  function roamingDoors(){return [...doors.values()].filter(d=>!d.variantId&&d.components.some(e=>baseVisible(e.meta))).map(d=>({id:d.id,progress:d.progress,target:d.target,position:d.pivot.getWorldPosition(new T.Vector3()).toArray()}));}
  function toggleDoor(hit){const id=typeof hit==='string'?hit:hit?.id||hit?.doorId||hit?.object?.userData?.door_id,door=doors.get(id);if(!door)return false;
    door.target=door.target>.5?0:1;return{id,open:door.target>.5};}
  function update(dt){let changed=false;for(const door of doors.values())if(door.progress!==door.target){const step=Math.min(Math.max(dt,0),.1)/door.clip.duration;
    door.progress=door.target>door.progress?Math.min(door.target,door.progress+step):Math.max(door.target,door.progress-step);door.action.time=door.clip.duration*door.progress;changed=true;}
    if(changed){evaluateDoors();renderer.shadowMap.needsUpdate=true;}}
  function resetDoors(){for(const [id,door] of doors)setDoorProgress(id,door.defaultProgress??1);}
  function raycastDoor(raycaster){
    const objects=[...entries.filter(e=>!e.batch&&e.object.visible).map(e=>e.object),...batching.batches.filter(b=>b.object.visible).map(b=>b.object),
      ...[...overlays.values()].filter(o=>o.object.visible).flatMap(o=>o.entries.filter(e=>effectiveVisible(e.object)).map(e=>e.object))];
    const hit=raycaster.intersectObjects(objects,false)[0];if(!hit||(mode==='walk'&&hit.distance>3))return null;
    const id=hit.object.userData.door_id,door=doors.get(id);return door?{...hit,id,doorId:id,open:door.progress>.5,progress:door.progress,sourceId:sourceId(hit.object)}:null;
  }
  function getDoorObstacles(){
    const obstacles=[],k=metadata.units.meters_per_foot;
    for(const door of doors.values())for(const entry of door.components){if((door.variantId&&!(door.visibleVariantIds||[door.variantId]).includes(variant?.id))||entry.object.userData.door_component!=='leaf'||!baseVisible(entry.meta))continue;
      const mesh=entry.object;mesh.geometry.computeBoundingBox();const box=mesh.geometry.boundingBox,c=box.getCenter(new T.Vector3()),size=box.getSize(new T.Vector3());
      const e=mesh.matrixWorld.elements,spanX=size.x*Math.hypot(e[0],e[2]),spanZ=size.z*Math.hypot(e[8],e[10]);
      const axis=spanX>spanZ?'x':'z',short=axis==='x'?'z':'x',a=c.clone(),b=c.clone(),edge=c.clone();a[axis]=box.min[axis];b[axis]=box.max[axis];edge[short]+=size[short]/2;
      a.applyMatrix4(mesh.matrixWorld);b.applyMatrix4(mesh.matrixWorld);edge.applyMatrix4(mesh.matrixWorld);c.applyMatrix4(mesh.matrixWorld);
      obstacles.push({id:door.id,a:[-a.z/k,a.x/k],b:[-b.z/k,b.x/k],halfThickness:Math.hypot(edge.x-c.x,edge.z-c.z)/k,enabled:true});
    }return obstacles;
  }
  function sourceTransforms(){model.updateMatrixWorld(true);return Object.fromEntries(entries.map(e=>[e.id,e.object.matrixWorld.toArray()]));}
  function sourceBounds(ids){model.updateMatrixWorld(true);const wanted=ids?new Set(ids):null;return Object.fromEntries(entries.filter(e=>!wanted||wanted.has(e.id)).map(e=>[e.id,measuredBounds(e.object)]));}
  function snapshot(){const active=entries.filter(e=>effectiveVisible(e.batch||e.object)),postState=post.snapshot();
    const visibilityMismatches=entries.filter(e=>visible(e.meta)!==effectiveVisible(e.batch||e.object)).map(e=>e.id);
    const sourceColliders=metadata.navigation.colliders.filter(c=>(c.style_mask&(1<<style))&&!(variant?.excludedSourceColliderIndices||[]).includes(c.source_index)).map(c=>c.source_index),
      additionalColliders=[...(variant?.placementOverrides||[]).flatMap(item=>item.additionalColliders||[]),...(variant?.additionalColliders||[])].filter(c=>c.style_mask&(1<<style)).map(c=>{if(c.id!=='caillou.lexus'||!vehicle)return c;const [x0,x1,z0,z1]=vehicle.bounds(),k=metadata.units.meters_per_foot;return {...c,bounds:[-z1/k,-z0/k,x0/k,x1/k]};});
    return{mode,style,styleId:metadata.styles[style].id,variant:variant?.id||null,presentationId:variant?.id||String(style),singleDisplay:metadata.presentations?.singleDisplay===true,
      variantReplacement:{active:!!variant,hiddenSourceIds:entries.filter(e=>baseVisible(e.meta)&&replacedIds.has(e.id)).map(e=>e.id).sort(),
        overlays:[...overlays].map(([id,overlay])=>({id,loaded:true,visible:effectiveVisible(overlay.object),asset:overlay.asset,
          meshes:overlay.entries.map(e=>({id:e.id,replacesSourceId:e.replacesSourceId,materialId:e.object.material.userData.source_id,visible:effectiveVisible(e.object),triangles:e.triangles,bounds:e.bounds,currentBounds:measuredBounds(e.object)})),
          triangles:overlay.triangles,bounds:overlay.bounds}))},
      visibleSourceIds:active.map(e=>e.id).sort(),activeColliders:sourceColliders,activeAdditionalColliders:structuredClone(additionalColliders),
      overlayRigs:overlayRigs.snapshot(),doorObstacles:getDoorObstacles(),
      activeColliderIds:[...sourceColliders,...additionalColliders.map(c=>c.id)],variantTransforms:placements.snapshot(),
      sourceMeshes:entries.length,sourceTriangles:triangles,originalSourceTriangles:originalTriangles,botanicalMeshes:geometry.botanicalMeshes,visibleTriangles:active.reduce((s,e)=>s+e.meta.triangles,0),
      presentationMeshCount:active.length+[...overlays.values()].filter(o=>o.object.visible).reduce((sum,o)=>sum+o.entries.length,0),
      presentationTriangles:active.reduce((sum,e)=>sum+e.meta.triangles,0)+[...overlays.values()].filter(o=>o.object.visible).reduce((sum,o)=>sum+o.triangles,0),
      sourceGeometry:{pass:maxBoundsError<=1e-4,max_bounds_error_m:maxBoundsError,untouched_meshes:entries.length-geometry.botanicalMeshes,
        botanical_meshes:geometry.botanicalMeshes,max_untouched_bounds_error_m:geometry.maxUntouchedBoundsError,max_botanical_bounds_error_m:geometry.maxBotanicalBoundsError,
        scope:'Imported base geometry before presentation placement overrides. Current authorized translations are reported in variantTransforms.'},assets:metadata.assets,assetIntegrityVerified:true,
      botanicalGeometry:entries.filter(e=>e.meta.botanical).map(e=>({id:e.id,kind:metadata.botanicalOverrides[e.id].kind,
        triangles:(e.object.geometry.index?.count??e.object.geometry.attributes.position.count)/3,
        materialId:e.object.material.userData.source_id,vertexColors:e.object.material.vertexColors,
        colorAttribute:!!e.object.geometry.attributes.color,uvAttribute:!!e.object.geometry.attributes.uv,normalAttribute:!!e.object.geometry.attributes.normal})),
      visibility:{pass:visibilityMismatches.length===0,mismatchedSourceIds:visibilityMismatches,scope:'Actual render representative and full ancestor visibility, compared with authoritative source style/roof membership.'},
      hiddenHelpers:helpers.length,visibleHelpers:helpers.filter(h=>h.visible).map(h=>h.name),
      doors:[...doors.values()].map(d=>({id:d.id,progress:d.progress,target:d.target,open:d.progress>.5,sourceIds:d.components.map(e=>e.id)})),
      batching:batching.report,lighting:lighting.snapshot(),post:postState,renderStats:postState.renderStats,clarity,depthSeparation:depthSeparation.snapshot(),
      upgradedMaterials:[...materials].filter(m=>m.userData.material_upgrade_version===1).map(m=>({id:m.userData.source_id,profile:m.userData.material_profile,
        normalScale:m.normalScale.toArray(),roughness:m.roughness,metalness:m.metalness,slots:Object.fromEntries(textureSlots.filter(s=>m[s]).map(s=>{if(m[s].matrixAutoUpdate)m[s].updateMatrix();return[s,{channel:m[s].channel,colorSpace:m[s].colorSpace,matrix:m[s].matrix.toArray(),width:m[s].image.width,height:m[s].image.height}];}))}))};
  }
  // Validate the authored reference pose first, then apply requested runtime
  // starting positions. Reset View restores these exterior doors to closed too.
  for(const id of ['door.entry.1','door.entry.2','door.dining.1']){
    const door=doors.get(id);if(door){door.defaultProgress=0;setDoorProgress(id,0);}
  }
  applyVisibility();onProgress(.99);
  return{metadata,model,vehicle,roamingDoors,setDoorTarget,setStyle,setMode,setTimeOfDay:lighting.setTimeOfDay,update,toggleDoor,raycastDoor,resetDoors,setDoorProgress,getDoorObstacles,sourceTransforms,sourceBounds,snapshot,materialAudit:createMaterialAudit(materials),
    sourceBaseTransforms:()=>structuredClone(baseTransforms),sourceBaseBounds:()=>structuredClone(geometry.baseBounds),
    overlayMaterialAudit:id=>{const overlay=overlays.get(id);if(!overlay)throw new Error('Unknown presentation overlay.');return overlay.audit();},
    render:camera=>post.render(camera),resize:()=>post.resize(),setContactShading:enabled=>post.setEnabled(enabled),setDepthSeparation:enabled=>depthSeparation.setEnabled(enabled),
    dispose(){presentationMaterials.dispose();placements.restore();overlayRigs.dispose();batching.dispose();depthSeparation.dispose();post.dispose();lighting.dispose();scene.remove(model);scene.environment=null;environment.dispose();
      const allMaterials=new Set([...materials,...overlayMaterials]),geometries=new Set([...entries.map(e=>e.object.geometry),...[...overlays.values()].flatMap(o=>o.entries.map(e=>e.object.geometry))]),
        textures=new Set([...allMaterials].flatMap(m=>textureSlots.map(s=>m[s]).filter(Boolean)));
      for(const overlay of overlays.values())scene.remove(overlay.object);
      geometries.forEach(g=>g.dispose());allMaterials.forEach(m=>m.dispose());textures.forEach(t=>{t.dispose();t.image?.close?.();});overlayMixers.forEach(m=>{m.stopAllAction();m.uncacheRoot(m.getRoot());});mixer.stopAllAction();mixer.uncacheRoot(model);}};
}
