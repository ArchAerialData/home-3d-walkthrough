import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import * as T from '../../web/node_modules/three/build/three.module.js';
import {GLTFLoader} from '../../web/node_modules/three/examples/jsm/loaders/GLTFLoader.js';
globalThis.self=globalThis;globalThis.createImageBitmap=async()=>({width:1,height:1,close(){}});globalThis.ProgressEvent=class{};
const bytes=await readFile('build/imported-lexus/lexus-2012-rigged.glb');
const gltf=await new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'');
const proof=JSON.parse(await readFile('build/imported-lexus/rig-verification.json'));
const meshes=[];gltf.scene.traverse(o=>{if(o.isMesh)meshes.push(o)});
assert.equal(meshes.length,106);assert.equal(gltf.animations.length,4);
gltf.scene.updateMatrixWorld(true);const initial=new Map(meshes.map(o=>[o.uuid,o.matrixWorld.toArray()]));
for(const clip of gltf.animations){
 const spec=proof.doors.find(d=>d.clip===clip.name);assert.ok(spec);
 const pivot=gltf.scene.getObjectByName(T.PropertyBinding.sanitizeNodeName(spec.pivot));assert.ok(pivot);
 const moving=[];pivot.traverse(o=>{if(o.isMesh)moving.push(o)});assert.equal(moving.length,spec.components.length);
 const box=new T.Box3().setFromObject(pivot),closed=box.getCenter(new T.Vector3());
 const mixer=new T.AnimationMixer(gltf.scene),action=mixer.clipAction(clip);action.play();action.paused=true;action.time=clip.duration;mixer.update(0);gltf.scene.updateMatrixWorld(true);
 const opened=new T.Box3().setFromObject(pivot).getCenter(new T.Vector3());
 assert.ok(clip.name.includes('left')?opened.x>closed.x+.3:opened.x<closed.x-.3);
 const ids=new Set(moving.map(o=>o.uuid));for(const ob of meshes)if(!ids.has(ob.uuid))assert.deepEqual(ob.matrixWorld.toArray(),initial.get(ob.uuid));
 action.time=0;mixer.update(0);mixer.stopAllAction();mixer.uncacheRoot(gltf.scene);gltf.scene.updateMatrixWorld(true);
}
const triangles=meshes.reduce((n,m)=>n+m.geometry.index.count/3,0);assert.equal(triangles,510619);
const result={passed:true,meshes:meshes.length,triangles,independentOutwardDoors:4,bytes:bytes.length,textureRenderingTest:false};
await writeFile('build/imported-lexus/export-verification.json',JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result));
