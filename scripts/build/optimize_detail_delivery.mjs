/** Exact GLB BIN-payload deduplication. No entities, references or accessors merge.
 * Usage: node scripts/build/optimize_detail_delivery.mjs --input build/in.glb
 *   --output build/out.glb --report build/verify/delivery-dedup.json
 * glTF layout: https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#data-alignment
 */
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile,writeFile,mkdir,rename,realpath,stat} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const JSON_CHUNK=0x4e4f534a, BIN_CHUNK=0x004e4942;
const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
const align4=value=>Math.ceil(value/4)*4;
// All these extensions use core object indices, never independent BIN offsets.
// Reject unknown/compressed binary layouts instead of silently relocating them.
const SAFE_EXTENSIONS=new Set(['KHR_texture_transform','KHR_lights_punctual',
  'KHR_materials_unlit','KHR_materials_clearcoat','KHR_materials_sheen',
  'KHR_materials_specular','KHR_materials_ior','KHR_materials_transmission',
  'KHR_materials_volume','KHR_materials_emissive_strength','KHR_materials_anisotropy',
  'KHR_materials_iridescence','KHR_materials_dispersion','KHR_materials_diffuse_transmission',
  'KHR_materials_variants']);

export function parseGlb(input){
  const bytes=Buffer.from(input);
  assert.ok(bytes.length>=20,'Truncated GLB');
  assert.equal(bytes.readUInt32LE(0),0x46546c67,'Expected GLB magic');
  assert.equal(bytes.readUInt32LE(4),2,'Only GLB 2 is supported');
  assert.equal(bytes.readUInt32LE(8),bytes.length,'GLB declared length differs');
  const chunks=[];
  for(let at=12;at<bytes.length;){
    assert.ok(at+8<=bytes.length,'Truncated chunk header');
    const length=bytes.readUInt32LE(at),type=bytes.readUInt32LE(at+4);
    assert.equal(length%4,0,'GLB chunk alignment differs');
    assert.ok(at+8+length<=bytes.length,'Truncated chunk data');
    chunks.push({type,data:bytes.subarray(at+8,at+8+length)});at+=8+length;
  }
  assert.equal(chunks.length,2,'Only JSON plus one embedded BIN chunk is supported');
  assert.equal(chunks[0].type,JSON_CHUNK);assert.equal(chunks[1].type,BIN_CHUNK);
  const json=JSON.parse(chunks[0].data.toString('utf8'));
  assert.equal(json.asset?.version,'2.0');
  assert.equal(json.buffers?.length,1,'Only one embedded buffer is supported');
  assert.equal(json.buffers[0].uri,undefined,'External/data-URI buffers are not supported');
  const length=json.buffers[0].byteLength;
  assert.ok(Number.isSafeInteger(length)&&length>=0&&length<=chunks[1].data.length&&chunks[1].data.length-length<=3,'Invalid embedded buffer length');
  const extensions=new Set([...(json.extensionsUsed||[]),...(json.extensionsRequired||[])]);
  const visit=value=>{if(!value||typeof value!=='object')return;for(const [key,item]of Object.entries(value)){if(key==='extras')continue;if(key==='extensions')for(const name of Object.keys(item))extensions.add(name);visit(item);}};
  visit(json);
  for(const extension of extensions)assert.ok(SAFE_EXTENSIONS.has(extension),`Unsupported extension for exact relocation: ${extension}`);
  const document={json,bin:chunks[1].data.subarray(0,length),bytes};
  for(let i=0;i<(json.bufferViews||[]).length;i++)viewBytes(document,i);
  return document;
}

function viewBytes(document,index){
  assert.ok(Number.isSafeInteger(index)&&index>=0,'Invalid bufferView index');
  const view=document.json.bufferViews?.[index];assert.ok(view,`Missing bufferView ${index}`);
  assert.equal(view.buffer,0,'Unexpected buffer index');
  const offset=view.byteOffset||0,length=view.byteLength;
  assert.ok(Number.isSafeInteger(offset)&&offset>=0&&Number.isSafeInteger(length)&&length>=0&&offset+length<=document.bin.length,`Invalid bufferView range ${index}`);
  return document.bin.subarray(offset,offset+length);
}

function accessorLayout(accessor){
  const size=({5120:1,5121:1,5122:2,5123:2,5125:4,5126:4})[accessor.componentType];
  const shape=({SCALAR:[1,1],VEC2:[1,2],VEC3:[1,3],VEC4:[1,4],MAT2:[2,2],MAT3:[3,3],MAT4:[4,4]})[accessor.type];
  assert.ok(size&&shape,'Unsupported accessor component/type');
  const [columns,rows]=shape,columnStride=columns===1?rows*size:align4(rows*size);
  const offsets=[];for(let column=0;column<columns;column++)for(let row=0;row<rows;row++)offsets.push(column*columnStride+row*size);
  return{size,offsets,stride:columns*columnStride,packedSize:columns*rows*size};
}

