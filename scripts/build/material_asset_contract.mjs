/** Pure GLB image/factor/UV inspection shared by both material review stages. */
import { createHash } from 'node:crypto';
import { inflateSync } from 'node:zlib';
import { inspectGlb } from './extract_original.mjs';

// Canonical lossless pixels for generated RGB/RGBA 8-bit noninterlaced PNGs.
// glTF export may reencode PNG compression without changing a single pixel.
// Unsupported PNG formats return null, so byte identity remains mandatory.
export function decodedPngRgbaHash(buffer) {
  if (buffer.length < 33 || buffer.readUInt32BE(0) !== 0x89504e47) return null;
  const width=buffer.readUInt32BE(16),height=buffer.readUInt32BE(20),color=buffer[25];
  if(buffer[24]!==8||![2,6].includes(color)||buffer[26]!==0||buffer[27]!==0||buffer[28]!==0)return null;
  const channels=color===6?4:3,stride=width*channels,parts=[];
  for(let offset=8;offset+12<=buffer.length;){const size=buffer.readUInt32BE(offset),type=buffer.toString('ascii',offset+4,offset+8);
    if(offset+12+size>buffer.length)throw new Error('Truncated PNG chunk.');
    if(type==='IDAT')parts.push(buffer.subarray(offset+8,offset+8+size));offset+=12+size;}
  const raw=inflateSync(Buffer.concat(parts));if(raw.length!==height*(stride+1))throw new Error('Unexpected PNG scanline dimensions.');
  const pixels=Buffer.alloc(height*stride),rgba=Buffer.alloc(width*height*4,255);
  const paeth=(a,b,c)=>{const p=a+b-c,pa=Math.abs(p-a),pb=Math.abs(p-b),pc=Math.abs(p-c);return pa<=pb&&pa<=pc?a:pb<=pc?b:c;};
  for(let y=0;y<height;y++){const filter=raw[y*(stride+1)];if(filter>4)throw new Error('Unknown PNG row filter.');
    for(let x=0;x<stride;x++){const a=x>=channels?pixels[y*stride+x-channels]:0,b=y?pixels[(y-1)*stride+x]:0,c=y&&x>=channels?pixels[(y-1)*stride+x-channels]:0;
      const predictor=filter===0?0:filter===1?a:filter===2?b:filter===3?Math.floor((a+b)/2):paeth(a,b,c);
      pixels[y*stride+x]=(raw[y*(stride+1)+1+x]+predictor)&255;}
  }
  for(let i=0;i<width*height;i++){rgba[i*4]=pixels[i*channels];rgba[i*4+1]=pixels[i*channels+1];rgba[i*4+2]=pixels[i*channels+2];if(channels===4)rgba[i*4+3]=pixels[i*channels+3];}
  return createHash('sha256').update(`${width}x${height}:RGBA8:`).update(rgba).digest('hex');
}

