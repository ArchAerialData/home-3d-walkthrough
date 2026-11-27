import { Mesh, Vector3 } from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

/** Reversible render-only batching. Original nodes and geometry remain intact. */
export function createStaticBatches(scene,entries,excludedAncestorIds=new Set()){
  const groups=new Map(),batches=[],records=[];
  for(const entry of entries){
    const mesh=entry.object,material=mesh.material;
    let animated=false;for(let p=mesh;p;p=p.parent)if(p.userData.door_id||excludedAncestorIds.has(p.userData.source_id))animated=true;
    const fullCount=mesh.geometry.index?.count??mesh.geometry.attributes.position.count;
    if(animated||Array.isArray(material)||material.transparent||material.opacity<1||mesh.isSkinnedMesh||mesh.morphTargetInfluences||mesh.matrixWorld.determinant()<=0||
      mesh.geometry.drawRange.start!==0||mesh.geometry.drawRange.count<fullCount)continue;
    const attributes=Object.entries(mesh.geometry.attributes).map(([n,a])=>`${n}:${a.itemSize}:${a.normalized}:${a.array.constructor.name}`).sort().join('|');
    const key=[material.uuid,entry.meta.styleMask,entry.meta.roof,entry.meta.visible,mesh.castShadow,mesh.receiveShadow,
      mesh.renderOrder,mesh.frustumCulled,!!mesh.geometry.index,attributes].join('/');
    if(!groups.has(key))groups.set(key,[]);groups.get(key).push(entry);
  }
  let maximumError=0,sourceCount=0;
  for(const group of groups.values()){
    if(group.length<2)continue;
    const geometries=[],ranges=[];let indexStart=0,maxError=0;
    for(const entry of group){
      const mesh=entry.object,geometry=mesh.geometry.clone().applyMatrix4(mesh.matrixWorld);
      const before=mesh.geometry.attributes.position,after=geometry.attributes.position,p=new Vector3(),q=new Vector3();
      for(let i=0;i<before.count;i++){p.fromBufferAttribute(before,i).applyMatrix4(mesh.matrixWorld);q.fromBufferAttribute(after,i);
        maxError=Math.max(maxError,Math.abs(p.x-q.x),Math.abs(p.y-q.y),Math.abs(p.z-q.z));}
      const count=geometry.index?.count??after.count;
      ranges.push({source_id:entry.id,triangle_start:indexStart/3,triangles:count/3});indexStart+=count;geometries.push(geometry);
    }
    if(maxError>1e-4){geometries.forEach(g=>g.dispose());continue;}
    const combined=mergeGeometries(geometries,false);geometries.forEach(g=>g.dispose());
    if(!combined)continue;
    combined.computeBoundingBox();combined.computeBoundingSphere();
    const first=group[0],mesh=new Mesh(combined,first.object.material);
    mesh.name=`runtime.batch.${batches.length}`;mesh.castShadow=first.object.castShadow;mesh.receiveShadow=first.object.receiveShadow;
    mesh.renderOrder=first.object.renderOrder;mesh.frustumCulled=first.object.frustumCulled;
    mesh.userData.runtime_batch=true;mesh.userData.source_ranges=ranges;scene.add(mesh);
    for(const entry of group)entry.batch=mesh;
    batches.push({object:mesh,meta:first.meta,entries:group});
    records.push({name:mesh.name,source_ids:group.map(e=>e.id),triangles:indexStart/3,max_position_error_m:maxError});
    maximumError=Math.max(maximumError,maxError);sourceCount+=group.length;
  }
  return{batches,report:{pass:maximumError<=1e-4,source_ids_checked:sourceCount,batches:batches.length,
    max_position_error_m:maximumError,draw_call_reduction_when_all_styles_visible:sourceCount-batches.length,
    triangles:records.reduce((s,r)=>s+r.triangles,0),records},
    dispose(){for(const{object}of batches){scene.remove(object);object.geometry.dispose();}}};
}