function unpackView(document,index,offset,count,layout,stride){
  const view=viewBytes(document,index),packed=Buffer.alloc(count*layout.packedSize);
  assert.ok(Number.isSafeInteger(offset)&&offset>=0,'Invalid accessor offset');
  assert.ok(Number.isSafeInteger(stride)&&stride>=layout.stride,'Invalid accessor stride');
  for(let element=0;element<count;element++)for(let component=0;component<layout.offsets.length;component++){
    const from=offset+element*stride+layout.offsets[component],to=element*layout.packedSize+component*layout.size;
    assert.ok(from+layout.size<=view.length,`Accessor exceeds bufferView ${index}`);
    view.copy(packed,to,from,from+layout.size);
  }
  return packed;
}

/** Decode component storage, removing stride/matrix padding and applying sparse
 * overlays. Bit equality is stricter than normalized float-value equality. */
export function accessorComponentBytes(document,index){
  const accessor=document.json.accessors?.[index];assert.ok(accessor,`Missing accessor ${index}`);
  const layout=accessorLayout(accessor),count=accessor.count;
  assert.ok(Number.isSafeInteger(count)&&count>=0,'Invalid accessor count');
  let result=Buffer.alloc(count*layout.packedSize);
  if(accessor.bufferView!==undefined){const view=document.json.bufferViews[accessor.bufferView];
    result=unpackView(document,accessor.bufferView,accessor.byteOffset||0,count,layout,view?.byteStride||layout.stride);}
  if(accessor.sparse){
    const sparse=accessor.sparse;assert.ok(Number.isSafeInteger(sparse.count)&&sparse.count>=0&&sparse.count<=count,'Invalid sparse count');
    const type=sparse.indices.componentType;assert.ok([5121,5123,5125].includes(type),'Invalid sparse index type');
    const indexLayout=accessorLayout({componentType:type,type:'SCALAR'});
    const indices=unpackView(document,sparse.indices.bufferView,sparse.indices.byteOffset||0,sparse.count,indexLayout,indexLayout.stride);
    const values=unpackView(document,sparse.values.bufferView,sparse.values.byteOffset||0,sparse.count,layout,layout.stride);
    let previous=-1;
    for(let i=0;i<sparse.count;i++){
      const target=indices.readUIntLE(i*indexLayout.size,indexLayout.size);
      assert.ok(target>previous&&target<count,'Sparse indices must increase within accessor range');previous=target;
      values.copy(result,target*layout.packedSize,i*layout.packedSize,(i+1)*layout.packedSize);
    }
  }
  return result;
}

export function encodeGlb(json,bin){
  const text=Buffer.from(JSON.stringify(json)),jsonChunk=Buffer.alloc(align4(text.length),0x20);
  text.copy(jsonChunk);const binary=Buffer.alloc(align4(bin.length));Buffer.from(bin).copy(binary);
  const result=Buffer.alloc(12+8+jsonChunk.length+8+binary.length);
  result.writeUInt32LE(0x46546c67,0);result.writeUInt32LE(2,4);result.writeUInt32LE(result.length,8);
  result.writeUInt32LE(jsonChunk.length,12);result.writeUInt32LE(JSON_CHUNK,16);jsonChunk.copy(result,20);
  const at=20+jsonChunk.length;result.writeUInt32LE(binary.length,at);result.writeUInt32LE(BIN_CHUNK,at+4);binary.copy(result,at+8);
  return result;
}

function protectedJson(json){
  const result=structuredClone(json);result.buffers[0].byteLength=0;
  for(const view of result.bufferViews||[])delete view.byteOffset;
  return result;
}

export function validateLosslessGlb(beforeBytes,afterBytes){
  const before=parseGlb(beforeBytes),after=parseGlb(afterBytes);
  assert.deepEqual(protectedJson(after.json),protectedJson(before.json),'Protected glTF structure changed beyond BIN offsets/length');
  for(let i=0;i<(before.json.bufferViews||[]).length;i++)assert.ok(viewBytes(before,i).equals(viewBytes(after,i)),`BufferView ${i} bytes changed`);
  for(let i=0;i<(before.json.accessors||[]).length;i++)assert.ok(accessorComponentBytes(before,i).equals(accessorComponentBytes(after,i)),`Decoded accessor ${i} components changed`);
  let images=0;
  for(let i=0;i<(before.json.images||[]).length;i++){
    const image=before.json.images[i];
    assert.ok(image.bufferView!==undefined,'Only embedded images are supported');
    assert.ok(viewBytes(before,image.bufferView).equals(viewBytes(after,after.json.images[i].bufferView)),`Encoded image ${i} changed`);images++;
  }
  return{passed:true,buffer_views_checked:before.json.bufferViews?.length||0,decoded_accessors_checked:before.json.accessors?.length||0,
    encoded_images_checked:images,nodes_preserved:before.json.nodes?.length||0,meshes_preserved:before.json.meshes?.length||0,
    materials_preserved:before.json.materials?.length||0,animation_clips_preserved:before.json.animations?.length||0,
    invariant:'Every JSON field except buffer byteLength/view byteOffset is identical; all view bytes, decoded attribute/index/animation components and encoded images are exact.'};
}

