import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {parseGlb,accessorComponentBytes} from './optimize_detail_delivery.mjs';
const before=parseGlb(await readFile('build/patio/before-storage-removal.glb'));
const after=parseGlb(await readFile('build/patio/patio-photo-assets.glb'));
const removed=['site.patio.folding_chairs_left','site.patio.folding_chairs_right','site.patio.folding_tables','site.patio.folded_recliners'];
const nodes=d=>new Map(d.json.nodes.filter(n=>n.mesh!==undefined).map(n=>[n.name,n]));
const old=nodes(before),now=nodes(after);
assert.deepEqual([...old.keys()].filter(id=>!removed.includes(id)).sort(),[...now.keys()].sort());
let accessors=0;
for(const [id,node]of now){
  const previous=old.get(id);for(const field of ['translation','rotation','scale','matrix'])assert.deepEqual(node[field],previous[field]);
  const a=before.json.meshes[previous.mesh].primitives,b=after.json.meshes[node.mesh].primitives;assert.equal(a.length,b.length);
  for(let i=0;i<a.length;i++){
    assert.deepEqual(Object.keys(a[i].attributes),Object.keys(b[i].attributes));
    for(const key of Object.keys(a[i].attributes)){
      assert.ok(accessorComponentBytes(before,a[i].attributes[key]).equals(accessorComponentBytes(after,b[i].attributes[key])),id+':'+key);accessors++;
    }
    assert.ok(accessorComponentBytes(before,a[i].indices).equals(accessorComponentBytes(after,b[i].indices)),id+':indices');accessors++;
    assert.deepEqual(before.json.materials[a[i].material],after.json.materials[b[i].material]);
  }
}
const result={passed:true,removed,retainedGroups:now.size,exactAccessors:accessors};
await writeFile('build/patio/removal-verification.json',JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result));