export function validateRefinedImageDelivery(asset, gltf, refinement, delivery, tier, { decodedDeliveryImages = new Map() } = {}) {
  const failures = [], checks = [];
  const identical=(image,declared)=>!!image&&!!declared&&((image.sha256===declared.sha256&&image.encoded_bytes===declared.encoded_bytes)||
    (image.mime_type==='image/png'&&!!image.decoded_rgba_sha256&&image.decoded_rgba_sha256===decodedDeliveryImages.get(declared.sha256)));
  const exported = delivery.exports.find(record => record.tier === tier);
  if (!exported || exported.sha256 !== asset.sha256 || exported.bytes !== asset.glb_bytes) failures.push('Delivery report does not identify this exact GLB.');
  const plan = refinement.albedo.plan;
  const imagePlans = new Map(plan.images.map(record => [record.refined_from_image_id, record]));
  const materials = new Map((gltf.materials || []).map((material, index) => [material.extras?.source_id, { material, index }]));
  const bindings = new Map(refinement.albedo.bindings.map(binding => [binding.material_source_id, binding]));
  const imageFor = info => info && asset.images[gltf.textures[info.index].source];
  for (const record of plan.materials.filter(record => record.action === 'refine_albedo')) {
    const target = imagePlans.get(record.source_image_id), bound = bindings.get(record.source_id);
    const raw = materials.get(record.source_id)?.material;
    const actual = imageFor(raw?.pbrMetallicRoughness?.baseColorTexture);
    const declared = exported?.textures.find(texture => texture.image === bound?.replacement_image_name);
    const expected = target?.[`${tier}_size`];
    const pass = !!actual && !!declared && !!expected && actual.width === expected[0] && actual.height === expected[1] &&
      actual.width === declared.width && actual.height === declared.height &&
      identical(actual,declared) &&
      (declared.source_opacity?.fully_opaque !== false || actual.mime_type === 'image/png');
    const check = { source_id: record.source_id, source_image_id: record.source_image_id,
      expected_size: expected || null, actual_size: actual ? [actual.width, actual.height] : null,
      delivery_size: declared ? [declared.width, declared.height] : null,
      embedded_sha256: actual?.sha256 || null, delivery_sha256: declared?.sha256 || null, pass };
    checks.push(check); if (!pass) failures.push(`Refined basecolor delivery size/alpha encoding differs: ${record.source_id}`);
  }
  const detailSize = tier === 'mobile' ? 256 : 1024;
  let detailChecks = 0;
  for (const material of gltf.materials || []) if (material.extras?.material_upgrade_version === 1) {
    for (const [slot, info] of [['normal', material.normalTexture], ['ORM', material.pbrMetallicRoughness?.metallicRoughnessTexture]]) {
      const image = imageFor(info); detailChecks++;
      const declared = exported?.textures.find(texture => texture.profile === material.extras.material_profile && texture.channel === slot.toLowerCase());
      if (!image || image.width !== detailSize || image.height !== detailSize || image.mime_type !== 'image/png') {
        failures.push(`${material.extras.source_id}/${slot} is not a lossless ${detailSize}px delivery map.`);
      }
      if (!identical(image,declared)) {
        failures.push(`${material.extras.source_id}/${slot} is not the exact declared profile delivery image.`);
      }
    }
  }
  for (const image of asset.images) if (!exported?.textures.some(texture => texture.width === image.width && texture.height === image.height &&
      identical(image,texture))) {
    failures.push(`GLB image ${image.index} does not match an exact image in the delivery manifest.`);
  }
  return { pass: !failures.length, failures, refined_material_image_checks: checks.length,
    detail_map_checks: detailChecks, checks,
    reencoded_lossless_images:asset.images.filter(image=>!exported?.textures.some(t=>image.sha256===t.sha256)&&exported?.textures.some(t=>identical(image,t))).map(image=>({index:image.index,decoded_rgba_sha256:image.decoded_rgba_sha256})),
    scope: 'Actual embedded image dimensions and exact bound image identity versus the authored plan and exact-GLB-hash delivery manifest. PNG reencoding is accepted only with identical decoded RGBA pixels; no tolerance, alignment search or histogram comparison.' };
}

