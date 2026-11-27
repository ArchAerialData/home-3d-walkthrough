import test from 'node:test';
import assert from 'node:assert/strict';
import {compareBotanicalGeometry,envelopeMetrics} from './check_botanical_geometry.mjs';
import {encodeGlb,parseGlb} from './optimize_detail_delivery.mjs';

const TRUNK='source.mesh.000001',LEAF='source.mesh.000002',FIXED='source.mesh.000003';
const GROUPS=[{trunk_id:TRUNK,foliage_ids:[LEAF]}];
const box=vertices=>({min:[0,1,2].map(i=>Math.min(...vertices.map(v=>v[i]))),max:[0,1,2].map(i=>Math.max(...vertices.map(v=>v[i])))});

function document(detailed){
  let cursor=0;const pieces=[],views=[],accessors=[];
  const add=(values,type,size,integer=false)=>{
    const data=Buffer.alloc(values.length*4);values.forEach((v,i)=>integer?data.writeUInt32LE(v,i*4):data.writeFloatLE(v,i*4));
    pieces.push(data);views.push({buffer:0,byteOffset:cursor,byteLength:data.length});cursor+=data.length;
    accessors.push({bufferView:views.length-1,type,componentType:integer?5125:5126,count:values.length/size});return accessors.length-1;
  };
  const mesh=(vertices,faces,material)=>({primitives:[{attributes:{POSITION:add(vertices.flat(),'VEC3',3),
      NORMAL:add(vertices.flatMap(()=>[0,0,1]),'VEC3',3),TEXCOORD_0:add(vertices.flatMap((_,i)=>[i%2,Math.floor(i/2)%2]),'VEC2',2)},
      indices:add(faces.flat(),'SCALAR',1,true),material}]});
  const trunk=[[.4,-1,.4],[.6,-1,.4],[.5,0,.5]],leaf=[[0,0,0],[1,0,0],[0,1,0],[0,0,1]],fixed=[[3,0,0],[4,0,0],[3,1,0]];
  const newTrunk=detailed?[...trunk,[.5,-.1,.5],[.8,.6,.4],[.7,.8,.6]]:trunk;
  const newLeaf=detailed?[...leaf,[.2,.2,.2]]:leaf;
  const trunkFaces=detailed?[[0,1,2],[3,4,5]]:[[0,1,2]];
  const leafFaces=detailed?[[0,1,4],[1,2,4],[2,0,4],[0,3,1],[0,2,3],[1,3,2]]:[[0,1,2],[0,3,1],[0,2,3],[1,3,2]];
  const meshes=[mesh(newTrunk,trunkFaces,0),mesh(newLeaf,leafFaces,detailed?2:1),mesh(fixed,[[0,1,2]],detailed?1:2)];
  const nodes=[TRUNK,LEAF,FIXED].map((identity,i)=>({name:identity,mesh:i,extras:{source_id:identity,active_style_mask:7}}));
  if(detailed)for(const [i,kind,vertices,count]of [[0,'trunk',newTrunk,2],[1,'tree',newLeaf,6]])Object.assign(nodes[i].extras,
    {botanical_version:1,botanical_kind:kind,botanical_triangles:count,botanical_bounds_gltf_json:JSON.stringify(box(vertices))});
  nodes.push({name:'root',children:[0,1,2]});
  const times=add([0,1],'SCALAR',1),keys=add([0,0,0,1,0,0,.70710677,.70710677],'VEC4',4);
  const materials=(detailed?['mat.source.000029','mat.source.fixed','mat.botanical.shared']:['mat.source.000029','mat.source.000030','mat.source.fixed']).map(identity=>({extras:{source_id:identity},pbrMetallicRoughness:{roughnessFactor:.8}}));
  const json={asset:{version:'2.0'},buffers:[{byteLength:cursor}],bufferViews:views,accessors,meshes,nodes,materials,
    scenes:[{nodes:[3],extras:detailed?{botanical_version:1}:{}}],scene:0,
    animations:[{name:'door.fixed.open',samplers:[{input:times,output:keys,interpolation:'LINEAR'}],channels:[{sampler:0,target:{node:2,path:'rotation'}}]}]};
  return{json,bin:Buffer.concat(pieces)};
}
function fixture(){const old=document(false),next=document(true);return{before:encodeGlb(old.json,old.bin),...next};}

