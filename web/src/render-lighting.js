import * as T from 'three';

export function createDaylight(renderer,scene,metadata,environment,entries){
  const config=metadata.lighting.recipe,k=metadata.units.meters_per_foot,override=config.light_overrides;
  const calibration=metadata.lighting.modernCalibration,lights=[];
  renderer.outputColorSpace=T.SRGBColorSpace;renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=config.renderer.exposure;
  renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFShadowMap;renderer.shadowMap.autoUpdate=false;renderer.shadowMap.needsUpdate=true;
  scene.environment=environment;scene.environmentIntensity=config.environment.strength;scene.environmentRotation.set(0,metadata.lighting.environmentRotationY,0);
  scene.background=new T.Color().setRGB(...metadata.background_srgb,T.SRGBColorSpace);
  let sun;
  for(const source of metadata.lighting.sourceLights){
    let light;const factor=calibration.legacyIrradianceMultiplier;
    if(source.type==='DirectionalLight'){
      light=new T.DirectionalLight(new T.Color().fromArray(override.sun_color_linear),override.sun_intensity*factor);sun=light;
      light.target.position.fromArray(source.target);scene.add(light.target);light.castShadow=true;
    }else if(source.type==='HemisphereLight'){
      light=new T.HemisphereLight(new T.Color().fromArray(override.hemisphere_sky_linear),new T.Color().fromArray(override.hemisphere_ground_linear),override.hemisphere_intensity*factor);
    }else if(source.type==='AmbientLight')light=new T.AmbientLight(new T.Color().fromArray(override.ambient_color_linear),override.ambient_intensity*factor);
    else if(source.type==='PointLight')light=new T.PointLight(new T.Color().fromArray(source.color),source.intensity*override.point_intensity_multiplier*factor*calibration.pointReferenceDistanceMeters**2,source.distance*k,2);
    else throw new Error(`Unsupported source light: ${source.type}`);
    light.name=`runtime.${source.id}`;light.userData.original_light_id=source.id;light.position.fromArray(source.position);scene.add(light);lights.push({object:light,source});
  }
  if(!sun||lights.length!==13)throw new Error('Source lighting inventory changed.');
  sun.shadow.mapSize.set(config.shadow.mobile_size,config.shadow.mobile_size);sun.shadow.bias=config.shadow.bias;
  sun.shadow.normalBias=config.shadow.normal_bias_ft*k;sun.shadow.radius=config.shadow.radius;
  const bounds=new T.Box3();
  for(const entry of entries){
    const mesh=entry.object,materials=Array.isArray(mesh.material)?mesh.material:[mesh.material];
    const opaque=materials.every(m=>!m.transparent&&m.opacity>=.999&&!/glass/i.test(m.name));
    const architecture=/^(wall|roof|ceiling|floor|surface)\./.test(mesh.userData.semantic_name||mesh.name);
    if(!opaque)mesh.castShadow=false;
    else if(architecture){mesh.castShadow=true;mesh.receiveShadow=true;materials.forEach(m=>{m.shadowSide=T.DoubleSide;});}
    if(architecture){bounds.expandByPoint(new T.Vector3(...entry.meta.bounds.min));bounds.expandByPoint(new T.Vector3(...entry.meta.bounds.max));}
  }
  scene.updateMatrixWorld(true);sun.shadow.updateMatrices(sun);
  // Include the expanded yard in the existing single shadow map; no extra pass.
  if(metadata.backyardFootprint){
    const yard=metadata.backyardFootprint,u0=yard.south_end_u_m,u1=u0+yard.rear_boundary_length_m;
    const east=32.6*k+yard.rear_wall_to_fence_m,west=east-yard.side_return_length_m;
    bounds.expandByPoint(new T.Vector3(west,0,-u1));bounds.expandByPoint(new T.Vector3(east,2,-u0));
  }
  const shadowBounds=new T.Box3();
  for(const x of[bounds.min.x,bounds.max.x])for(const y of[bounds.min.y,bounds.max.y])for(const z of[bounds.min.z,bounds.max.z])shadowBounds.expandByPoint(new T.Vector3(x,y,z).applyMatrix4(sun.shadow.camera.matrixWorldInverse));
  const padding=config.shadow.bounds_padding_ft*k,c=sun.shadow.camera;
  c.left=shadowBounds.min.x-padding;c.right=shadowBounds.max.x+padding;c.bottom=shadowBounds.min.y-padding;c.top=shadowBounds.max.y+padding;c.near=k;c.far=200*k;c.updateProjectionMatrix();
  let timeOfDay='day';
  const daylight=lights.map(l=>({intensity:l.object.intensity,color:l.object.color.clone()}));
  const dayBackground=scene.background.clone(),bulbs=new Set();
  scene.traverse(o=>{if(o.isMesh&&o.material?.name.includes('context.night_bulb'))bulbs.add(o.material);});
  const nightLights=(metadata.contextVerification?.nightFixtures||[]).map(f=>{
    const light=new T.PointLight(0xffcc88,0,f.distance,2);light.position.fromArray(f.position);
    light.castShadow=false;light.visible=false;scene.add(light);return {light,intensity:f.intensity};
  });
  function setTimeOfDay(value){
    if(!['day','night'].includes(value))throw new Error('Unknown time of day');
    timeOfDay=value;const night=value==='night';
    scene.background.copy(night?new T.Color('#101a30'):dayBackground);
    scene.environmentIntensity=night?.19:config.environment.strength;
    lights.forEach(({object,source},i)=>{
      object.intensity=daylight[i].intensity*(night?(source.type==='DirectionalLight'?.035:source.type==='PointLight'?1.65:.48):1);
      object.color.copy(daylight[i].color);
      if(night&&source.type==='DirectionalLight')object.color.set('#9ab9e8');
    });
    for(const material of bulbs){material.emissive.set(night?0xffbb66:0x000000);material.emissiveIntensity=night?2.5:0;}
    for(const {light,intensity}of nightLights){light.intensity=night?intensity:0;light.visible=night;}
    renderer.shadowMap.needsUpdate=true;
  }
  return{lights,sun,setTimeOfDay,setVisibility(style,mode){for(const{object,source}of lights)object.visible=!!(source.styleMask&(1<<style))&&(!source.roof||mode==='walk');renderer.shadowMap.needsUpdate=true;},
    snapshot(){return{sourceLightCount:lights.length,shadowedLightIds:lights.filter(l=>l.object.castShadow&&l.object.visible).map(l=>l.source.id),
      movedLightIds:lights.filter(l=>l.object.position.distanceTo(new T.Vector3(...l.source.position))>1e-8).map(l=>l.source.id),
      timeOfDay,nightLightCount:nightLights.length,nightShadowCount:nightLights.filter(l=>l.light.castShadow).length,
      calibration,environmentRotationY:scene.environmentRotation.y,shadowMapSize:sun.shadow.mapSize.x,environmentIntensity:scene.environmentIntensity};},
    dispose(){for(const{light}of nightLights)scene.remove(light);for(const{object}of lights){scene.remove(object);if(object.target)scene.remove(object.target);object.shadow?.map?.dispose();}}};
}
