import test from 'node:test';
import assert from 'node:assert/strict';
import {compareDetailGeometry} from './check_detail_geometry.mjs';
import {encodeGlb,optimizeGlb,parseGlb} from './optimize_detail_delivery.mjs';

function fixture(){
  const values=[
    [0,0,0,1,0,0,0,1,0], // positions
    [0,0,1,0,0,1,0,0,1], // normals
    [0,0,1,0,0,1], // original UV0
    [0,-2,2,-2,0,1], // UV1: U*2, V*3-2 (glTF V conversion)
    [0,1,2], // indices, integer storage below
    [0,1], // animation time
    [0,0,0,1,0,0,.70710677,.70710677],
  ];
  let cursor=0;const views=[],buffers=[];
  values.forEach((numbers,index)=>{
    const data=Buffer.alloc(numbers.length*4);
    numbers.forEach((n,i)=>index===4?data.writeUInt32LE(n,i*4):data.writeFloatLE(n,i*4));
    views.push({buffer:0,byteOffset:cursor,byteLength:data.length});buffers.push(data);cursor+=data.length;
  });
  const accessors=values.map((numbers,index)=>({bufferView:index,componentType:index===4?5125:5126,
    type:index<2?'VEC3':index<4?'VEC2':index===6?'VEC4':'SCALAR',count:numbers.length/(index<2?3:index<4?2:index===6?4:1)}));
  const json={asset:{version:'2.0'},buffers:[{byteLength:cursor}],bufferViews:views,accessors,
    nodes:[{mesh:0,name:'leaf',extras:{source_id:'source.mesh.1',active_style_mask:7}},{name:'door.pivot',children:[0],extras:{helper_kind:'door_pivot'}}],
    meshes:[{name:'leaf',primitives:[{attributes:{POSITION:0,NORMAL:1,TEXCOORD_0:2},indices:4,material:0}]}],
    materials:[{extras:{source_id:'mat.source.1'}}],scenes:[{nodes:[1]}],scene:0,
    animations:[{name:'door.room.1.open',samplers:[{input:5,output:6,interpolation:'LINEAR'}],channels:[{sampler:0,target:{node:1,path:'rotation'}}]}]};
  const bin=Buffer.concat(buffers),before=encodeGlb(json,bin),next=structuredClone(json);
  next.meshes[0].primitives[0].attributes.TEXCOORD_1=3;
  return{before,json:next,bin,rule:[{source_id:'source.mesh.1',name:'detail.surface',scale:[2,3],offset:[0,0]}]};
}

test('Allows only declared physically scaled UV1 and arbitrary exact BIN deduplication',()=>{
  const f=fixture(),after=encodeGlb(f.json,f.bin),report=compareDetailGeometry(f.before,after,f.rule);
  assert.equal(report.source_meshes_checked,1);assert.equal(report.source_mesh_triangles,1);
  assert.equal(report.original_attributes_checked,3);assert.equal(report.added_uv1_meshes,1);
  assert.equal(report.max_uv1_affine_error,0);assert.equal(report.animation_clips_checked,1);
  assert.equal(compareDetailGeometry(f.before,optimizeGlb(after).buffer,f.rule).passed,true);
});

test('Rejects existing position/normal/UV0/index and animated key value mutations',()=>{
  for(const index of [0,1,2,4,5,6]){
    const f=fixture(),offset=f.json.bufferViews[index].byteOffset;
    f.bin[offset]^=1;
    assert.throws(()=>compareDetailGeometry(f.before,encodeGlb(f.json,f.bin),f.rule),/decoded component bytes changed/);
  }
});

test('Rejects transforms, style membership, slot identity, animation target and hierarchy changes',()=>{
  for(const mutate of [
    j=>j.nodes[0].translation=[.0001,0,0],
    j=>j.nodes[0].extras.active_style_mask=1,
    j=>j.materials[0].extras.source_id='mat.other',
    j=>j.animations[0].channels[0].target.node=0,
    j=>j.nodes[1].children=[],
  ]){const f=fixture();mutate(f.json);assert.throws(()=>compareDetailGeometry(f.before,encodeGlb(f.json,f.bin),f.rule));}
});

test('Rejects wrong UV1 V conversion, omitted or undeclared extra attributes',()=>{
  const f=fixture();f.bin.writeFloatLE(0,f.json.bufferViews[3].byteOffset+4);
  assert.throws(()=>compareDetailGeometry(f.before,encodeGlb(f.json,f.bin),f.rule),/UV1 differs/);
  for(const mutate of [j=>delete j.meshes[0].primitives[0].attributes.TEXCOORD_1,
    j=>j.meshes[0].primitives[0].attributes.TEXCOORD_2=3]){
    const g=fixture();mutate(g.json);assert.throws(()=>compareDetailGeometry(g.before,encodeGlb(g.json,g.bin),g.rule));
  }
  const g=fixture();assert.throws(()=>compareDetailGeometry(g.before,encodeGlb(g.json,g.bin),[]),/undeclared attribute/);
});

test('Rejects changed source inventory or duplicate immutable identities',()=>{
  const f=fixture();f.json.nodes.push({...f.json.nodes[0]});
  assert.throws(()=>compareDetailGeometry(f.before,encodeGlb(f.json,f.bin),f.rule),/must be unique/);
  const g=fixture();g.json.nodes[0].extras.source_id='replacement';
  assert.throws(()=>compareDetailGeometry(g.before,encodeGlb(g.json,g.bin),g.rule),/inventory changed/);
});
