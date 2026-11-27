import test from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import plan from './render-depth-plan.json' with {type:'json'};
import {createDepthSeparation} from './render-depth.js';

function fixture(){
  const texture=new T.Texture(),material=new T.MeshStandardMaterial({map:texture});material.name='trim';material.userData.source_id=plan.materialId;
  const geometry=new T.BoxGeometry(.1,2,.2);
  const entries=[...plan.sourceIds,'unrelated.wood'].map((id,index)=>{const object=new T.Mesh(geometry,material);object.position.x=index;object.updateMatrixWorld(true);return{id,object};});
  return{entries,texture,material,geometry};
}
test('Only proven reveal trim gets shared depth priority, without changing geometry or material texture bindings',()=>{
  const f=fixture(),before=f.entries.map(e=>e.object.matrixWorld.toArray()),depth=createDepthSeparation(f.entries),changed=f.entries.slice(0,-1);
  assert.equal(depth.snapshot().sourceIds.length,54);assert.equal(depth.snapshot().clonedMaterials,1);
  for(const{object}of changed){assert.notEqual(object.material,f.material);assert.equal(object.material,changed[0].object.material);
    assert.equal(object.geometry,f.geometry);assert.equal(object.material.map,f.texture);assert.equal(object.material.polygonOffset,true);
    assert.equal(object.material.polygonOffsetFactor,-1);assert.equal(object.material.polygonOffsetUnits,-2);}
  assert.equal(f.entries.at(-1).object.material,f.material);assert.equal(f.material.polygonOffset,false);
  assert.deepEqual(f.entries.map(e=>e.object.matrixWorld.toArray()),before);
  depth.setEnabled(false);assert.equal(changed[0].object.material.polygonOffset,false);depth.setEnabled(true);
  depth.dispose();assert.ok(f.entries.every(e=>e.object.material===f.material));
});
test('Missing or reassigned trim fails before any partial assignment, and no unrelated wood is targeted',()=>{
  for(const mutate of[f=>f.entries.shift(),f=>{f.entries[20].object.material=new T.MeshStandardMaterial();}]){
    const f=fixture();mutate(f);const before=f.entries.map(e=>e.object.material);
    assert.throws(()=>createDepthSeparation(f.entries),/contract/);assert.deepEqual(f.entries.map(e=>e.object.material),before);
  }
});
