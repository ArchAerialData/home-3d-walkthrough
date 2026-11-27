import test from 'node:test';
import assert from 'node:assert/strict';
import {accessorComponentBytes,encodeGlb,optimizeGlb,parseGlb,validateLosslessGlb} from './optimize_detail_delivery.mjs';

const floats=values=>{const buffer=Buffer.alloc(values.length*4);values.forEach((v,i)=>buffer.writeFloatLE(v,i*4));return buffer;};
function fixture(){
  const pieces=[],views=[];let cursor=0;
  const add=(bytes,extra={})=>{const at=Math.ceil(cursor/4)*4;pieces.push({at,bytes});cursor=at+bytes.length;views.push({buffer:0,byteOffset:at,byteLength:bytes.length,...extra});return views.length-1;};
  const positions=floats([0,0,0,1,0,0,0,1,0]),uv=floats([0,0,1,0,0,1]);
  const first=add(positions,{target:34962}),second=add(positions,{target:34962,name:'different view identity'});
  const uv0=add(uv),uv1=add(uv),indices=add(Buffer.from([0,0,1,0,2,0]),{target:34963});
  const image=Buffer.from([137,80,78,71,13,10,26,10,5,7,255,0]);
  const image0=add(image),image1=add(image),times=add(floats([0,1])),rotations=add(floats([0,0,0,1,0,0,.70710677,.70710677]));
  const bin=Buffer.alloc(cursor);pieces.forEach(p=>p.bytes.copy(bin,p.at));
  const json={asset:{version:'2.0'},buffers:[{byteLength:bin.length}],bufferViews:views,
    accessors:[{bufferView:first,componentType:5126,type:'VEC3',count:3,min:[0,0,0],max:[1,1,0]},
      {bufferView:second,componentType:5126,type:'VEC3',count:3,min:[0,0,0],max:[1,1,0]},
      {bufferView:uv0,componentType:5126,type:'VEC2',count:3},{bufferView:uv1,componentType:5126,type:'VEC2',count:3},
      {bufferView:indices,componentType:5123,type:'SCALAR',count:3},{bufferView:times,componentType:5126,type:'SCALAR',count:2},
      {bufferView:rotations,componentType:5126,type:'VEC4',count:2}],
    meshes:[{name:'mesh one',extras:{source_id:'source.mesh.1'},primitives:[{attributes:{POSITION:0,TEXCOORD_0:2,TEXCOORD_1:3},indices:4,material:0}]},
      {name:'mesh two',extras:{source_id:'source.mesh.2'},primitives:[{attributes:{POSITION:1,TEXCOORD_0:2},indices:4,material:0}]}],
    images:[{bufferView:image0,mimeType:'image/png',name:'original'},{bufferView:image1,mimeType:'image/png',name:'identity retained'}],
    textures:[{source:0},{source:1}],materials:[{alphaMode:'MASK',alphaCutoff:.37,pbrMetallicRoughness:{baseColorFactor:[.8,.7,.6,.5],baseColorTexture:{index:0},roughnessFactor:.27,metallicFactor:.03}}],
    nodes:[{mesh:0,name:'source one',translation:[1,2,3],extras:{source_id:'source.mesh.1',style_mask:1}},{mesh:1,name:'source two',extras:{source_id:'source.mesh.2',style_mask:2}}],
    scenes:[{nodes:[0,1]}],scene:0,animations:[{name:'door.room.1.open',samplers:[{input:5,output:6,interpolation:'LINEAR'}],channels:[{sampler:0,target:{node:0,path:'rotation'}}]}]};
  return{json,bin,bytes:encodeGlb(json,bin)};
}

