import test from 'node:test';
import assert from 'node:assert/strict';
import { deflateSync } from 'node:zlib';
import { validateRefinedImageDelivery, decodedPngRgbaHash } from './material_asset_contract.mjs';

function fixture() {
  const images = [
    { index: 0, width: 512, height: 512, mime_type: 'image/png', sha256: 'albedo-a', encoded_bytes: 301 },
    { index: 1, width: 256, height: 256, mime_type: 'image/png', sha256: 'normal-a', encoded_bytes: 302 },
    { index: 2, width: 256, height: 256, mime_type: 'image/png', sha256: 'orm-a', encoded_bytes: 303 },
    { index: 3, width: 512, height: 512, mime_type: 'image/png', sha256: 'different-albedo', encoded_bytes: 301 },
  ];
  return {
    asset: { sha256: 'glb', glb_bytes: 1000, images },
    gltf: { textures: images.map(image => ({ source: image.index })), materials: [{
      extras: { source_id: 'mat.source.1', material_upgrade_version: 1, material_profile: 'wood' },
      pbrMetallicRoughness: { baseColorTexture: { index: 0 }, metallicRoughnessTexture: { index: 2 } }, normalTexture: { index: 1 },
    }] },
    refinement: { albedo: {
      plan: { images: [{ refined_from_image_id: 'image.1', mobile_size: [512, 512] }],
        materials: [{ source_id: 'mat.source.1', source_image_id: 'image.1', action: 'refine_albedo' }] },
      bindings: [{ material_source_id: 'mat.source.1', replacement_image_name: 'albedo.refined.image.1' }],
    } },
    delivery: { exports: [{ tier: 'mobile', sha256: 'glb', bytes: 1000, textures: images.map((image, index) => ({
      ...image, image: index === 0 ? 'albedo.refined.image.1' : `delivery.${index}`,
      profile: index === 1 || index === 2 ? 'wood' : null, channel: index === 1 ? 'normal' : index === 2 ? 'orm' : null,
      source_opacity: { fully_opaque: index !== 0 },
    })) }] },
  };
}
const inspect = value => validateRefinedImageDelivery(value.asset, value.gltf, value.refinement, value.delivery, 'mobile');

test('Refinement delivery accepts exact image bindings and rejects same-size albedo/profile swaps', () => {
  const valid = fixture();
  assert.equal(inspect(valid).pass, true);
  valid.gltf.materials[0].pbrMetallicRoughness.baseColorTexture.index = 3;
  assert.equal(inspect(valid).pass, false, 'Another declared same-sized image must not satisfy this material binding.');
  const detail = fixture();
  detail.gltf.materials[0].normalTexture.index = 2;
  assert.equal(inspect(detail).pass, false, 'A same-sized ORM image must not satisfy the normal profile binding.');
});

test('Refinement delivery rejects lost alpha encoding and modified manifest provenance', () => {
  const alpha = fixture(); alpha.asset.images[0].mime_type = 'image/jpeg';
  assert.equal(inspect(alpha).pass, false);
  const provenance = fixture(); provenance.delivery.exports[0].sha256 = 'stale-glb';
  assert.equal(inspect(provenance).pass, false);
});

test('Lossless PNG identity handles all scanline filters and still detects a one-code pixel change', () => {
  const pixels=Buffer.from(Array.from({length:3*5*4},(_,i)=>i%4===3?255:(i*17)%256));
  const png=(filters,rgba=true)=>{
    const channels=rgba?4:3,stride=3*channels,scan=Buffer.alloc(5*(stride+1));
    const rows=Array.from({length:5},(_,y)=>Buffer.from(Array.from({length:stride},(_,x)=>pixels[(y*3+Math.floor(x/channels))*4+x%channels])));
    const paeth=(a,b,c)=>{const p=a+b-c,d=[Math.abs(p-a),Math.abs(p-b),Math.abs(p-c)];return d[0]<=d[1]&&d[0]<=d[2]?a:d[1]<=d[2]?b:c;};
    for(let y=0;y<5;y++){const f=filters[y];scan[y*(stride+1)]=f;for(let x=0;x<stride;x++){
      const a=x>=channels?rows[y][x-channels]:0,b=y?rows[y-1][x]:0,c=y&&x>=channels?rows[y-1][x-channels]:0;
      scan[y*(stride+1)+1+x]=(rows[y][x]-(f===0?0:f===1?a:f===2?b:f===3?Math.floor((a+b)/2):paeth(a,b,c)))&255;
    }}
    const chunk=(type,bytes)=>{const out=Buffer.alloc(bytes.length+12);out.writeUInt32BE(bytes.length);out.write(type,4);bytes.copy(out,8);return out;};
    const header=Buffer.alloc(13);header.writeUInt32BE(3);header.writeUInt32BE(5,4);header[8]=8;header[9]=rgba?6:2;
    // Chunk CRCs are irrelevant to this focused pixel-decoder fixture.
    return Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),chunk('IHDR',header),chunk('IDAT',deflateSync(scan)),chunk('IEND',Buffer.alloc(0))]);
  };
  const expected=decodedPngRgbaHash(png([0,0,0,0,0]));
  assert.equal(decodedPngRgbaHash(png([0,1,2,3,4])),expected);
  assert.equal(decodedPngRgbaHash(png([0,1,2,3,4],false)),expected);
  pixels[0]++;
  assert.notEqual(decodedPngRgbaHash(png([0,1,2,3,4])),expected);
});
