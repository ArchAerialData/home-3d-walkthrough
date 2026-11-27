import test from 'node:test';
import assert from 'node:assert/strict';
import {createBotanicalOverrides} from './prepare_web_assets.mjs';

function fixture(){
  const k=.3048,bin=Buffer.alloc(36);[0,0,0,1,0,0,0,1,1].forEach((v,i)=>bin.writeFloatLE(v,i*4));
  const bounds={min:[0,0,-k],max:[k,k,0]},native={min:[0,0,0],max:[k,k,k]};
  const source=[],nodes=[{matrix:[0,0,-k,0,0,k,0,0,k,0,0,0,0,0,0,1],children:[]}],objects=[];
  for(const[start,count]of[[108,5],[541,9],[621,9],[947,9],[1082,9],[1157,9],[1485,9],[1559,9],[1625,9],[1953,9]]){
    for(let j=0;j<=count;j++){
      const id=`source.mesh.${String(start+j).padStart(6,'0')}`,trunk=j===0;
      source.push({source_id:id,type:'Mesh',material_ids:[trunk?'mat.source.000029':'mat.source.000030'],geometry:{triangle_count:1},
        bounds_world:{min:[0,0,0],max:[1,1,1]},matrix_world:[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]});
      nodes[0].children.push(nodes.length);nodes.push({mesh:trunk?1:0,extras:{source_id:id,botanical_bounds_gltf_json:JSON.stringify(bounds),botanical_triangles:1}});
      objects.push({source_id:id,kind:trunk?'trunk':'foliage',original_bounds_world_m:structuredClone(native),new_bounds_world_m:structuredClone(native),triangles:1});
    }
  }
  const document={bin,json:{nodes,bufferViews:[{buffer:0,byteOffset:0,byteLength:36}],accessors:[{bufferView:0,componentType:5126,type:'VEC3',count:3}],
    meshes:[{primitives:[{attributes:{POSITION:0},material:0}]},{primitives:[{attributes:{POSITION:0},material:1}]}],materials:[{extras:{source_id:'mat.botanical.shared'}},{extras:{source_id:'mat.source.000029'}}]}};
  return{manifest:{nodes:source,units:{meters_per_foot:k}},document,saved:{passed:true,botanical:{version:1,modified_source_ids:objects.map(n=>n.source_id),objects}}};
}
test('Botanical staging independently identifies 86 leaves and 10 trunks and measures exported vertices',()=>{
  const f=fixture(),result=createBotanicalOverrides(f.manifest,f.document,f.saved);
  assert.equal(Object.keys(result).length,96);assert.equal(Object.values(result).filter(n=>n.kind==='trunk').length,10);
  assert.equal(result['source.mesh.000109'].triangles,1);assert.equal(result['source.mesh.000109'].primitiveCount,1);
  assert.deepEqual(result['source.mesh.000109'].bounds,{min:[0,0,-.3048],max:[.3048,.3048,0]});
});
test('Botanical staging rejects an undeclared object or a false report/extra even when other fields agree',()=>{
  for(const change of[
    f=>{f.saved.botanical.modified_source_ids[0]='source.mesh.999999';},
    f=>{f.saved.botanical.objects[0].new_bounds_world_m.max[0]+=.01;},
    f=>{f.document.nodes[1].extras.botanical_triangles=2;},
    f=>{f.document.bin.writeFloatLE(1.1,12);},
    f=>{f.document.json.materials[0].extras.source_id='mat.source.000030';},
  ]){
    const f=fixture();
    // The node edit operates on the document's JSON tree, as an exporter would.
    f.document.nodes=f.document.json.nodes;change(f);
    assert.throws(()=>createBotanicalOverrides(f.manifest,f.document,f.saved));
  }
});
test('Botanical staging rejects a moved source transform even with correspondingly moved declared bounds',()=>{
  const f=fixture(),node=f.document.json.nodes[1];node.translation=[.01,0,0];
  node.extras.botanical_bounds_gltf_json=JSON.stringify({min:[0,0,-.307848],max:[.3048,.3048,-.003048]});
  f.saved.botanical.objects[0].new_bounds_world_m={min:[0,.003048,0],max:[.3048,.307848,.3048]};
  assert.throws(()=>createBotanicalOverrides(f.manifest,f.document,f.saved),/world transform/);
});
