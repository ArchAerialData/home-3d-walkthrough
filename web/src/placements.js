import {Box3,Matrix4,Vector3} from 'three';

const maximumError=(a,b)=>Math.max(...a.map((value,index)=>Math.abs(value-b[index])));
const boundsError=(a,b)=>Math.max(...['min','max'].map(side=>maximumError(a[side],b[side])));
const descendant=(object,root)=>{for(let p=object;p;p=p.parent)if(p===root)return true;return false;};
function boundsOf(entries){
  const box=new Box3(),point=new Vector3();
  for(const{object}of entries){const positions=object.geometry.attributes.position;
    for(let i=0;i<positions.count;i++)box.expandByPoint(point.fromBufferAttribute(positions,i).applyMatrix4(object.matrixWorld));}
  return{min:box.min.toArray(),max:box.max.toArray()};
}
const validBounds=b=>b&&['min','max'].every(side=>Array.isArray(b[side])&&b[side].length===3&&b[side].every(Number.isFinite));

/** Apply authored world translations without changing source geometry or local
 * component transforms. Every variant switch first restores the immutable base. */
export function createVariantPlacements(model,entries,variants,metersPerFoot){
  if(!(metersPerFoot>0))throw new Error('Placement units missing.');
  const nodes=new Map(),roots=new Map(),plans=new Map();model.updateMatrixWorld(true);
  model.traverse(object=>{if(object.userData.source_id)nodes.set(object.userData.source_id,object);});
  for(const variant of variants){
    const records=[];
    for(const override of variant.placementOverrides||[]){
      const root=nodes.get(override.rootSourceId),delta=override.translation;
      // Authored Bailey fruit bowls may rise up to 2 cm onto their new tables.
      const tabletopLift=variant.id?.startsWith('bailey_v')&&[764,765,766,767,768,1300,1301,1302,1303,1304,1768,1769,1770,1771,1772].includes(Number(override.rootSourceId?.split('.').at(-1)))&&delta?.[1]>=0&&delta[1]<=.02;
      if(!root||!Array.isArray(delta)||delta.length!==3||!delta.every(Number.isFinite)
        ||(Math.abs(delta[1])>1e-8&&!tabletopLift)||Math.hypot(...delta)<1e-8)throw new Error('Invalid authored placement translation.');
      if(override.colliderOverrides?.length)throw new Error('Source collider replacements require a separate placement contract.');
      const affected=entries.filter(entry=>descendant(entry.object,root)),ids=affected.map(entry=>entry.id).sort();
      if(!affected.length||JSON.stringify(ids)!==JSON.stringify([...override.meshSourceIds].sort())||new Set(override.meshSourceIds).size!==ids.length)
        throw new Error('Placement descendant inventory differs.');
      const originalBounds=boundsOf(affected),translated={min:originalBounds.min.map((v,i)=>v+delta[i]),max:originalBounds.max.map((v,i)=>v+delta[i])};
      if(!validBounds(override.originalBounds)||!validBounds(override.bounds)||boundsError(originalBounds,override.originalBounds)>1e-4
        ||boundsError(translated,override.bounds)>1e-4)throw new Error('Placement bounds differ from the authored translation.');
      const footprint=[-translated.max[2]/metersPerFoot,-translated.min[2]/metersPerFoot,translated.min[0]/metersPerFoot,translated.max[0]/metersPerFoot];
      for(const collider of override.additionalColliders||[]){
        if(typeof collider.id!=='string'||!collider.id||collider.style_mask!==(1<<variant.baseStyle)||!Array.isArray(collider.bounds)||collider.bounds.length!==4
          ||!collider.bounds.every(Number.isFinite)||maximumError(collider.bounds,footprint)>1e-4||collider.source_index!==undefined)
          throw new Error('Placement collision footprint differs from its geometry.');
      }
      if(!roots.has(root))roots.set(root,{root,local:root.matrix.clone(),world:root.matrixWorld.clone(),autoUpdate:root.matrixAutoUpdate});
      records.push({override,root,affected,originalBounds,baseWorlds:new Map(affected.map(entry=>[entry.id,entry.object.matrixWorld.toArray()]))});
    }
    if(new Set(records.map(record=>record.root)).size!==records.length)throw new Error('Duplicate placement root.');
    const colliderIds=records.flatMap(record=>(record.override.additionalColliders||[]).map(c=>c.id));
    if(new Set(colliderIds).size!==colliderIds.length)throw new Error('Duplicate placement collider.');
    plans.set(variant.id,records);
  }
  const allRoots=[...roots.keys()];
  for(let i=0;i<allRoots.length;i++)for(let j=i+1;j<allRoots.length;j++)if(descendant(allRoots[i],allRoots[j])||descendant(allRoots[j],allRoots[i]))
    throw new Error('Nested placement roots are not supported.');
  let active=[];
  function restore(){
    for(const record of roots.values()){record.root.matrix.copy(record.local);record.root.matrixAutoUpdate=record.autoUpdate;record.root.matrixWorldNeedsUpdate=true;}
    model.updateMatrixWorld(true);active=[];
  }
  function apply(variantId){
    restore();active=plans.get(variantId)||[];
    for(const record of active){const base=roots.get(record.root),world=new Matrix4().makeTranslation(...record.override.translation).multiply(base.world);
      record.root.matrixAutoUpdate=false;
      record.root.matrix.copy(record.root.parent?record.root.parent.matrixWorld.clone().invert().multiply(world):world);
      record.root.matrixWorldNeedsUpdate=true;
    }
    model.updateMatrixWorld(true);
  }
  function snapshot(){return{active:active.length>0,overrides:active.map(record=>({rootSourceId:record.override.rootSourceId,
    meshSourceIds:[...record.override.meshSourceIds],translation:[...record.override.translation],originalBounds:record.originalBounds,bounds:boundsOf(record.affected),
    baseRootMatrix:roots.get(record.root).world.toArray(),currentRootMatrix:record.root.matrixWorld.toArray(),
    changedSourceIds:record.affected.filter(entry=>maximumError(entry.object.matrixWorld.toArray(),record.baseWorlds.get(entry.id))>1e-8).map(entry=>entry.id).sort(),
    additionalColliders:structuredClone(record.override.additionalColliders||[])}))};}
  return{apply,restore,snapshot,excludedSourceIds:[...roots.keys()].map(root=>root.userData.source_id)};
}
