import * as T from 'three';
/** Bind only explicitly declared, independent native overlay door clips. */
export function createOverlayDoors(overlays,doors){
  const mixers=[];
  for(const overlay of overlays.values()){
    const specs=overlay.spec.animatedDoors||[],clips=overlay.animations||[];
    if(clips.length!==specs.length)throw new Error('Overlay animation inventory mismatch');
    if(!specs.length)continue;
    const mixer=new T.AnimationMixer(overlay.object);mixers.push(mixer);
    for(const spec of specs){
      const clip=clips.find(c=>c.name===spec.clip),pivots=[];
      overlay.object.traverse(o=>{if(!o.isMesh&&o.userData.door_id===spec.id)pivots.push(o);});
      const components=overlay.entries.filter(e=>e.object.userData.door_id===spec.id).map(e=>({...e,meta:{visible:true,styleMask:1,roof:false}}));
      if(!clip||pivots.length!==1||!components.length||doors.has(spec.id))throw new Error('Invalid overlay door '+spec.id);
      const action=mixer.clipAction(clip);action.setLoop(T.LoopOnce,1);action.clampWhenFinished=true;action.play();action.paused=true;action.time=0;
      doors.set(spec.id,{id:spec.id,clip,action,pivot:pivots[0],components,progress:0,target:0,defaultProgress:0,variantId:overlay.variantId,visibleVariantIds:overlay.spec.visibleVariantIds,mixer});
    }
    mixer.update(0);
  }
  return mixers;
}
