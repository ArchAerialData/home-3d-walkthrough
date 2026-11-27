import test from 'node:test';
import assert from 'node:assert/strict';
import {compareColorBinding} from './prepare_clarity_assets.mjs';

const doc={json:{textures:[{sampler:0}],samplers:[{wrapS:10497,wrapT:10497}]}};
const material={pbrMetallicRoughness:{baseColorTexture:{index:0,texCoord:1,extensions:{KHR_texture_transform:{scale:[2,3],offset:[.2,.1]}}}}};
test('Native color tiers preserve UV channel, transform, sampler and alpha contract',()=>{
  assert.equal(compareColorBinding(doc,structuredClone(doc),material,structuredClone(material)).binding.texCoord,1);
  for(const mutate of[
    m=>m.pbrMetallicRoughness.baseColorTexture.texCoord=0,
    m=>m.pbrMetallicRoughness.baseColorTexture.extensions.KHR_texture_transform.scale[0]=1,
    m=>m.alphaMode='BLEND',m=>m.pbrMetallicRoughness.baseColorFactor=[.5,1,1,1],
  ]){const changed=structuredClone(material);mutate(changed);assert.throws(()=>compareColorBinding(doc,doc,material,changed));}
  const altered=structuredClone(doc);altered.json.samplers[0].wrapT=33071;
  assert.throws(()=>compareColorBinding(doc,altered,material,material));
});
