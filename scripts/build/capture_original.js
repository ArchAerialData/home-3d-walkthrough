/* Browser-side source inventory. Loaded only by the generated extraction copy. */
(function () {
  'use strict';

  window.__captureOriginal = function captureOriginal() {
    if (window.__extractionManifest) return window.__extractionManifest;
    const s = window.__source;
    const config = window.__extractionConfig;
    const T = s.T;
    s.scene.updateMatrixWorld(true);
    s.cam.updateMatrixWorld(true);
    const objects = [];
    const ids = new Map();
    s.scene.traverse(object => {
      const kind = object.isLight ? 'light' : object.isCamera ? 'camera' :
        object.isScene ? 'scene' : object.isGroup ? 'group' : object.isMesh ? 'mesh' :
        object.isSprite ? 'sprite' : 'object';
      const id = `source.${kind}.${String(objects.length).padStart(6, '0')}`;
      ids.set(object, id);
      objects.push(object);
    });
    const styleIds = new Map(s.styleG.map((group, i) => [group, config.styles[i]]));
    const materialIds = new Map();
    const textureIds = new Map();
    const imageIds = new Map();
    const materials = [];
    const textures = [];
    const images = [];
    const array = value => value ? value.toArray() : null;
    const ancestor = (object, test) => {
      for (let current = object; current; current = current.parent) {
        const result = test(current);
        if (result) return result;
      }
      return null;
    };

    function imageRecord(image) {
      if (!image) return null;
      if (imageIds.has(image)) return imageIds.get(image);
      const id = `image.${String(images.length).padStart(6, '0')}`;
      let canvas = image;
      if (!image.toDataURL) {
        canvas = document.createElement('canvas');
        canvas.width = image.width;
        canvas.height = image.height;
        canvas.getContext('2d').drawImage(image, 0, 0);
      }
      images.push({ source_id: id, path: `textures/${id}.png`, width: canvas.width,
        height: canvas.height, mime_type: 'image/png', data_url: canvas.toDataURL('image/png') });
      imageIds.set(image, id);
      return id;
    }

    function textureRecord(texture) {
      if (!texture) return null;
      if (textureIds.has(texture)) return textureIds.get(texture);
      const id = `texture.${String(textures.length).padStart(6, '0')}`;
      textureIds.set(texture, id);
      texture.updateMatrix();
      textures.push({ source_id: id, image_id: imageRecord(texture.image),
        repeat: array(texture.repeat), offset: array(texture.offset), center: array(texture.center),
        rotation: texture.rotation, matrix: array(texture.matrix), mapping: texture.mapping,
        wrap_s: texture.wrapS, wrap_t: texture.wrapT, flip_y: texture.flipY,
        encoding: texture.encoding, mag_filter: texture.magFilter, min_filter: texture.minFilter,
        anisotropy: texture.anisotropy, premultiply_alpha: texture.premultiplyAlpha,
        generate_mipmaps: texture.generateMipmaps, unpack_alignment: texture.unpackAlignment });
      return id;
    }

    function materialRecord(material) {
      if (materialIds.has(material)) return materialIds.get(material);
      const id = `mat.source.${String(materials.length).padStart(6, '0')}`;
      materialIds.set(material, id);
      const record = { source_id: id, original_name: material.name, name: id, type: material.type,
        color: array(material.color), emissive: array(material.emissive), maps: {} };
      const fields = ['roughness', 'metalness', 'opacity', 'transparent', 'alphaTest', 'side',
        'depthTest', 'depthWrite', 'colorWrite', 'flatShading', 'vertexColors', 'wireframe',
        'emissiveIntensity', 'bumpScale', 'normalMapType', 'aoMapIntensity', 'lightMapIntensity',
        'displacementScale', 'displacementBias', 'polygonOffset', 'polygonOffsetFactor',
        'polygonOffsetUnits', 'blending', 'blendSrc', 'blendDst', 'blendEquation', 'premultipliedAlpha',
        'dithering', 'toneMapped', 'visible', 'fog', 'rotation', 'sizeAttenuation'];
      for (const field of fields) if (material[field] !== undefined) record[field] = material[field];
      if (material.normalScale) record.normalScale = array(material.normalScale);
      for (const slot of ['map', 'bumpMap', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap',
        'emissiveMap', 'alphaMap', 'lightMap', 'displacementMap', 'envMap']) {
        if (material[slot]) record.maps[slot] = textureRecord(material[slot]);
      }
      material.name = id;
      material.userData = { ...material.userData, source_id: id };
      materials.push(record);
      return id;
    }

    const nodes = objects.map(object => {
      const styleId = ancestor(object, candidate => styleIds.get(candidate));
      const roofMember = !!ancestor(object, candidate => candidate === s.roofG);
      const wallAMember = !!ancestor(object, candidate => candidate === s.wallA);
      const id = ids.get(object);
      const record = { source_id: id, original_name: object.name, name: id, type: object.type,
        parent_id: ids.get(object.parent) || null, style_id: styleId,
        roof_member: roofMember, wall_a_member: wallAMember, visible: object.visible,
        effective_visible: !ancestor(object, candidate => candidate.visible === false),
        matrix_world: array(object.matrixWorld), matrix_local: array(object.matrix),
        position: array(object.position), quaternion: array(object.quaternion), scale: array(object.scale),
        geometry: null, bounds_world: null, material_ids: [], cast_shadow: object.castShadow,
        receive_shadow: object.receiveShadow, render_order: object.renderOrder,
        frustum_culled: object.frustumCulled };
      if (object.material) {
        record.material_ids = (Array.isArray(object.material) ? object.material : [object.material]).map(materialRecord);
      }
      if (object.isMesh && object.geometry) {
        const geo = object.geometry;
        const attribute = name => geo.getAttribute(name) ? Array.from(geo.getAttribute(name).array) : [];
        const indices = geo.index ? Array.from(geo.index.array) : [];
        record.geometry = { positions: attribute('position'), normals: attribute('normal'), uvs: attribute('uv'),
          indices, indexed: !!geo.index, groups: geo.groups.map(group => ({ ...group })),
          draw_range: { start: geo.drawRange.start, count: Number.isFinite(geo.drawRange.count) ? geo.drawRange.count : null },
          triangle_count: (geo.index ? geo.index.count : geo.getAttribute('position').count) / 3 };
        const bounds = new T.Box3();
        const point = new T.Vector3();
        const position = geo.getAttribute('position');
        for (let i = 0; i < position.count; i++) {
          bounds.expandByPoint(point.fromBufferAttribute(position, i).applyMatrix4(object.matrixWorld));
        }
        record.bounds_world = { min: array(bounds.min), max: array(bounds.max) };
      }
      if (object.isLight) {
        record.light = { color: array(object.color), intensity: object.intensity };
        for (const field of ['distance', 'decay', 'angle', 'penumbra']) {
          if (object[field] !== undefined) record.light[field] = object[field];
        }
        if (object.groundColor) record.light.ground_color = array(object.groundColor);
        if (object.target) record.light.target_id = ids.get(object.target) || null;
      }
      if (object.isSprite) record.sprite = { center: array(object.center) };
      object.name = id;
      object.userData = { ...object.userData, source_id: id, source_type: object.type,
        source_visible: object.visible, style_id: styleId, roof_member: roofMember, wall_a_member: wallAMember };
      return record;
    });
    const camera = { type: s.cam.type, fov: s.cam.fov, near: s.cam.near, far: s.cam.far,
      aspect: s.cam.aspect, position: array(s.cam.position), quaternion: array(s.cam.quaternion),
      matrix_world: array(s.cam.matrixWorld), rotation_order: s.cam.rotation.order,
      eye: s.EYE, collision_radius: s.R, spawn: { ...s.pos, yaw: s.yaw, pitch: s.pitch },
      orbit: { target: array(s.orbit.t), radius: s.orbit.r, phi: s.orbit.phi, theta: s.orbit.th } };
    const manifest = { schema_version: 1, source_sha256: config.source_sha256, seed: config.seed,
      frame: 'html_feet', units: config.units,
      unit_notice: 'Bootstrap GLB retains source feet. Convert before production glTF delivery, which requires meters.',
      three_revision: T.REVISION, styles: s.STY.map((style, i) => ({ id: config.styles[i], index: i,
        name: style.name, caption: style.cap, layout: style.layout, root_id: ids.get(s.styleG[i]) })),
      nodes, materials, textures, images,
      runtime: { rooms: s.rooms, colliders: s.colliders.map(collider => ({ bounds: collider.slice(0, 4),
        group_id: ids.get(collider[4]) || null })), fans: s.fans.map(fan => ids.get(fan)),
        roof_id: ids.get(s.roofG), label_id: ids.get(s.labelG), wall_a_id: ids.get(s.wallA), camera,
        scene_background: array(s.scene.background), renderer: { output_encoding: s.renderer.outputEncoding,
          tone_mapping: s.renderer.toneMapping, exposure: s.renderer.toneMappingExposure },
        fan_radians_per_second: 2.2, capture_time_seconds: 0, default_style: config.styles[0] },
      statistics: { node_count: nodes.length, mesh_count: nodes.filter(node => node.geometry).length,
        triangle_count: nodes.reduce((sum, node) => sum + (node.geometry?.triangle_count || 0), 0),
        material_count: materials.length, texture_count: textures.length, image_count: images.length,
        sprite_count: nodes.filter(node => node.type === 'Sprite').length,
        style_mesh_counts: Object.fromEntries(config.styles.map(style => [style,
          nodes.filter(node => node.geometry && node.style_id === style).length])) } };
    s.scene.userData = { ...s.scene.userData, source_frame: 'html_feet', source_sha256: config.source_sha256, seed: config.seed };
    window.__extractionManifest = manifest;
    return manifest;
  };
})();