test('Allows explicit foliage replacement and branch append while preserving original trunk triangles',()=>{
  const f=fixture(),r=compareBotanicalGeometry(f.before,encodeGlb(f.json,f.bin),GROUPS);
  assert.equal(r.passed,true);assert.equal(r.modified_meshes,2);assert.equal(r.protected_meshes,1);
  assert.equal(r.retained_trunk_triangles,1);assert.equal(r.animation_clips_checked,1);
  assert.equal(r.source_triangles,9);assert.equal(r.protected_materials_checked,2);
});

test('Rejects changes to original trunk position, normals, UVs and winding',()=>{
  for(const name of ['POSITION','NORMAL','TEXCOORD_0']){
    const f=fixture(),index=f.json.meshes[0].primitives[0].attributes[name],v=f.json.bufferViews[f.json.accessors[index].bufferView];
    f.bin.writeFloatLE(f.bin.readFloatLE(v.byteOffset)+.001,v.byteOffset);
    assert.throws(()=>compareBotanicalGeometry(f.before,encodeGlb(f.json,f.bin),GROUPS),/original oriented trunk/);
  }
  const f=fixture(),p=f.json.meshes[0].primitives[0],v=f.json.bufferViews[f.json.accessors[p.indices].bufferView];
  f.bin.writeUInt32LE(2,v.byteOffset+4);f.bin.writeUInt32LE(1,v.byteOffset+8);
  assert.throws(()=>compareBotanicalGeometry(f.before,encodeGlb(f.json,f.bin),GROUPS),/original oriented trunk/);
});

test('Rejects changed untouched geometry, source transforms, material slots and old shader factors',()=>{
  for(const mutate of [
    f=>f.json.nodes[1].translation=[.01,0,0],
    f=>f.json.nodes[1].extras.active_style_mask=2,
    f=>f.json.meshes[2].primitives[0].material=2,
    f=>f.json.materials[0].pbrMetallicRoughness.roughnessFactor=.3,
    f=>{const a=f.json.accessors[f.json.meshes[2].primitives[0].attributes.POSITION];f.bin.writeFloatLE(3.1,f.json.bufferViews[a.bufferView].byteOffset);},
  ]){const f=fixture();mutate(f);assert.throws(()=>compareBotanicalGeometry(f.before,encodeGlb(f.json,f.bin),GROUPS));}
});

test('Rejects fabricated plant bounds/counts and branches outside the original combined envelope',()=>{
  for(const mutate of [
    f=>f.json.nodes[1].extras.botanical_triangles=7,
    f=>f.json.nodes[1].extras.botanical_bounds_gltf_json='{"min":[0,0,0],"max":[2,2,2]}',
    f=>{const a=f.json.accessors[f.json.meshes[0].primitives[0].attributes.POSITION];f.bin.writeFloatLE(2,f.json.bufferViews[a.bufferView].byteOffset+3*12);},
  ]){const f=fixture();mutate(f);assert.throws(()=>compareBotanicalGeometry(f.before,encodeGlb(f.json,f.bin),GROUPS));}
});

test('Rejects animation changes and additional plant objects or arbitrary materials',()=>{
  for(const mutate of [
    f=>f.json.animations[0].channels[0].target.node=1,
    f=>f.json.nodes.push({name:'extra',mesh:1}),
    f=>f.json.materials.push({extras:{source_id:'another'}}),
    f=>f.json.meshes[1].primitives.push({...f.json.meshes[1].primitives[0]}),
  ]){const f=fixture();mutate(f);assert.throws(()=>compareBotanicalGeometry(f.before,encodeGlb(f.json,f.bin),GROUPS));}
});

test('Envelope gate enforces95percent coverage and0.1mm maximum expansion',()=>{
  const old={min:[0,0,0],max:[1,1,1]};
  assert.equal(envelopeMetrics(old,{min:[.02,.02,.02],max:[.98,.98,.98]}).passed,true);
  assert.equal(envelopeMetrics(old,{min:[.03,0,0],max:[.97,1,1]}).passed,false);
  assert.equal(envelopeMetrics(old,{min:[-.0002,0,0],max:[1,1,1]}).passed,false);
});
