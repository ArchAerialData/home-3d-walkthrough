import {readFile,writeFile,mkdir} from 'node:fs/promises';
const b=await readFile('web/public/assets/house-mobile.glb'),g=JSON.parse(b.subarray(20,20+b.readUInt32LE(12)));
const m=JSON.parse(await readFile('web/public/assets/scene-meta.json'));
const objects=g.nodes.filter(n=>n.mesh!==undefined&&n.extras?.source_id).map(n=>({id:n.extras.source_id,name:n.name,material:g.materials[g.meshes[n.mesh].primitives[0].material].extras.source_id,...m.meshStates.find(x=>x.id===n.extras.source_id)}));
await mkdir('build/bailey',{recursive:true});
await writeFile('build/bailey-inventory.json',JSON.stringify({materials:g.materials,objects}));
