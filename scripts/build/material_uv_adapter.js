/** Local QA compatibility adapter for three.js r128, not a production renderer.
 * r128 shares one transformed vUv among base color, normals and metallic/roughness.
 * Keep the reference renderer/light response, but sample upgraded maps with their
 * own exported transforms. Image/sampler sharing does not discard those transforms.
 */
// KHR_texture_transform defines T * R(+theta) * S. r128's Texture.matrix uses
// S * R(-theta), so copying that legacy matrix is wrong for rotated detail maps.
// https://github.com/KhronosGroup/glTF/tree/main/extensions/2.0/Khronos/KHR_texture_transform
export function khrTextureMatrix(THREE, info) {
  const transform = info?.extensions?.KHR_texture_transform || {};
  const [sx, sy] = transform.scale || [1, 1], [ox, oy] = transform.offset || [0, 0];
  const angle = transform.rotation || 0, c = Math.cos(angle), s = Math.sin(angle);
  return new THREE.Matrix3().set(c * sx, -s * sy, ox, s * sx, c * sy, oy, 0, 0, 1);
}

/** Compare image alpha in the texture's declared UV orientation, not file rows.
 * Source CanvasTexture uploads flip Y; glTF pixels are already oriented for an
 * unflipped upload. Preserve pixel identity after this required conversion.
 */
export function compareTextureAlpha(source, actual, sourceFlipY, actualFlipY) {
  const sameDimensions = !!actual && source.width === actual.width && source.height === actual.height;
  if (!sameDimensions) return { same_dimensions: false, max_alpha_error: null, raw_max_alpha_error: null,
    flipped_rows_for_comparison: sourceFlipY !== actualFlipY };
  let maxError = 0, rawMaxError = 0;
  const flip = sourceFlipY !== actualFlipY;
  for (let y = 0; y < source.height; y++) for (let x = 0; x < source.width; x++) {
    const index = y * source.width + x;
    const actualIndex = (flip ? source.height - 1 - y : y) * source.width + x;
    maxError = Math.max(maxError, Math.abs(source.alpha[index] - actual.alpha[actualIndex]));
    rawMaxError = Math.max(rawMaxError, Math.abs(source.alpha[index] - actual.alpha[index]));
  }
  return { same_dimensions: true, max_alpha_error: maxError, raw_max_alpha_error: rawMaxError, flipped_rows_for_comparison: flip };
}

