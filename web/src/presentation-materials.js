/** Native-authored material bindings; restore original material instances exactly. */
export function createPresentationMaterials(entries,batches,overlays,variants){
 const targets=[...entries.map(e=>e.object),...batches.map(b=>b.object)];
 const originals=new Map(targets.map(o=>[o,o.material]));
 let clones=[];
 function restore(){for(const[o,original]of originals)o.material=original;clones.forEach(m=>m.dispose());clones=[];}
 function apply(id){
  restore();const v=variants.find(v=>v.id===id);if(!v)return;
  const available=new Map([...overlays.values()].flatMap(o=>o.entries.map(e=>[e.object.material.userData.source_id,e.object.material])));
  const bindings=v.materialBindings||{},replacements=new Map();
  for(const original of new Set(originals.values())){
   const id=bindings[original.userData.source_id];if(!id)continue;
   const authored=available.get(id);if(!authored)throw new Error('Missing authored finish '+id);
   const material=authored.clone();material.side=original.side;
   // Keep the proven source PBR relief on compatible recolored surfaces.
   if(!/\.(tile|checker|rug|art)$/.test(id)){
    if(original.normalMap){material.normalMap=original.normalMap;material.normalScale.copy(original.normalScale);}
    if(original.roughnessMap)material.roughnessMap=original.roughnessMap;
    if(original.aoMap){material.aoMap=original.aoMap;material.aoMapIntensity=original.aoMapIntensity;}
   }
   for(const key of ['polygonOffset','polygonOffsetFactor','polygonOffsetUnits'])material[key]=original[key];
   replacements.set(original,material);clones.push(material);
  }
  for(const[o,original]of originals)o.material=replacements.get(original)||original;
 }
 return {apply,dispose:restore};
}
