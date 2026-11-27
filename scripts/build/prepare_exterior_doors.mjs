/** Stage only the independently verified, rig-bound exterior door supplement. */
import assert from 'node:assert/strict';
import {readFile,writeFile,copyFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {Matrix4,Vector3,Quaternion,Box3} from 'three';
import {parseGlb,accessorComponentBytes} from './optimize_detail_delivery.mjs';

const json=async p=>JSON.parse(await readFile(p));
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const check=async record=>{const bytes=await readFile(record.path);assert.equal(sha(bytes),record.sha256,record.path);assert.equal(bytes.length,record.bytes);return bytes;};
const config=await json('config/caillou-plan.json');
if(config.exteriorDoors!==true)throw new Error('Exterior door supplement must be explicitly enabled.');
const metadata=await json('web/public/assets/scene-meta.json'),proof=await json('build/caillou/exterior-doors.json'),saved=await json('build/caillou/exterior-doors-saved-report.json');
assert.equal(proof.passed,true);assert.equal(saved.passed,true);assert.equal(saved.blend_sha256,proof.blend.sha256);assert.deepEqual(saved.asset,proof.asset);
assert.equal(proof.house_sha256,metadata.caillouVerification.base_blend_sha256);assert.equal(sha(await readFile('source/blender/house.blend')),proof.house_sha256);
await check(proof.blend);const bytes=await check(proof.asset),doc=parseGlb(bytes),g=doc.json;
assert.ok(bytes.length<600000,'Door supplement exceeds the mobile delivery budget.');
const removed=[131,132,133,134,178].map(n=>`source.mesh.${String(n).padStart(6,'0')}`);
assert.deepEqual([...proof.replaces_source_ids].sort(),removed);assert.ok(removed.every(id=>metadata.meshStates.some(m=>m.id===id)));
const ids=['entry_1','entry_2','patio'].flatMap(door=>['wood','glass'].map(part=>`caillou.exterior.${door}.${part}`));
assert.equal(g.animations?.length||0,0);assert.equal(g.cameras?.length||0,0);assert.equal(g.materials.length,2);
const parents=new Map(),world=new Map();g.nodes.forEach((n,i)=>(n.children||[]).forEach(c=>{assert.ok(!parents.has(c));parents.set(c,i);}));
const matrix=i=>{if(world.has(i))return world.get(i);const n=g.nodes[i];
  const local=n.matrix?new Matrix4().fromArray(n.matrix):new Matrix4().compose(new Vector3().fromArray(n.translation||[0,0,0]),new Quaternion().fromArray(n.rotation||[0,0,0,1]),new Vector3().fromArray(n.scale||[1,1,1]));
  const result=parents.has(i)?new Matrix4().multiplyMatrices(matrix(parents.get(i)),local):local;world.set(i,result);return result;};
const objects=[],groups=[];
for(const[i,n]of g.nodes.entries()){
  assert.ok(!n.extras?.source_id&&!n.extensions?.KHR_lights_punctual);
  if(n.extras?.overlay_group_id)groups.push({node:n,index:i});
  if(n.mesh===undefined)continue;
  const id=n.extras?.overlay_id;assert.ok(ids.includes(id)&&!objects.some(o=>o.overlay_id===id));
  const primitives=g.meshes[n.mesh].primitives;assert.equal(primitives.length,1);const p=primitives[0];assert.equal(p.mode??4,4);
  const a=g.accessors[p.attributes.POSITION];assert.equal(a.type,'VEC3');assert.equal(a.componentType,5126);
  const data=accessorComponentBytes(doc,p.attributes.POSITION),box=new Box3(),point=new Vector3();
  for(let v=0;v<a.count;v++)box.expandByPoint(point.set(data.readFloatLE(v*12),data.readFloatLE(v*12+4),data.readFloatLE(v*12+8)).applyMatrix4(matrix(i)));
  const bounds={min:box.min.toArray(),max:box.max.toArray()},triangles=(p.indices===undefined?a.count:g.accessors[p.indices].count)/3;
  const authored=proof.objects.find(o=>o.overlay_id===id);assert.ok(authored);assert.equal(triangles,authored.triangles);
  for(const side of ['min','max'])for(let axis=0;axis<3;axis++)assert.ok(Math.abs(bounds[side][axis]-authored.bounds[side][axis])<1e-5);
  const material=g.materials[p.material],glass=id.endsWith('.glass');
  assert.equal(material.extras.source_id,glass?'mat.caillou.exterior_glass':'mat.caillou.exterior_wood');assert.equal(material.extras.overlay_material_id,material.extras.source_id);
  if(glass){assert.equal(material.alphaMode,'BLEND');const opacity=material.pbrMetallicRoughness.baseColorFactor[3];assert.ok(opacity>=.1&&opacity<=.25);assert.equal(n.extras.overlay_cast_shadow,false);}
  else assert.equal(material.alphaMode??'OPAQUE','OPAQUE');
  assert.ok(!material.extensions?.KHR_materials_transmission);
  objects.push({overlay_id:id,bounds,triangles,material_id:material.extras.source_id});
}
assert.equal(objects.length,6);assert.equal(groups.length,3);assert.equal(proof.rigs.length,3);
assert.deepEqual(proof.rigs.map(r=>r.doorId).sort(),['door.dining.1','door.entry.1','door.entry.2']);
for(const rig of proof.rigs){
  const found=groups.find(item=>item.node.extras.overlay_group_id===rig.groupId);assert.ok(found);
  assert.equal(found.node.extras.door_id,rig.doorId);assert.equal(found.node.extras.source_parent_id,rig.parentSourceId);
  assert.equal(rig.parentSourceId,`${rig.doorId}.pivot`);assert.equal(rig.meshIds.length,2);assert.ok(rig.meshIds.every(id=>ids.includes(id)));
  assert.ok(matrix(found.index).elements.every((v,i)=>Math.abs(v-rig.worldMatrix[i])<1e-5));
}
const variant=metadata.presentations.variants.find(v=>v.id==='caillou');assert.ok(variant);
variant.hideSourceIds=[...new Set([...variant.hideSourceIds,...removed])].sort();
variant.overlays.push({asset:'caillou_exterior_doors',replacesSourceIds:[],addedOverlayIds:ids,rigs:proof.rigs});
metadata.assets.overlays.caillou_exterior_doors={url:'caillou-exterior-doors.glb',bytes:bytes.length,sha256:sha(bytes)};
metadata.exteriorDoorVerification={sourceBlend:proof.blend,objects,rigs:proof.rigs,hiddenSourceIds:removed,reportSha256:sha(await readFile('build/caillou/exterior-doors.json'))};
await copyFile(proof.asset.path,'web/public/assets/caillou-exterior-doors.glb');
await writeFile('web/public/assets/scene-meta.json',JSON.stringify(metadata)+'\n');
await writeFile('build/caillou/exterior-doors-staging-report.json',JSON.stringify({passed:true,...metadata.exteriorDoorVerification,asset:metadata.assets.overlays.caillou_exterior_doors},null,2)+'\n');
console.log(JSON.stringify({passed:true,meshes:objects.length,hinges:proof.rigs.length,bytes:bytes.length,sha256:sha(bytes)}));