export function createMaterialUvAdapter(THREE, parser) {
  if (THREE.REVISION !== '128') throw new Error('The QA UV adapter requires pinned three.js r128.');
  const records = new Map(), sharedTextures = new Map(), originalTextures = new Set();
  const imageIds = new WeakMap();
  let nextImageId = 0;
  const equal = (a, b) => a.length === b.length && a.every((value, i) => Math.abs(value - b[i]) < 1e-10);
  const matrix = texture => { if (texture.matrixAutoUpdate) texture.updateMatrix(); return texture.matrix.clone(); };
  const snapshot = texture => ({ matrix: matrix(texture).toArray(), repeat: texture.repeat.toArray(),
    offset: texture.offset.toArray(), rotation: texture.rotation, center: texture.center.toArray() });
  const textureKey = texture => {
    const image = texture.image;
    if (!image || typeof image !== 'object') throw new Error('Upgraded detail texture has no decoded image.');
    if (!imageIds.has(image)) imageIds.set(image, nextImageId++);
    const association = parser.associations.get(texture);
    const definition = association?.type === 'textures' ? parser.json.textures[association.index] : null;
    const source = definition?.source ?? definition?.extensions?.KHR_texture_basisu?.source;
    // Different sampler/color-space/storage states must retain separate uploads.
    return JSON.stringify([source === undefined ? `image:${imageIds.get(image)}` : `gltf:${source}`,
      texture.wrapS, texture.wrapT, texture.magFilter, texture.minFilter, texture.anisotropy,
      texture.format, texture.internalFormat, texture.type, texture.encoding, texture.flipY,
      texture.generateMipmaps, texture.premultiplyAlpha, texture.unpackAlignment]);
  };
  const share = texture => {
    originalTextures.add(texture);
    const key = textureKey(texture);
    if (!sharedTextures.has(key)) sharedTextures.set(key, texture);
    return sharedTextures.get(key);
  };
  const replaceChunk = (shader, name, substitute) => {
    const token = `#include <${name}>`;
    if (shader.split(token).length !== 2) throw new Error(`Unexpected r128 shader chunk: ${name}`);
    return shader.replace(token, substitute(THREE.ShaderChunk[name]));
  };

  function apply(mesh) {
    for (const material of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) {
      if (material.userData?.material_upgrade_version !== 1) continue;
      if (!mesh.geometry.attributes.uv || mesh.geometry.attributes.tangent || material.vertexTangents) {
        throw new Error(`QA upgraded material requires UV0 and derivative tangents: ${mesh.name}`);
      }
      if (records.has(material)) continue;
      if (!material.isMeshStandardMaterial || material.normalMapType !== THREE.TangentSpaceNormalMap ||
          material.clearcoatNormalMap || material.bumpMap || !material.normalMap || !material.roughnessMap || !material.metalnessMap) {
        throw new Error(`Unsupported upgraded material in the r128 QA adapter: ${material.name}`);
      }
      const association = parser.associations.get(material);
      const definition = association?.type === 'materials' ? parser.json.materials[association.index] : null;
      if (!definition) throw new Error(`Missing glTF material association: ${material.name}`);
      for (const info of [definition.normalTexture, definition.pbrMetallicRoughness?.metallicRoughnessTexture, definition.occlusionTexture]) {
        if (info && (info.extensions?.KHR_texture_transform?.texCoord ?? info.texCoord ?? 0) !== 0) {
          throw new Error(`QA upgraded map requires TEXCOORD_0: ${material.name}`);
        }
      }
      const transforms = Object.fromEntries(['normalMap', 'roughnessMap', 'metalnessMap', 'aoMap']
        .filter(slot => material[slot]).map(slot => [slot, snapshot(material[slot])]));
      if (!equal(transforms.roughnessMap.matrix, transforms.metalnessMap.matrix) ||
          (transforms.aoMap && !equal(transforms.roughnessMap.matrix, transforms.aoMap.matrix))) {
        throw new Error(`QA combined ORM transforms differ: ${material.name}`);
      }
      const normalMatrix = khrTextureMatrix(THREE, definition.normalTexture);
      const ormMatrix = khrTextureMatrix(THREE, definition.pbrMetallicRoughness.metallicRoughnessTexture);
      for (const [slot, info] of [['normalMap', definition.normalTexture], ['roughnessMap', definition.pbrMetallicRoughness.metallicRoughnessTexture]]) {
        const transform = info?.extensions?.KHR_texture_transform || {}, texture = material[slot];
        if (!equal(texture.offset.toArray(), transform.offset || [0, 0]) || !equal(texture.repeat.toArray(), transform.scale || [1, 1]) ||
            Math.abs(texture.rotation - (transform.rotation || 0)) > 1e-10 || !equal(texture.center.toArray(), [0, 0])) {
          throw new Error(`Loaded detail transform differs from exported glTF: ${material.name}/${slot}`);
        }
      }
      const uniforms = { qaNormalUvTransform: { value: normalMatrix.clone() }, qaOrmUvTransform: { value: ormMatrix.clone() } };
      const record = { material, transforms, uniforms, compiled: 0, baseMap: material.map,
        baseTransform: material.map ? snapshot(material.map) : null, normalScale: material.normalScale.toArray(),
        expectedNormalMatrix: normalMatrix.toArray(), expectedOrmMatrix: ormMatrix.toArray(),
        gltfNormalTransform: definition.normalTexture?.extensions?.KHR_texture_transform || null,
        gltfOrmTransform: definition.pbrMetallicRoughness?.metallicRoughnessTexture?.extensions?.KHR_texture_transform || null };
      // Capture every per-material transform before replacing Texture references.
      for (const slot of Object.keys(transforms)) material[slot] = share(material[slot]);
      material.onBeforeCompile = shader => {
        Object.assign(shader.uniforms, uniforms);
        const varyings = '\nvarying vec2 vQaNormalUv;\nvarying vec2 vQaOrmUv;\n';
        shader.vertexShader = replaceChunk(shader.vertexShader, 'uv_pars_vertex', chunk => chunk + varyings +
          'uniform mat3 qaNormalUvTransform;\nuniform mat3 qaOrmUvTransform;\n');
        shader.vertexShader = replaceChunk(shader.vertexShader, 'uv_vertex', chunk => chunk +
          '\nvQaNormalUv = (qaNormalUvTransform * vec3(uv, 1.0)).xy;\nvQaOrmUv = (qaOrmUvTransform * vec3(uv, 1.0)).xy;\n');
        shader.fragmentShader = replaceChunk(shader.fragmentShader, 'uv_pars_fragment', chunk => chunk + varyings);
        // Both the sample and dFdx/dFdy tangent basis use the transformed normal UV.
        // The original faceDirection / double-sided / flipped-side logic stays intact.
        for (const name of ['normalmap_pars_fragment', 'normal_fragment_maps']) {
          shader.fragmentShader = replaceChunk(shader.fragmentShader, name, chunk => chunk.replace(/\bvUv\b/g, 'vQaNormalUv'));
        }
        for (const name of ['roughnessmap_fragment', 'metalnessmap_fragment']) {
          shader.fragmentShader = replaceChunk(shader.fragmentShader, name, chunk => chunk.replace(/\bvUv\b/g, 'vQaOrmUv'));
        }
        if (material.aoMap) shader.fragmentShader = replaceChunk(shader.fragmentShader, 'aomap_fragment', chunk => chunk.replace(/\bvUv2\b/g, 'vQaOrmUv'));
        record.compiled++;
        record.shaderContract = shader.fragmentShader.includes('dFdx( vQaNormalUv.st )') &&
          shader.fragmentShader.includes('dFdy( vQaNormalUv.st )') &&
          shader.fragmentShader.includes('texture2D( normalMap, vQaNormalUv )') &&
          shader.fragmentShader.includes('texture2D( roughnessMap, vQaOrmUv )') &&
          shader.fragmentShader.includes('texture2D( metalnessMap, vQaOrmUv )') &&
          shader.fragmentShader.includes('#include <map_fragment>') &&
          shader.vertexShader.includes('vUv = ( uvTransform * vec3( uv, 1 ) ).xy;');
      };
      material.customProgramCacheKey = () => 'qa-r128-independent-detail-uv-v1';
      material.needsUpdate = true;
      records.set(material, record);
    }
  }

  function report() {
    const failures = [];
    const materials = [...records.values()].map(record => {
      const { material, transforms, uniforms } = record;
      const matricesPreserved = equal(uniforms.qaNormalUvTransform.value.elements, record.expectedNormalMatrix) &&
        equal(uniforms.qaOrmUvTransform.value.elements, record.expectedOrmMatrix);
      const baseUnchanged = material.map === record.baseMap && (!material.map || equal(matrix(material.map).elements, record.baseTransform.matrix));
      const normalScaleUnchanged = equal(material.normalScale.toArray(), record.normalScale);
      if (!matricesPreserved || !baseUnchanged || !normalScaleUnchanged || (record.compiled && !record.shaderContract)) failures.push(material.name);
      return { name: material.name, source_id: material.userData.source_id, profile: material.userData.material_profile,
        matrices_match_khr_export: matricesPreserved, basecolor_uv_unchanged: baseUnchanged,
        normal_scale_unchanged: normalScaleUnchanged, shader_compilations: record.compiled,
        shader_contract_pass: record.compiled ? record.shaderContract : null,
        loader_detail_transforms: transforms, normal_uniform_matrix: uniforms.qaNormalUvTransform.value.toArray(),
        orm_uniform_matrix: uniforms.qaOrmUvTransform.value.toArray(),
        gltf_normal_transform: record.gltfNormalTransform, gltf_orm_transform: record.gltfOrmTransform };
    });
    return { adapter: 'qa-r128-independent-detail-uv-v1', scope: 'QA only; independent exported detail UVs with shared image/sampler Texture instances. Production viewer will use a separately pinned modern renderer.',
      pass: !failures.length, failures, upgraded_materials: records.size,
      original_detail_texture_instances: originalTextures.size, shared_detail_texture_instances: sharedTextures.size,
      compiled_materials: materials.filter(material => material.shader_compilations > 0).length, materials };
  }
  return { apply, report };
}
