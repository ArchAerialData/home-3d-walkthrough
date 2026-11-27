import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRuntimeMetadata } from './prepare_web_assets.mjs';
import { inspectGlb } from './extract_original.mjs';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
test('Staged runtime metadata preserves source membership, room correction, units and byte identity',async t=>{
  let manifest,model,hdr,staged;
  try{[manifest,model,hdr,staged]=await Promise.all([
    readFile(path.join(root,'build/extract/manifest.json'),'utf8').then(JSON.parse),readFile(path.join(root,'web/public/assets/house-mobile.glb')),
    readFile(path.join(root,'web/public/assets/daylight.hdr')),readFile(path.join(root,'web/public/assets/scene-meta.json'),'utf8').then(JSON.parse)]);
  }catch(error){if(error.code==='ENOENT'){t.skip('Run extraction/refinement and asset staging for artifact validation.');return;}throw error;}
  const metadata=createRuntimeMetadata(manifest,inspectGlb(model),staged.lighting.recipe,{model:staged.assets.model,environment:staged.assets.environment});
  assert.deepEqual(metadata.expected.active.map(s=>[s.walk,s.orbit,s.colliders]),[[882,817,51],[914,849,52],[852,787,51]]);
  assert.equal(metadata.navigation.rooms.find(r=>r.id==='hall').footprints.length,2);
  assert.equal(metadata.units.meters_per_foot,manifest.units.meters_per_foot);
  assert.equal(metadata.source_sha256,manifest.source_sha256);
  assert.equal(metadata.meshStates.length,1786);assert.equal(new Set(metadata.meshStates.map(m=>m.id)).size,1786);
  for(const[buffer,record]of[[model,metadata.assets.model],[hdr,metadata.assets.environment]]){
    assert.equal(buffer.length,record.bytes);assert.equal(createHash('sha256').update(buffer).digest('hex'),record.sha256);
  }
});