test('Deduplicates only storage while retaining mesh/view/accessor/image identities, UV1 and door clips',()=>{
  const source=fixture(),{buffer,report}=optimizeGlb(source.bytes),after=parseGlb(buffer);
  assert.ok(report.saved_bytes>0);assert.equal(report.duplicate_buffer_views,3);
  assert.equal(after.json.bufferViews.length,source.json.bufferViews.length);
  assert.equal(after.json.accessors.length,source.json.accessors.length);
  assert.equal(after.json.bufferViews[0].byteOffset,after.json.bufferViews[1].byteOffset);
  assert.equal(after.json.bufferViews[1].name,'different view identity');
  for(const key of ['nodes','meshes','images','materials','textures','animations'])assert.deepEqual(after.json[key],source.json[key]);
  assert.equal(report.validation.decoded_accessors_checked,7);assert.equal(report.validation.encoded_images_checked,2);
  assert.equal(validateLosslessGlb(source.bytes,buffer).passed,true);
  assert.deepEqual(optimizeGlb(buffer).buffer,buffer,'Repeated optimization must be byte-idempotent');
});

test('Exact verifier rejects index reordering, source-node/factor/alpha/UV-binding changes and encoded image damage',()=>{
  const source=fixture(),optimized=optimizeGlb(source.bytes).buffer;
  for(const alter of [
    d=>d.json.nodes[0].translation[0]+=.001,
    d=>d.json.nodes[1].extras.style_mask=1,
    d=>d.json.meshes[0].primitives[0].attributes.TEXCOORD_1=2,
    d=>d.json.materials[0].pbrMetallicRoughness.roughnessFactor=.28,
    d=>d.json.materials[0].alphaCutoff=.5,
    d=>{const v=d.json.bufferViews[d.json.accessors[4].bufferView];d.bin.writeUInt16LE(2,v.byteOffset);},
    d=>{const v=d.json.bufferViews[d.json.images[0].bufferView];d.bin[v.byteOffset+11]=255;},
    d=>d.json.animations[0].channels[0].target.node=1,
  ]){const d=parseGlb(Buffer.from(optimized));alter(d);assert.throws(()=>validateLosslessGlb(source.bytes,encodeGlb(d.json,d.bin)));}
});

test('Component decoder handles interleaved stride, padding, normalized integers and sparse overlays',()=>{
  const interleaved=floats([1,2,3,99,4,5,6,99]);
  const bin=Buffer.concat([interleaved,Buffer.from([1,2,0,0]),Buffer.from([10,0,20,0,30,0,40,0]),Buffer.from([1,2,3,99,4,5,6,99,7,8,9])]);
  const json={asset:{version:'2.0'},buffers:[{byteLength:bin.length}],bufferViews:[
    {buffer:0,byteOffset:0,byteLength:32,byteStride:16},{buffer:0,byteOffset:32,byteLength:2},
    {buffer:0,byteOffset:36,byteLength:8},{buffer:0,byteOffset:44,byteLength:11}],accessors:[
    {bufferView:0,componentType:5126,type:'VEC3',count:2},
    {componentType:5123,type:'VEC2',count:3,normalized:true,sparse:{count:2,indices:{bufferView:1,componentType:5121},values:{bufferView:2}}},
    {bufferView:3,componentType:5121,type:'MAT3',count:1}]};
  const before=encodeGlb(json,bin),document=parseGlb(before);
  assert.deepEqual(accessorComponentBytes(document,0),floats([1,2,3,4,5,6]));
  assert.deepEqual(accessorComponentBytes(document,1),Buffer.from([0,0,0,0,10,0,20,0,30,0,40,0]));
  assert.deepEqual(accessorComponentBytes(document,2),Buffer.from([1,2,3,4,5,6,7,8,9]));
  assert.equal(optimizeGlb(before).report.validation.passed,true);
});

test('Rejects unsupported relocation contracts and malformed/truncated binary ranges',()=>{
  for(const alter of [
    d=>d.json.extensionsUsed=['EXT_meshopt_compression'],
    d=>d.json.extensions={UNKNOWN_binary_reference:{buffer:0,byteOffset:1}},
    d=>d.json.buffers[0].uri='external.bin',
    d=>d.json.bufferViews[0].byteLength=999999,
    d=>d.json.accessors[0].count=9999,
    d=>d.json.images[0]={uri:'external.png'},
  ]){const d=fixture();alter(d);assert.throws(()=>optimizeGlb(encodeGlb(d.json,d.bin)));}
  const d=fixture();assert.throws(()=>optimizeGlb(d.bytes.subarray(0,d.bytes.length-1)));
});
