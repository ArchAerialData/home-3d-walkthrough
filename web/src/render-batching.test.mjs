import test from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import { createStaticBatches } from './render-batching.js';

function entry(scene,material,id,{mask=7,roof=false,mirror=false,door=false}={}){
  const object=new T.Mesh(new T.BoxGeometry(1,2,3),material);object.position.set(id*.37,1.1,-id*.25);object.rotation.y=id*.17;
  if(mirror)object.scale.x=-1;
  object.userData.source_id=`source.mesh.${id}`;if(door)object.userData.door_id='door.entry.1';scene.add(object);
  return{id:object.userData.source_id,object,meta:{styleMask:mask,roof,visible:true}};
}
test('Static batching preserves world vertices, original nodes and source triangle provenance',()=>{
  const scene=new T.Scene(),material=new T.MeshStandardMaterial(),entries=[entry(scene,material,1),entry(scene,material,2)];
  scene.updateMatrixWorld(true);const before=entries.map(e=>e.object.matrixWorld.toArray());
  const result=createStaticBatches(scene,entries);
  assert.equal(result.batches.length,1);assert.equal(result.report.source_ids_checked,2);assert.equal(result.report.triangles,24);
  assert.ok(result.report.max_position_error_m<1e-6);assert.deepEqual(result.report.records[0].source_ids,entries.map(e=>e.id));
  assert.deepEqual(entries.map(e=>e.object.matrixWorld.toArray()),before);
  assert.ok(entries.every(e=>e.object.parent===scene));result.dispose();
});
test('Batching excludes mirrored/animated/transparent geometry and separates style and roof membership',()=>{
  const scene=new T.Scene(),material=new T.MeshStandardMaterial(),glass=new T.MeshStandardMaterial({transparent:true,opacity:.5});
  const entries=[entry(scene,material,1),entry(scene,material,2),entry(scene,material,3,{mirror:true}),entry(scene,material,4,{door:true}),
    entry(scene,glass,5),entry(scene,material,6,{mask:1}),entry(scene,material,7,{roof:true})];
  scene.updateMatrixWorld(true);const result=createStaticBatches(scene,entries);
  assert.deepEqual(result.report.records.flatMap(r=>r.source_ids),['source.mesh.1','source.mesh.2']);
  assert.ok(entries.slice(2).every(e=>!e.batch));result.dispose();
});
test('Presentation replacements remain individually switchable outside shared render batches',()=>{
  const scene=new T.Scene(),material=new T.MeshStandardMaterial(),entries=[entry(scene,material,1),entry(scene,material,2),entry(scene,material,3)];
  scene.updateMatrixWorld(true);const result=createStaticBatches(scene,entries,new Set([entries[0].id]));
  assert.equal(entries[0].batch,undefined);assert.ok(entries[1].batch&&entries[2].batch);
  assert.deepEqual(result.report.records.flatMap(record=>record.source_ids),[entries[1].id,entries[2].id]);
  result.dispose();
});