function validateMaterialExport(gltf, upgradePlan, baselineGltf) {
  const failures = [], materials = [];
  const planById = new Map(upgradePlan.materials.map(record => [record.source_id, record]));
  const baselineById = new Map(baselineGltf.materials.filter(material => material.extras?.source_id)
    .map(material => [material.extras.source_id, material]));
  const observed = new Set();
  const probes = [[0, 0], [1, 0], [0, 1], [0.23, 0.71]];
  const numbersEqual = (a, b, tolerance = 1e-6) => a.length === b.length && a.every((value, i) => Math.abs(value - b[i]) <= tolerance);
  const transformed = (info, [u, v]) => {
    const transform = info?.extensions?.KHR_texture_transform || {};
    const [sx, sy] = transform.scale || [1, 1], [x, y] = transform.offset || [0, 0], angle = transform.rotation || 0;
    return [x + Math.cos(angle) * sx * u - Math.sin(angle) * sy * v,
      y + Math.sin(angle) * sx * u + Math.cos(angle) * sy * v];
  };
  for (const material of gltf.materials || []) {
    const id = material.extras?.source_id, record = planById.get(id), baseline = baselineById.get(id);
    if (!id || !baseline) continue;
    observed.add(id);
    const problems = [], pbr = material.pbrMetallicRoughness || {}, oldPbr = baseline.pbrMetallicRoughness || {};
    if (!numbersEqual(pbr.baseColorFactor || [1, 1, 1, 1], oldPbr.baseColorFactor || [1, 1, 1, 1])) problems.push('Original basecolor factor/opacity changed.');
    if ((material.alphaMode || 'OPAQUE') !== (baseline.alphaMode || 'OPAQUE') ||
        (material.alphaCutoff ?? 0.5) !== (baseline.alphaCutoff ?? 0.5) || !!material.doubleSided !== !!baseline.doubleSided) problems.push('Original transparency/sidedness changed.');
    if (!numbersEqual(material.emissiveFactor || [0, 0, 0], baseline.emissiveFactor || [0, 0, 0])) problems.push('Original emission factor changed.');
    if (!!pbr.baseColorTexture !== !!oldPbr.baseColorTexture) problems.push('Original basecolor map presence changed.');
    if (pbr.baseColorTexture && oldPbr.baseColorTexture && probes.some(probe =>
      !numbersEqual(transformed(pbr.baseColorTexture, probe), transformed(oldPbr.baseColorTexture, probe), 1e-5))) problems.push('Original basecolor UV changed.');
    if (pbr.baseColorTexture && oldPbr.baseColorTexture &&
        (pbr.baseColorTexture.extensions?.KHR_texture_transform?.texCoord ?? pbr.baseColorTexture.texCoord ?? 0) !==
        (oldPbr.baseColorTexture.extensions?.KHR_texture_transform?.texCoord ?? oldPbr.baseColorTexture.texCoord ?? 0)) problems.push('Original basecolor UV channel changed.');
    let maxUvError = 0;
    if (record?.action === 'microdetail') {
      if (material.extras.material_upgrade_version !== 1 || material.extras.material_profile !== record.profile_id) problems.push('Upgrade version/profile differs from plan.');
      for (const [label, actual, expected] of [
        ['normal strength', material.normalTexture?.scale ?? 1, record.parameters.normal_strength],
        ['roughness factor', pbr.roughnessFactor ?? 1, record.parameters.roughness_factor],
        ['metallic factor', pbr.metallicFactor ?? 1, record.parameters.metallic_factor],
      ]) if (Math.abs(actual - expected) > 1e-6) problems.push(`Exported ${label} ${actual} differs from planned ${expected}.`);
      const mapping = record.detail_mapping, [rx, ry] = mapping.repeat, [dx, dy] = mapping.detail_repeat;
      const angle = mapping.detail_rotation, c = Math.cos(angle), s = Math.sin(angle), ty = dy * (1 - ry);
      for (const [slot, info] of [['normal', material.normalTexture], ['ORM', pbr.metallicRoughnessTexture]]) {
        if (!info) { problems.push(`Missing ${slot} map.`); continue; }
        if ((info.extensions?.KHR_texture_transform?.texCoord ?? info.texCoord ?? 0) !== 0) problems.push(`${slot} does not use original UV0.`);
        for (const probe of probes) {
          // Independent authored-node calculation: F * (T * R * S) * F,
          // where F(u,v)=(u,1-v) converts Blender's UV convention to glTF.
          const [u, v] = probe, bx = rx * dx * u, by = ry * dy * (1 - v);
          const expected = [c * bx - s * by - s * ty, 1 - (s * bx + c * by + c * ty)];
          const actual = transformed(info, probe);
          maxUvError = Math.max(maxUvError, ...actual.map((value, axis) => Math.abs(value - expected[axis])));
        }
      }
      if (maxUvError > 1e-5) problems.push(`Exported normal/ORM UV differs from authored plan by ${maxUvError}.`);
    } else if (material.extras.material_upgrade_version === 1) problems.push('Unexpected upgrade of a preserved material.');
    if (problems.length) failures.push({ source_id: id, name: material.name, failures: problems });
    materials.push({ source_id: id, upgraded: record?.action === 'microdetail', pass: !problems.length, max_detail_uv_probe_error: maxUvError });
  }
  for (const id of baselineById.keys()) if (!observed.has(id)) failures.push({ source_id: id, failures: ['Original material missing from export.'] });
  return { pass: !failures.length, failures, source_materials_checked: observed.size,
    upgraded_materials_checked: materials.filter(material => material.upgraded).length,
    max_detail_uv_probe_error: Math.max(0, ...materials.map(material => material.max_detail_uv_probe_error)),
    factor_tolerance: 1e-6, uv_tolerance: 1e-5, uv_probes: probes,
    scope: 'Exported normal strength and PBR factors plus independent F*M*F UV probes from upgrade-plan; baseline source material identity, basecolor factor/opacity, UV, emission and transparency retained.', materials };
}

