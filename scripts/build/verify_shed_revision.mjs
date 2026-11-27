import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {parseGlb,accessorComponentBytes} from './optimize_detail_delivery.mjs';
const before=parseGlb(await readFile('build/patio/before-shed.glb')),after=parseGlb(await readFile('build/patio/patio-photo-assets.glb'));
const nodes=d=>new Map(d.json.nodes.filter(n=>n.mesh!==undefined).map(n=>[n.name,n]));
const old=nodes(before),now=nodes(after);let retained=0;
assert.ok(!now.has('site.patio.chainlink'));assert.ok(now.has('site.patio.shed_walkway'));assert.equal(now.size,43);
for(const [id,node]of old){
 if(id==='site.patio.chainlink')continue;
 const next=now.get(id);assert.ok(next);
 const a=before.json.meshes[node.mesh].primitives,b=after.json.meshes[next.mesh].primitives;assert.equal(a.length,b.length);
 for(let i=0;i<a.length;i++){
  for(const key of Object.keys(a[i].attributes)){
   const x=accessorComponentBytes(before,a[i].attributes[key]),y=accessorComponentBytes(after,b[i].attributes[key]);
   if(id==='site.patio.shed'&&key==='POSITION'){
    assert.equal(x.length,y.length);
    for(let p=0;p<x.length;p+=4){const expected=p%12===8?-.66:0;assert.ok(Math.abs(y.readFloatLE(p)-x.readFloatLE(p)-expected)<2e-6);}
   }else if(id==='site.patio.shed'&&key==='NORMAL'){
    // Recomputed normals on millimetre roof rods vary after float32 translation.
    assert.equal(x.length,y.length);for(let p=0;p<x.length;p+=4)assert.ok(Math.abs(y.readFloatLE(p)-x.readFloatLE(p))<.0003);
   }else assert.ok(x.equals(y),id+key);
  }
  assert.ok(accessorComponentBytes(before,a[i].indices).equals(accessorComponentBytes(after,b[i].indices)));
  assert.deepEqual(before.json.materials[a[i].material],after.json.materials[b[i].material]);
 }if(id!=='site.patio.shed')retained++;
}
assert.equal(retained,41);const report={passed:true,unchangedGroups:retained,shedTranslationGltf:[0,0,-.66],removed:'chainlink',added:'shed_walkway'};
await writeFile('build/patio/shed-verification.json',JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
