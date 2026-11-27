import plan from './render-depth-plan.json' with {type:'json'};

/** Give proven coincident doorway/window reveal trim a tiny depth priority.
 * The original nodes, geometry, matrices, textures and materials are retained.
 * Sharing one cloned material preserves static batching and texture allocations.
 */
export function createDepthSeparation(entries,recipe=plan){
  const ids=new Set(recipe.sourceIds),byId=new Map(entries.map(entry=>[entry.id,entry])),records=[],clones=new Map();
  if(recipe.schema_version!==1||ids.size!==recipe.sourceIds.length||!ids.size
    ||recipe.polygonOffsetFactor!==-1||recipe.polygonOffsetUnits!==-2)throw new Error('Invalid depth separation plan.');
  // Validate every assignment before making any change.
  for(const id of ids){
    const entry=byId.get(id),material=entry?.object.material;
    if(!entry||!entry.object.isMesh||Array.isArray(material)||material.userData.source_id!==recipe.materialId
      ||material.transparent||material.opacity!==1||!material.depthTest||!material.depthWrite)
      throw new Error(`Depth separation source/material contract failed: ${id}`);
    records.push({id,object:entry.object,original:material});
  }
  for(const record of records){
    if(!clones.has(record.original)){
      const clone=record.original.clone();clone.name=`${record.original.name}.runtime_depth_priority`;
      clone.userData.runtime_depth_priority=true;clones.set(record.original,clone);
    }
    record.object.material=clones.get(record.original);
  }
  let enabled=false;
  function setEnabled(value){
    enabled=!!value;
    for(const[original,clone]of clones){
      clone.polygonOffset=enabled?true:original.polygonOffset;
      clone.polygonOffsetFactor=enabled?recipe.polygonOffsetFactor:original.polygonOffsetFactor;
      clone.polygonOffsetUnits=enabled?recipe.polygonOffsetUnits:original.polygonOffsetUnits;
    }
  }
  setEnabled(true);
  return{setEnabled,snapshot:()=>({enabled,sourceIds:[...ids],clonedMaterials:clones.size,
    polygonOffsetFactor:recipe.polygonOffsetFactor,polygonOffsetUnits:recipe.polygonOffsetUnits,
    geometryChanged:false,texturesDuplicated:false,scope:recipe.scope}),
    dispose(){for(const record of records)record.object.material=record.original;for(const clone of clones.values())clone.dispose();enabled=false;}};
}
