import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';
import { compareTextureAlpha, createMaterialUvAdapter, khrTextureMatrix } from './material_uv_adapter.js';

test('QA detail UV matrix follows KHR T * R * S including anisotropic rotation', () => {
  for (const transform of [{}, { offset: [0.3, -0.4], scale: [2, 3], rotation: 0.4 },
    { scale: [3, 7], rotation: Math.PI / 2 }]) {
    const matrix = khrTextureMatrix(THREE, { extensions: { KHR_texture_transform: transform } });
    const [sx, sy] = transform.scale || [1, 1], [ox, oy] = transform.offset || [0, 0], angle = transform.rotation || 0;
    for (const [u, v] of [[0, 0], [1, 0], [0, 1], [0.23, -0.76]]) {
      const actual = new THREE.Vector3(u, v, 1).applyMatrix3(matrix);
      const expected = [ox + Math.cos(angle) * sx * u - Math.sin(angle) * sy * v,
        oy + Math.sin(angle) * sx * u + Math.cos(angle) * sy * v, 1];
      actual.toArray().forEach((value, index) => assert.ok(Math.abs(value - expected[index]) < 1e-12));
    }
  }
});

test('Alpha identity uses declared upload orientation and still rejects alpha loss or pixel movement', () => {
  const source = { width: 2, height: 3, alpha: Uint8Array.from([226, 255, 255, 244, 249, 252]) };
  const flipped = { width: 2, height: 3, alpha: Uint8Array.from([249, 252, 255, 244, 226, 255]) };
  const result = compareTextureAlpha(source, flipped, true, false);
  assert.equal(result.max_alpha_error, 0); assert.ok(result.raw_max_alpha_error > 0);
  assert.equal(compareTextureAlpha(source, flipped, true, true).max_alpha_error > 0, true);
  const opaque = { ...flipped, alpha: new Uint8Array(6).fill(255) };
  assert.equal(compareTextureAlpha(source, opaque, true, false).max_alpha_error, 29);
  const moved = { ...flipped, alpha: Uint8Array.from([252, 249, 255, 244, 226, 255]) };
  assert.ok(compareTextureAlpha(source, moved, true, false).max_alpha_error > 0);
});

test('QA detail texture sharing preserves independent normal/ORM uniforms and basecolor UVs', () => {
  const parser = { associations: new Map(), json: { textures: [{ source: 0 }, { source: 1 }], materials: [] } };
  const images = [{ width: 512, height: 512 }, { width: 512, height: 512 }];
  const meshes = [0, 1].map(index => {
    const transform = { offset: [index * 0.2, 0], scale: [2 + index, 3], rotation: index * Math.PI / 2 };
    const info = textureIndex => ({ index: textureIndex, extensions: { KHR_texture_transform: transform } });
    const makeTexture = textureIndex => {
      const texture = new THREE.Texture(images[textureIndex]);
      texture.repeat.fromArray(transform.scale); texture.offset.fromArray(transform.offset); texture.rotation = transform.rotation;
      parser.associations.set(texture, { type: 'textures', index: textureIndex }); return texture;
    };
    const base = new THREE.Texture({ width: 64, height: 64 }); base.repeat.set(7, 11);
    const material = new THREE.MeshStandardMaterial({ map: base, normalMap: makeTexture(0),
      roughnessMap: makeTexture(1), metalnessMap: makeTexture(1) });
    material.name = `test${index}`; material.userData.material_upgrade_version = 1; material.normalScale.set(0.4, -0.4);
    parser.associations.set(material, { type: 'materials', index });
    parser.json.materials.push({ normalTexture: info(0), pbrMetallicRoughness: { metallicRoughnessTexture: info(1) } });
    return new THREE.Mesh(new THREE.PlaneGeometry(), material);
  });
  const adapter = createMaterialUvAdapter(THREE, parser);
  meshes.forEach(mesh => adapter.apply(mesh));
  assert.equal(meshes[0].material.normalMap, meshes[1].material.normalMap);
  assert.equal(meshes[0].material.roughnessMap, meshes[1].material.metalnessMap);
  const shaders = meshes.map(mesh => {
    const shader = { vertexShader: THREE.ShaderLib.standard.vertexShader, fragmentShader: THREE.ShaderLib.standard.fragmentShader, uniforms: {} };
    mesh.material.onBeforeCompile(shader); return shader;
  });
  assert.notDeepEqual(shaders[0].uniforms.qaNormalUvTransform.value.elements, shaders[1].uniforms.qaNormalUvTransform.value.elements);
  for (const shader of shaders) {
    assert.match(shader.fragmentShader, /dFdx\( vQaNormalUv.st \)/);
    assert.match(shader.fragmentShader, /texture2D\( normalMap, vQaNormalUv \)/);
    assert.match(shader.fragmentShader, /texture2D\( roughnessMap, vQaOrmUv \)/);
    assert.match(shader.fragmentShader, /#include <map_fragment>/);
  }
  const report = adapter.report();
  assert.equal(report.pass, true); assert.equal(report.compiled_materials, 2);
  assert.equal(report.original_detail_texture_instances, 6); assert.equal(report.shared_detail_texture_instances, 2);
  assert.ok(report.materials.every(material => material.basecolor_uv_unchanged && material.normal_scale_unchanged));
  meshes[0].geometry.setAttribute('tangent', new THREE.Float32BufferAttribute(new Float32Array(16), 4));
  assert.throws(() => adapter.apply(meshes[0]), /derivative tangents/);
});
