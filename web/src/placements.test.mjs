import test from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import {createVariantPlacements} from './placements.js';

function fixture(){
  const model=new T.Group();model.rotation.y=.3;model.scale.setScalar(.3048);
  const chair=new T.Group();chair.userData.source_id='source.group.000503';chair.position.set(3,0,-2);chair.rotation.y=.7;model.add(chair);
  const material=new T.MeshStandardMaterial(),entries=[];
  for(let index=0;index<10;index++){
    const object=new T.Mesh(new T.BoxGeometry(.2,.4,.3),material),id=`source.mesh.${String(504+index).padStart(6,'0')}`;
    object.position.set(index*.1,index*.05,index*.03);object.userData.source_id=id;chair.add(object);entries.push({id,object});
  }
  const unrelated=new T.Mesh(new T.BoxGeometry(1,1,1),material);unrelated.userData.source_id='source.mesh.000520';model.add(unrelated);entries.push({id:unrelated.userData.source_id,object:unrelated});
  model.updateMatrixWorld(true);const box=new T.Box3().setFromObject(chair,true),delta=[-.6993716955184937,0,.5890727043151855];
  const originalBounds={min:box.min.toArray(),max:box.max.toArray()},bounds={min:originalBounds.min.map((v,i)=>v+delta[i]),max:originalBounds.max.map((v,i)=>v+delta[i])};
  const override={rootSourceId:chair.userData.source_id,meshSourceIds:entries.slice(0,10).map(e=>e.id),translation:delta,originalBounds,bounds,colliderOverrides:[],
    additionalColliders:[{id:'caillou.armchair',bounds:[-bounds.max[2]/.3048,-bounds.min[2]/.3048,bounds.min[0]/.3048,bounds.max[0]/.3048],style_mask:1}]};
  const variants=[{id:'caillou',baseStyle:0,placementOverrides:[override]}];
  return{model,chair,entries,variants,override};
}
test('Placement moves exactly ten descendants by a world delta through a rotated/scaled parent and restores the base',()=>{
  const f=fixture(),before=f.entries.map(e=>e.object.matrixWorld.toArray()),arrays=f.entries.map(e=>e.object.geometry.attributes.position.array.slice());
  const controller=createVariantPlacements(f.model,f.entries,f.variants,.3048);controller.apply('caillou');
  for(let index=0;index<f.entries.length;index++){
    const actual=f.entries[index].object.matrixWorld.toArray(),expected=[...before[index]];
    if(index<10)for(let axis=0;axis<3;axis++)expected[12+axis]+=f.override.translation[axis];
    assert.ok(actual.every((v,i)=>Math.abs(v-expected[i])<1e-12));
    assert.deepEqual(f.entries[index].object.geometry.attributes.position.array,arrays[index]);
  }
  const once=f.entries.map(e=>e.object.matrixWorld.toArray());controller.apply('caillou');assert.deepEqual(f.entries.map(e=>e.object.matrixWorld.toArray()),once);
  assert.equal(controller.snapshot().overrides[0].changedSourceIds.length,10);
  assert.deepEqual(controller.excludedSourceIds,['source.group.000503']);
  controller.apply(null);assert.deepEqual(f.entries.map(e=>e.object.matrixWorld.toArray()),before);assert.equal(f.chair.matrixAutoUpdate,true);assert.equal(controller.snapshot().active,false);
});
test('Placement rejects undeclared geometry, incorrect old/new bounds and invented source collision indices',()=>{
  for(const mutate of[
    f=>f.override.meshSourceIds.pop(),
    f=>{f.override.originalBounds.min[0]+=.1;},
    f=>{f.override.bounds.max[2]+=.1;},
    f=>{f.override.additionalColliders[0].bounds[0]+=.1;},
    f=>{f.override.additionalColliders[0].source_index=0;},
  ]){const f=fixture();mutate(f);assert.throws(()=>createVariantPlacements(f.model,f.entries,f.variants,.3048));}
});

test('Standalone lamp or table meshes translate through their parent and restore without moving siblings',()=>{
  const f=fixture(),entry=f.entries.at(-1),box=new T.Box3().setFromObject(entry.object,true),translation=[-.3,0,.7];
  const originalBounds={min:box.min.toArray(),max:box.max.toArray()};
  f.variants[0].placementOverrides.push({rootSourceId:entry.id,meshSourceIds:[entry.id],translation,originalBounds,
    bounds:{min:originalBounds.min.map((v,i)=>v+translation[i]),max:originalBounds.max.map((v,i)=>v+translation[i])},colliderOverrides:[],additionalColliders:[]});
  const before=f.entries.map(e=>e.object.matrixWorld.toArray()),controller=createVariantPlacements(f.model,f.entries,f.variants,.3048);
  controller.apply('caillou');const expected=[...before.at(-1)];translation.forEach((v,i)=>expected[12+i]+=v);
  assert.ok(entry.object.matrixWorld.toArray().every((v,i)=>Math.abs(v-expected[i])<1e-12));
  assert.equal(controller.snapshot().overrides[1].changedSourceIds[0],entry.id);
  controller.restore();assert.deepEqual(f.entries.map(e=>e.object.matrixWorld.toArray()),before);
});
