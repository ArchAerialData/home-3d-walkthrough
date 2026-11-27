import {Matrix4} from 'three';

/** Attach authored world-space supplements to existing hinges at their verified
 * reference pose. Original door components retain all animation/collision data. */
export function bindOverlayRigs(overlays,pivots){
  const bindings=[];
  for(const overlay of overlays.values())for(const spec of overlay.spec.rigs||[]){
    const pivot=pivots.get(spec.doorId);let group=null;
    overlay.object.traverse(object=>{if(object.userData.overlay_group_id===spec.groupId){if(group)throw new Error('Duplicate overlay rig group.');group=object;}});
    if(!pivot||!group||group.userData.source_parent_id!==spec.parentSourceId||group.userData.door_id!==spec.doorId)
      throw new Error('Overlay hinge binding differs from its authored contract.');
    const meshes=[];group.traverse(object=>{if(object.isMesh)meshes.push(object);});
    if(JSON.stringify(meshes.map(o=>o.userData.overlay_id).sort())!==JSON.stringify([...spec.meshIds].sort()))throw new Error('Overlay rig mesh inventory differs.');
    const world=group.matrixWorld.clone();
    const reference=spec.worldMatrix;
    if(!Array.isArray(reference)||reference.length!==16||world.elements.some((v,i)=>Math.abs(v-reference[i])>1e-5))throw new Error('Overlay reference matrix differs.');
    const local=new Matrix4().copy(pivot.matrixWorld).invert().multiply(world);
    pivot.add(group);group.matrixAutoUpdate=false;group.matrix.copy(local);group.matrixWorldNeedsUpdate=true;
    for(const mesh of meshes)mesh.userData.door_id=spec.doorId;
    bindings.push({overlay,spec,pivot,group,meshes,referenceWorld:world.toArray()});
  }
  return{
    setVisibility(){for(const row of bindings)row.group.visible=row.overlay.object.visible;},
    snapshot:()=>bindings.map(row=>({groupId:row.spec.groupId,doorId:row.spec.doorId,parentSourceId:row.spec.parentSourceId,
      meshIds:row.meshes.map(o=>o.userData.overlay_id),visible:row.group.visible,referenceWorld:row.referenceWorld,currentWorld:row.group.matrixWorld.toArray()})),
    dispose(){for(const row of bindings)row.group.removeFromParent();},
  };
}
