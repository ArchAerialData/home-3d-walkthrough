/** Compare retained geometry against the version-11 native export, without rendering. */
import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {parseGlb,accessorComponentBytes} from './optimize_detail_delivery.mjs';
const before=parseGlb(await readFile('build/patio/before-yard.glb')),after=parseGlb(await readFile('build/patio/patio-photo-assets.glb'));
const nodes=d=>new Map(d.json.nodes.filter(n=>n.mesh!==undefined).map(n=>[n.name,n]));
const old=nodes(before),now=nodes(after);let retained=0,accessors=0;
for(const [id,node]of old){
 if(id.startsWith('site.patio.fence_'))continue;
 assert.ok(now.has(id));const next=now.get(id);for(const f of ['translation','rotation','scale','matrix'])assert.deepEqual(node[f],next[f]);
 const a=before.json.meshes[node.mesh].primitives,b=after.json.meshes[next.mesh].primitives;assert.equal(a.length,b.length);
 for(let i=0;i<a.length;i++){
  for(const key of Object.keys(a[i].attributes)){assert.ok(accessorComponentBytes(before,a[i].attributes[key]).equals(accessorComponentBytes(after,b[i].attributes[key])),id+key);accessors++;}
  assert.ok(accessorComponentBytes(before,a[i].indices).equals(accessorComponentBytes(after,b[i].indices)));accessors++;
  assert.deepEqual(before.json.materials[a[i].material],after.json.materials[b[i].material]);
 }retained++;
}
assert.equal(retained,39);assert.equal(now.size,43);
const report={passed:true,retainedGroups:retained,exactAccessors:accessors,changedGroups:['fence_end','fence_back'],addedGroups:['fence_side','fence_front_return']};
await writeFile('build/patio/yard-retention.json',JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
