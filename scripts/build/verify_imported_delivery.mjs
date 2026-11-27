import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {GLTFLoader} from '../../web/node_modules/three/examples/jsm/loaders/GLTFLoader.js';
import {MeshoptDecoder} from '../../web/node_modules/three/examples/jsm/libs/meshopt_decoder.module.js';
globalThis.self=globalThis;globalThis.createImageBitmap=async()=>({width:1,height:1,close(){}});globalThis.ProgressEvent=class{};
const sha=a=>createHash('sha256').update(a).digest('hex');
function topology(index){const values=new Uint32Array(index.length);for(let i=0;i<index.length;i+=3){const t=[index[i],index[i+1],index[i+2]],start=t.indexOf(Math.min(...t));for(let j=0;j<3;j++)values[i+j]=t[(start+j)%3];}return sha(Buffer.from(values.buffer));}
async function inventory(path){
 const bytes=await readFile(path),gltf=await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'');
 const rows={};gltf.scene.updateMatrixWorld(true);
 gltf.scene.traverse(o=>{if(!o.isMesh)return;const g=o.geometry;rows[o.userData.overlay_id]={matrix:o.matrixWorld.toArray(),material:o.material.userData.source_id,index:topology(g.index.array),attributes:Object.fromEntries(Object.entries(g.attributes).map(([k,a])=>[k,sha(Buffer.from(a.array.buffer,a.array.byteOffset,a.array.byteLength))]))};});
 return {rows,clips:gltf.animations.map(c=>c.toJSON()),sha256:sha(bytes)};
}
const a=await inventory('build/imported-lexus/placed-plain.glb'),b=await inventory('build/imported-lexus/placed-meshopt.glb');
for(const id of Object.keys(a.rows))assert.deepEqual(b.rows[id],a.rows[id],id);
assert.equal(b.clips.length,a.clips.length);let maxQuaternionComponentError=0;
for(let i=0;i<a.clips.length;i++){
 const x=a.clips[i],y=b.clips[i];assert.equal(x.name,y.name);assert.equal(x.tracks.length,y.tracks.length);
 for(let j=0;j<x.tracks.length;j++){const p=x.tracks[j],q=y.tracks[j];assert.equal(p.name,q.name);assert.deepEqual(p.times,q.times);assert.equal(p.values.length,q.values.length);
  for(let k=0;k<p.values.length;k++){const error=Math.abs(p.values[k]-q.values[k]);if(p.type==='quaternion'){maxQuaternionComponentError=Math.max(maxQuaternionComponentError,error);assert.ok(error<.00004);}else assert.equal(p.values[k],q.values[k]);}
 }
}
const report={passed:true,exactMeshes:Object.keys(b.rows).length,animationClips:b.clips.length,maxQuaternionComponentError,plain_sha256:a.sha256,compressed_sha256:b.sha256};
await writeFile('build/imported-lexus/compression-verification.json',JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
