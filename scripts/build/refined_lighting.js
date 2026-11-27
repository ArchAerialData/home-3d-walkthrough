// Local lighting review. Scene geometry is rendered once; the same depth buffer
// feeds half-resolution contact occlusion. No scene objects are added or moved.
export async function createRefinedLighting({ THREE: T, pane, meshes, importedScene, config, tier }) {
  const renderer = pane.renderer, scene = pane.scene;
  const importedLights = new Set(); importedScene.traverse(object => { if (object.isLight) importedLights.add(object); });
  const lights = []; scene.traverse(object => { if (object.isLight && !importedLights.has(object)) lights.push(object); });
  const savedLights = lights.map(light => ({ light, intensity: light.intensity, color: light.color.clone(),
    groundColor: light.groundColor?.clone(), castShadow: light.castShadow, position: light.position.toArray(),
    shadow: light.shadow && { size: light.shadow.mapSize.toArray(), bias: light.shadow.bias,
      normalBias: light.shadow.normalBias, radius: light.shadow.radius,
      camera: Object.fromEntries(['left', 'right', 'top', 'bottom', 'near', 'far'].map(key => [key, light.shadow.camera[key]])) } }));
  const sun = lights.find(light => light.userData.source_id === config.light_overrides.sun_source_id);
  if (!sun?.isDirectionalLight || lights.length !== 13) throw new Error('Refined lighting requires the original 13 lights and existing sun.');
  const originalEnvironment = scene.environment, originalExposure = renderer.toneMappingExposure;
  const originalToneMapping = renderer.toneMapping;
  const depthBits = renderer.capabilities.isWebGL2 ? 24 : 16;
  const savedMeshes = meshes.map(({ object }) => ({ object, castShadow: object.castShadow, receiveShadow: object.receiveShadow }));
  const materials = new Set(meshes.flatMap(({ object }) => Array.isArray(object.material) ? object.material : [object.material]));
  const savedMaterials = [...materials].map(material => ({ material, envMapIntensity: material.envMapIntensity, shadowSide: material.shadowSide }));
  const hdr = await new Promise((resolve, reject) => new T.RGBELoader().setDataType(T.UnsignedByteType)
    .load(config.environment.path, resolve, undefined, reject));
  const environmentInputSize = { width: hdr.image.width, height: hdr.image.height };
  const pmrem = new T.PMREMGenerator(renderer);
  const environment = pmrem.fromEquirectangular(hdr); hdr.dispose(); pmrem.dispose();
  const architecture = item => /^(wall|roof|ceiling|floor|surface)\./.test(item.object.userData.semantic_name || item.object.name);
  const opaque = object => (Array.isArray(object.material) ? object.material : [object.material])
    .every(material => !material.transparent && material.opacity >= 0.999 && !/glass/.test(material.name));
  const architectureBounds = new T.Box3();
  for (const item of meshes.filter(architecture)) if (item.meta.bounds_world) {
    architectureBounds.expandByPoint(new T.Vector3(...item.meta.bounds_world.min));
    architectureBounds.expandByPoint(new T.Vector3(...item.meta.bounds_world.max));
  }
  const sourceMatrices = new Map(lights.map(light => [light, light.matrixWorld.toArray()]));
  let active = false, size = [0, 0], targets, lastRender = null, contactEnabled = true;
  const postScene = new T.Scene(), postCamera = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const quad = new T.Mesh(new T.PlaneGeometry(2, 2)); quad.frustumCulled = false; postScene.add(quad);
  const vertexShader = 'varying vec2 vUv; void main(){vUv=uv;gl_Position=vec4(position.xy,0.0,1.0);}';
  const aoMaterial = new T.ShaderMaterial({ depthTest: false, depthWrite: false, toneMapped: false,
    uniforms: { tDepth: { value: null }, inverseProjection: { value: new T.Matrix4() },
      texel: { value: new T.Vector2() }, radius: { value: config.contact_ao.radius_ft },
      bias: { value: config.contact_ao.bias_ft }, strength: { value: config.contact_ao.intensity },
      projectionScale: { value: new T.Vector2() }, rangeFade: { value: config.contact_ao.range_fade_ft } }, vertexShader,
    fragmentShader: `precision highp float;
      varying vec2 vUv; uniform sampler2D tDepth; uniform mat4 inverseProjection;
      uniform vec2 texel,projectionScale; uniform float radius,bias,strength,rangeFade;
      vec3 positionAt(vec2 uv){float d=texture2D(tDepth,uv).x;vec4 p=inverseProjection*vec4(uv*2.0-1.0,d*2.0-1.0,1.0);return p.xyz/p.w;}
      void main(){
        float depth=texture2D(tDepth,vUv).x;if(depth>0.999999){gl_FragColor=vec4(1.0);return;}
        vec3 p=positionAt(vUv),r=positionAt(vUv+vec2(texel.x,0.0)),l=positionAt(vUv-vec2(texel.x,0.0));
        vec3 u=positionAt(vUv+vec2(0.0,texel.y)),d=positionAt(vUv-vec2(0.0,texel.y));
        vec3 dx=abs(r.z-p.z)<abs(p.z-l.z)?r-p:p-l,dy=abs(u.z-p.z)<abs(p.z-d.z)?u-p:p-d;
        vec3 n=normalize(cross(dx,dy));
        float jitter=fract(sin(dot(floor(gl_FragCoord.xy),vec2(12.9898,78.233)))*43758.5453)*6.283185;
        vec2 uvRadius=projectionScale*radius/max(-p.z,0.01);float occ=0.0;
        for(int i=0;i<8;i++){
          float a=float(i)*2.399963+jitter,scale=sqrt((float(i)+0.5)/8.0);
          vec2 uv=vUv+vec2(cos(a),sin(a))*uvRadius*scale;
          if(uv.x<0.0||uv.x>1.0||uv.y<0.0||uv.y>1.0)continue;
          vec3 delta=positionAt(uv)-p;float distance=length(delta);
          float horizon=max((dot(n,delta)-bias)/max(distance,0.0001),0.0);
          float falloff=1.0-smoothstep(radius*0.25,radius,distance);
          float depthWeight=1.0-smoothstep(radius,rangeFade,abs(delta.z));occ+=horizon*falloff*depthWeight;
        }
        float ao=clamp(1.0-strength*2.0*occ/8.0,0.35,1.0);gl_FragColor=vec4(vec3(ao),1.0);
      }` });
  const compositeMaterial = new T.ShaderMaterial({ depthTest: false, depthWrite: false, toneMapped: false,
    uniforms: { tColor: { value: null }, tAO: { value: null }, tDepth: { value: null },
      aoTexel: { value: new T.Vector2() }, nearFar: { value: new T.Vector2() },
      colorTexel: { value: new T.Vector2() },
      radius: { value: config.contact_ao.radius_ft }, useAO: { value: 1 } }, vertexShader,
    fragmentShader: `precision highp float;varying vec2 vUv;uniform sampler2D tColor,tAO,tDepth;
      uniform vec2 aoTexel,colorTexel,nearFar;uniform float radius,useAO;
      float viewZ(float d){return nearFar.x*nearFar.y/((nearFar.y-nearFar.x)*d-nearFar.y);}
      vec3 inputLinear(vec3 c){return mix(c/12.92,pow((c+0.055)/1.055,vec3(2.4)),step(vec3(0.04045),c));}
      vec3 outputSrgb(vec3 c){return mix(c*12.92,1.055*pow(max(c,vec3(0.0)),vec3(1.0/2.4))-0.055,step(vec3(0.0031308),c));}
      vec3 fxaa(){
        vec3 nw=texture2D(tColor,vUv+vec2(-1.0,1.0)*colorTexel).rgb,ne=texture2D(tColor,vUv+colorTexel).rgb;
        vec3 sw=texture2D(tColor,vUv-colorTexel).rgb,se=texture2D(tColor,vUv+vec2(1.0,-1.0)*colorTexel).rgb;
        vec3 m=texture2D(tColor,vUv).rgb,luma=vec3(0.299,0.587,0.114);
        float a=dot(nw,luma),b=dot(ne,luma),c=dot(sw,luma),d=dot(se,luma),e=dot(m,luma);
        vec2 dir=vec2(-((a+b)-(c+d)),(a+c)-(b+d));float reduce=max((a+b+c+d)*0.03125,0.0078125);
        float reciprocal=1.0/(min(abs(dir.x),abs(dir.y))+reduce);dir=clamp(dir*reciprocal,vec2(-8.0),vec2(8.0))*colorTexel;
        vec3 rgbA=0.5*(texture2D(tColor,vUv+dir*(-1.0/6.0)).rgb+texture2D(tColor,vUv+dir*(1.0/6.0)).rgb);
        vec3 rgbB=rgbA*0.5+0.25*(texture2D(tColor,vUv+dir*(-0.5)).rgb+texture2D(tColor,vUv+dir*0.5).rgb);
        float lm=dot(rgbB,luma);return(lm<min(e,min(min(a,b),min(c,d)))||lm>max(e,max(max(a,b),max(c,d))))?rgbA:rgbB;
      }
      void main(){vec4 c=texture2D(tColor,vUv);float center=viewZ(texture2D(tDepth,vUv).x),sum=0.0,weight=0.0;
        for(int i=0;i<4;i++){vec2 o=vec2(float(i==1||i==3),float(i>=2))-0.5;vec2 uv=vUv+o*aoTexel;
          float z=viewZ(texture2D(tDepth,uv).x);float w=exp(-abs(z-center)/max(radius*0.15,0.001));
          sum+=texture2D(tAO,uv).r*w;weight+=w;}
        float ao=weight>0.0001?sum/weight:1.0;gl_FragColor=vec4(outputSrgb(inputLinear(fxaa())*mix(1.0,ao,useAO)),c.a);
      }` });

  function setShadowSize(resolution) {
    if (sun.shadow.mapSize.x === resolution && sun.shadow.mapSize.y === resolution) return;
    sun.shadow.map?.dispose(); sun.shadow.map = null;
    sun.shadow.mapSize.set(resolution, resolution);
  }
  function fitShadowCamera() {
    scene.updateMatrixWorld(true); sun.shadow.updateMatrices(sun);
    const projected = new T.Box3(), inverse = sun.shadow.camera.matrixWorldInverse, b = architectureBounds;
    for (const x of [b.min.x,b.max.x]) for (const y of [b.min.y,b.max.y]) for (const z of [b.min.z,b.max.z]) {
      projected.expandByPoint(new T.Vector3(x,y,z).applyMatrix4(inverse));
    }
    const padding = config.shadow.bounds_padding_ft, c = sun.shadow.camera;
    c.left=projected.min.x-padding;c.right=projected.max.x+padding;c.bottom=projected.min.y-padding;c.top=projected.max.y+padding;
    c.near=1;c.far=200;c.updateProjectionMatrix();
  }
  function apply(enabled, enableAO = true) {
    contactEnabled = enableAO && config.contact_ao.enabled && depthBits >= 24;
    if (active === enabled) return;
    active = enabled;
    if (!enabled) {
      lastRender=null;
      scene.environment=originalEnvironment;renderer.toneMappingExposure=originalExposure;renderer.toneMapping=originalToneMapping;
      for (const s of savedLights) {
        s.light.intensity=s.intensity;s.light.color.copy(s.color);s.light.castShadow=s.castShadow;
        if(s.groundColor)s.light.groundColor.copy(s.groundColor);
        if(s.shadow){if(s.light===sun)setShadowSize(s.shadow.size[0]);Object.assign(s.light.shadow,{bias:s.shadow.bias,normalBias:s.shadow.normalBias,radius:s.shadow.radius});
          Object.assign(s.light.shadow.camera,s.shadow.camera);s.light.shadow.camera.updateProjectionMatrix();}
      }
      for(const s of savedMeshes){s.object.castShadow=s.castShadow;s.object.receiveShadow=s.receiveShadow;}
      for(const s of savedMaterials){s.material.envMapIntensity=s.envMapIntensity;s.material.shadowSide=s.shadowSide;s.material.needsUpdate=true;}
      return;
    }
    scene.environment=environment.texture;renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=config.renderer.exposure;
    const o=config.light_overrides;
    for(const s of savedLights){const l=s.light;l.castShadow=l===sun;
      if(l===sun){l.color.fromArray(o.sun_color_linear);l.intensity=o.sun_intensity;}
      else if(l.isHemisphereLight){l.color.fromArray(o.hemisphere_sky_linear);l.groundColor.fromArray(o.hemisphere_ground_linear);l.intensity=o.hemisphere_intensity;}
      else if(l.isAmbientLight){l.color.fromArray(o.ambient_color_linear);l.intensity=o.ambient_intensity;}
      else if(l.isPointLight)l.intensity=s.intensity*o.point_intensity_multiplier;
    }
    for(const item of meshes){if(!opaque(item.object))item.object.castShadow=false;
      else if(architecture(item)){item.object.castShadow=true;item.object.receiveShadow=true;
        for(const m of Array.isArray(item.object.material)?item.object.material:[item.object.material])m.shadowSide=T.DoubleSide;}}
    for(const material of materials){material.envMapIntensity=config.environment.strength;material.needsUpdate=true;}
    setShadowSize(tier==='desktop'?config.shadow.desktop_size:config.shadow.mobile_size);
    Object.assign(sun.shadow,{bias:config.shadow.bias,normalBias:config.shadow.normal_bias_ft,radius:config.shadow.radius});
    if(config.shadow.fit_bounds_to_architecture)fitShadowCamera();
  }
  function resize(width,height){
    if(size[0]===width&&size[1]===height)return;
    if(targets){targets.color.dispose();targets.ao.dispose();}
    size=[width,height];
    const color=new T.WebGLRenderTarget(width,height,{minFilter:T.LinearFilter,magFilter:T.LinearFilter,format:T.RGBAFormat,type:T.UnsignedByteType});
    color.texture.encoding=T.sRGBEncoding;color.texture.generateMipmaps=false;
    color.depthTexture=new T.DepthTexture(width,height,depthBits>=24?T.UnsignedIntType:T.UnsignedShortType);
    const aw=Math.max(1,Math.ceil(width*config.contact_ao.resolution_scale)),ah=Math.max(1,Math.ceil(height*config.contact_ao.resolution_scale));
    const ao=new T.WebGLRenderTarget(aw,ah,{minFilter:T.LinearFilter,magFilter:T.LinearFilter,depthBuffer:false});ao.texture.generateMipmaps=false;
    targets={color,ao};aoMaterial.uniforms.tDepth.value=color.depthTexture;aoMaterial.uniforms.texel.value.set(1/width,1/height);
    compositeMaterial.uniforms.tColor.value=color.texture;compositeMaterial.uniforms.tDepth.value=color.depthTexture;
    compositeMaterial.uniforms.tAO.value=ao.texture;compositeMaterial.uniforms.aoTexel.value.set(1/aw,1/ah);
    compositeMaterial.uniforms.colorTexel.value.set(1/width,1/height);
  }
  function render(){
    if(!active){renderer.render(scene,pane.cam);lastRender=null;return;}
    const width=renderer.domElement.width,height=renderer.domElement.height;resize(width,height);
    const camera=pane.cam;renderer.setRenderTarget(targets.color);renderer.render(scene,camera);
    lastRender={draw_calls:renderer.info.render.calls,triangles:renderer.info.render.triangles,fullscreen_draw_calls:contactEnabled?2:1};
    aoMaterial.uniforms.inverseProjection.value.copy(camera.projectionMatrixInverse);
    aoMaterial.uniforms.projectionScale.value.set(camera.projectionMatrix.elements[0]*0.5,camera.projectionMatrix.elements[5]*0.5);
    compositeMaterial.uniforms.nearFar.value.set(camera.near,camera.far);compositeMaterial.uniforms.useAO.value=contactEnabled?1:0;
    if(contactEnabled){quad.material=aoMaterial;renderer.setRenderTarget(targets.ao);renderer.render(postScene,postCamera);}
    quad.material=compositeMaterial;renderer.setRenderTarget(null);renderer.render(postScene,postCamera);
  }
  function report(){
    scene.updateMatrixWorld(true);
    const moved=lights.filter(light=>light.matrixWorld.elements.some((value,i)=>Math.abs(value-sourceMatrices.get(light)[i])>1e-9)).map(light=>light.userData.source_id);
    const shadowed=lights.filter(light=>light.castShadow).map(light=>light.userData.source_id);
    const changedCasters=savedMeshes.filter(s=>s.object.castShadow!==s.castShadow).map(s=>s.object.userData.source_id);
    return {mode:active?'daylight':'source',config_id:config.id,light_count:lights.length,moved_light_ids:moved,
      shadowed_light_ids:shadowed,changed_caster_ids:changedCasters,environment_input:environmentInputSize,
      environment_pmrem:{width:environment.width,height:environment.height,estimated_bytes:environment.width*environment.height*4},
      render_targets:targets?{color_bytes:size[0]*size[1]*4,depth_bytes:size[0]*size[1]*(depthBits>=24?4:2),depth_bits:depthBits,ao_bytes:targets.ao.width*targets.ao.height*4}:null,
      shadow:{width:sun.shadow.mapSize.x,height:sun.shadow.mapSize.y,rgba8_estimated_bytes:sun.shadow.mapSize.x*sun.shadow.mapSize.y*4},
      contact_ao:{...config.contact_ao,enabled:active&&contactEnabled,
        fallback_reason:depthBits<24?'Contact shading disabled: 16-bit depth is insufficient at distant source cameras.':null},last_render:lastRender,
      pass:!moved.length&&(!active||(shadowed.length===1&&shadowed[0]===config.light_overrides.sun_source_id)),
      scope:'One original scene color/depth render plus at most two fullscreen passes. Texture/render-target estimates are not measured device VRAM or phone performance.'};
  }
  return {apply,render,report,get lastRender(){return lastRender;},config};
}
