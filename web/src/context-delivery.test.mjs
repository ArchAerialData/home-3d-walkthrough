import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {validateOverlayModel} from './scene.js';
import {applyOverlayVisibility} from './overlay-visibility.js';
test('Context delivery stays texture-free, shadow-free and Caillou-only',async()=>{
 const meta=JSON.parse(await readFile(new URL('../public/assets/scene-meta.json',import.meta.url)));
 const variant=meta.presentations.variants.find(v=>v.id==='caillou'),spec=variant.overlays.find(o=>o.asset==='caillou_context');
 const b=await readFile(new URL('../public/assets/neighborhood-context.glb',import.meta.url));
 const gltf=await new GLTFLoader().parseAsync(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength),'');
 const verified=validateOverlayModel(gltf.scene,variant,new Set(meta.meshStates.map(m=>m.id)),spec);
 assert.equal(verified.entries.length,26);assert.ok(verified.triangles<300000);assert.ok(b.length<1200000);
 for(const e of verified.entries){assert.equal(e.object.userData.overlay_cast_shadow,false);assert.equal(e.object.material.map,null);}
 const trees=verified.entries.filter(e=>e.id.startsWith('caillou.context.tree.'));assert.equal(trees.length,18);assert.equal(new Set(trees.map(e=>e.object.geometry)).size,1);for(const e of trees)assert.equal(e.object.userData.reuse_source_material,'mat.botanical.shared');
 const overlays=new Map([['context',{...verified,spec,object:gltf.scene,variantId:'caillou'}]]);
 applyOverlayVisibility(overlays,'caillou','walk');assert.ok(gltf.scene.visible);
 applyOverlayVisibility(overlays,null,'walk');assert.equal(gltf.scene.visible,false);
 assert.deepEqual(spec.replacesSourceIds,[]);assert.equal(gltf.animations.length,0);
 assert.ok(variant.hideSourceIds.includes('source.mesh.000097'));
 assert.ok(verified.entries.some(e=>e.object.userData.reuse_source_material==='mat.source.000024'));
 assert.ok(!verified.entries.some(e=>/shed|roof/.test(e.id)));
 const position=verified.entries.find(e=>e.id==='caillou.context.channel').bounds;assert.ok(position.max[1]<-1);
});