function imageDimensions(bytes, mime) {
  if (mime === 'image/png' && bytes.length >= 24 && bytes.readUInt32BE(0) === 0x89504e47) return { width: bytes.readUInt32BE(16), height: bytes.readUInt32BE(20) };
  if (mime === 'image/jpeg' && bytes[0] === 0xff && bytes[1] === 0xd8) {
    let offset = 2;
    while (offset + 4 < bytes.length) {
      if (bytes[offset] !== 0xff) { offset++; continue; }
      while (bytes[offset] === 0xff) offset++;
      const marker = bytes[offset++];
      if (marker === 0xd9 || marker === 0xda) break;
      if (marker === 0x01 || (marker >= 0xd0 && marker <= 0xd7)) continue;
      const length = bytes.readUInt16BE(offset);
      if ([0xc0, 0xc1, 0xc2, 0xc3, 0xc5, 0xc6, 0xc7, 0xc9, 0xca, 0xcb, 0xcd, 0xce, 0xcf].includes(marker)) {
        return { width: bytes.readUInt16BE(offset + 5), height: bytes.readUInt16BE(offset + 3) };
      }
      if (length < 2) break;
      offset += length;
    }
  }
  return null;
}

export function inspectMaterialAsset(buffer, { upgradePlan, baselineGltf }) {
  const gltf = inspectGlb(buffer);
  let bin;
  for (let offset = 12; offset + 8 <= buffer.length;) {
    const length = buffer.readUInt32LE(offset), type = buffer.readUInt32LE(offset + 4);
    if (type === 0x004e4942) bin = buffer.subarray(offset + 8, offset + 8 + length);
    offset += length + 8;
  }
  if (!bin) throw new Error('Expected an embedded GLB binary chunk.');
  const imageUses = new Map();
  const use = (textureInfo, materialIndex, slot) => {
    if (!textureInfo) return;
    const texture = gltf.textures[textureInfo.index], index = texture.source ?? texture.extensions?.KHR_texture_basisu?.source;
    if (!imageUses.has(index)) imageUses.set(index, []);
    imageUses.get(index).push({ material_index: materialIndex, slot });
  };
  const upgraded = [];
  for (const [index, material] of (gltf.materials || []).entries()) {
    use(material.pbrMetallicRoughness?.baseColorTexture, index, 'basecolor');
    use(material.pbrMetallicRoughness?.metallicRoughnessTexture, index, 'metallic_roughness');
    use(material.normalTexture, index, 'normal'); use(material.occlusionTexture, index, 'occlusion');
    use(material.emissiveTexture, index, 'emissive');
    if (material.extras?.material_upgrade_version === 1) upgraded.push({ name: material.name,
      source_id: material.extras.source_id, profile: material.extras.material_profile,
      normal_texture: material.normalTexture?.index ?? null,
      metallic_roughness_texture: material.pbrMetallicRoughness?.metallicRoughnessTexture?.index ?? null });
  }
  const images = (gltf.images || []).map((image, index) => {
    const view = gltf.bufferViews[image.bufferView];
    if (!view || image.uri) throw new Error(`Image ${index} is not embedded in the GLB.`);
    const bytes = bin.subarray(view.byteOffset || 0, (view.byteOffset || 0) + view.byteLength);
    const dimensions = imageDimensions(bytes, image.mimeType);
    return { index, name: image.name || null, mime_type: image.mimeType, encoded_bytes: bytes.length,
      sha256: createHash('sha256').update(bytes).digest('hex'), ...dimensions,
      decoded_rgba_sha256:image.mimeType==='image/png'?decodedPngRgbaHash(bytes):null,
      estimated_rgba8_bytes_with_mips: dimensions ? Math.ceil(dimensions.width * dimensions.height * 4 * 4 / 3) : null,
      usages: imageUses.get(index) || [] };
  });
  const profiles = [...new Set(upgraded.map(material => material.profile))];
  return { glb_bytes: buffer.length, sha256: createHash('sha256').update(buffer).digest('hex'),
    export_contract: validateMaterialExport(gltf, upgradePlan, baselineGltf),
    material_count: gltf.materials?.length || 0, texture_count: gltf.textures?.length || 0,
    image_count: images.length, profiles, upgraded_materials: upgraded,
    unique_image_rgba8_mip_estimate_bytes: images.reduce((sum, image) => sum + (image.estimated_rgba8_bytes_with_mips || 0), 0),
    image_dimensions: images.reduce((summary, image) => { const key = `${image.width || '?'}x${image.height || '?'}`; summary[key] = (summary[key] || 0) + 1; return summary; }, {}),
    missing_upgraded_pbr_maps: upgraded.filter(material => material.normal_texture === null || material.metallic_roughness_texture === null).map(material => material.name),
    images };
}