export function optimizeGlb(input){
  const source=parseGlb(input),json=structuredClone(source.json),unique=[],buckets=new Map();let cursor=0,duplicateViews=0,duplicateBytes=0;
  for(let i=0;i<(json.bufferViews||[]).length;i++){
    const bytes=viewBytes(source,i),key=`${bytes.length}:${hash(bytes)}`;
    let storage=(buckets.get(key)||[]).find(record=>record.bytes.equals(bytes));
    if(storage){duplicateViews++;duplicateBytes+=bytes.length;}
    else{cursor=align4(cursor);storage={offset:cursor,bytes};cursor+=bytes.length;unique.push(storage);if(!buckets.has(key))buckets.set(key,[]);buckets.get(key).push(storage);}
    json.bufferViews[i].byteOffset=storage.offset;
  }
  const bin=Buffer.alloc(cursor);for(const item of unique)item.bytes.copy(bin,item.offset);
  json.buffers[0].byteLength=bin.length;
  const buffer=encodeGlb(json,bin),validation=validateLosslessGlb(input,buffer);
  return{buffer,report:{schema_version:1,method:'exact_bin_payload_deduplication',input_sha256:hash(input),output_sha256:hash(buffer),
    input_bytes:input.length,output_bytes:buffer.length,saved_bytes:input.length-buffer.length,
    duplicate_buffer_views:duplicateViews,duplicate_payload_bytes:duplicateBytes,unique_payloads:unique.length,
    index_remapping:false,quantization:false,topology_changes:false,image_reencoding:false,validation}};
}

async function buildDestination(value){
  const repo=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..'),build=path.join(repo,'build'),target=path.resolve(repo,value);
  assert.ok(target.startsWith(build+path.sep),'Generated output must remain under build/');
  let ancestor=path.dirname(target);
  for(;;){try{await stat(ancestor);break;}catch(error){if(error.code!=='ENOENT')throw error;ancestor=path.dirname(ancestor);}}
  const resolved=await realpath(ancestor),realBuild=await realpath(build);
  assert.ok(resolved===realBuild||resolved.startsWith(realBuild+path.sep),'Output parent escapes build through a link');
  return target;
}

async function main(){
  const args=process.argv.slice(2),options={};
  for(let i=0;i<args.length;i++){assert.ok(['--input','--output','--report'].includes(args[i])&&args[i+1],'Use --input GLB --output build/GLB --report build/report.json');options[args[i].slice(2)]=args[++i];}
  assert.ok(options.input&&options.output&&options.report,'Input, output and report are required');
  const input=path.resolve(options.input),output=await buildDestination(options.output),reportPath=await buildDestination(options.report);
  assert.notEqual(input.toLowerCase(),output.toLowerCase(),'Never overwrite the input GLB');
  assert.notEqual(reportPath.toLowerCase(),input.toLowerCase());assert.notEqual(reportPath.toLowerCase(),output.toLowerCase());
  const inputReal=await realpath(input);
  for(const destination of [output,reportPath]){
    let resolved;try{resolved=await realpath(destination);}catch(error){if(error.code!=='ENOENT')throw error;continue;}
    assert.notEqual(resolved.toLowerCase(),inputReal.toLowerCase(),'Generated destination aliases the input GLB');
  }
  const original=await readFile(input),{buffer,report}=optimizeGlb(original);
  assert.ok(buffer.length<=original.length,'Exact deduplication did not reduce this GLB; output was not written');
  await mkdir(path.dirname(output),{recursive:true});await mkdir(path.dirname(reportPath),{recursive:true});
  const staged=output+`.${process.pid}.tmp`;await writeFile(staged,buffer,{flag:'wx'});
  assert.equal(hash(await readFile(input)),report.input_sha256,'Input changed during optimization');
  const stagedBytes=await readFile(staged);assert.equal(hash(stagedBytes),report.output_sha256);validateLosslessGlb(original,stagedBytes);
  assert.equal(hash(await readFile(input)),report.input_sha256,'Input changed during staged validation');
  await rename(staged,output);
  assert.equal(hash(await readFile(output)),report.output_sha256,'Written output differs');
  Object.assign(report,{input_path:input,output_path:output,created_at:new Date().toISOString()});
  // Atomic replacement also avoids following an existing report-file symlink.
  const stagedReport=reportPath+`.${process.pid}.tmp`;
  await writeFile(stagedReport,JSON.stringify(report,null,2)+'\n',{flag:'wx'});await rename(stagedReport,reportPath);
  console.log(JSON.stringify(report,null,2));
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url))await main();
