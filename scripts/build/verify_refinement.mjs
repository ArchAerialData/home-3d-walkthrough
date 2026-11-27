/** Local fixed-camera daylight/material review. No real-phone benchmark.
 * --asset mobile|master previews lighting on first-pass assets.
 * --asset refined_mobile|refined_desktop reviews the separately exported refinement.
 * --quick captures seven diagnostic cameras in the first style; full runs retain
 * 57 mobile / 18 desktop layout views plus nine material closeups per tier.
 */
import { readFile, mkdir, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { isDeepStrictEqual } from 'node:util';
import { chromium } from 'playwright';
import { inspectGlb } from './extract_original.mjs';
import { inspectMaterialAsset, validateRefinedImageDelivery, decodedPngRgbaHash } from './material_asset_contract.mjs';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const options={url:'http://127.0.0.1:4174/',asset:'refined_mobile',quick:false};
const args=process.argv.slice(2);
for(let i=0;i<args.length;i++){
  if(args[i]==='--quick'){options.quick=true;continue;}
  if(!['--url','--asset'].includes(args[i])||!args[i+1])throw new Error('Use --url URL --asset ID [--quick].');
  options[args[i].slice(2)]=args[++i];
}
const paths={mobile:'materials-mobile.glb',master:'materials-desktop.glb',refined_mobile:'refined-mobile.glb',refined_desktop:'refined-desktop.glb'};
if(!paths[options.asset])throw new Error('Unknown asset.');
const url=new URL(options.url);
if(url.protocol!=='http:'||!['127.0.0.1','localhost','[::1]'].includes(url.hostname))throw new Error('Use the local loopback QA server.');
url.searchParams.set('asset',options.asset);url.searchParams.set('lighting','daylight');url.searchParams.set('display','both');
const hash=data=>createHash('sha256').update(data).digest('hex');
const assetFile=path.join(root,'build/verify',paths[options.asset]);
const assetBytes=await readFile(assetFile),configBytes=await readFile(path.join(root,'config/refined-lighting.json'));
const config=JSON.parse(configBytes),environmentFile=path.join(root,config.environment.path.replace(/^\//,''));
const environmentBytes=await readFile(environmentFile);
const upgradePlan=JSON.parse(await readFile(path.join(root,'build/materials/upgrade-plan.json'),'utf8'));
const baselineGltf=inspectGlb(await readFile(path.join(root,'build/verify/roundtrip.glb')));
const inspection=inspectMaterialAsset(assetBytes,{upgradePlan,baselineGltf});
let imageDelivery=null;
if(options.asset.startsWith('refined_')){
  const refinement=JSON.parse(await readFile(path.join(root,'build/refinement/refinement-report.json'),'utf8'));
  const delivery=JSON.parse(await readFile(path.join(root,'build/refinement/delivery-report.json'),'utf8'));
  const tier=options.asset.slice('refined_'.length),decodedDeliveryImages=new Map();
  for(const image of delivery.exports.find(item=>item.tier===tier).textures.filter(image=>image.encoding==='PNG')){
    if(decodedDeliveryImages.has(image.sha256))continue;
    const bytes=await readFile(path.join(root,image.path));if(hash(bytes)!==image.sha256)throw new Error(`Delivery image changed: ${image.path}`);
    decodedDeliveryImages.set(image.sha256,decodedPngRgbaHash(bytes));
  }
  imageDelivery=validateRefinedImageDelivery(inspection,inspectGlb(assetBytes),refinement,delivery,tier,{decodedDeliveryImages});
  if(!isDeepStrictEqual(delivery.lighting,config))throw new Error('Delivery lighting recipe differs from the active viewer config.');
  if(delivery.environment.web_sha256!==hash(environmentBytes))throw new Error('Delivered HDR differs from the authored environment manifest.');
}
console.log(`Export PBR factors/UV ${inspection.export_contract.pass?'PASS':'FAIL'}; image delivery ${imageDelivery?imageDelivery.pass?'PASS':'FAIL':'preview'}`);
if(!inspection.export_contract.pass||imageDelivery&&!imageDelivery.pass)throw new Error(JSON.stringify({export:inspection.export_contract.failures,image_delivery:imageDelivery?.failures}));
const output=path.join(root,'build/verify/refinement-review',options.asset);await mkdir(output,{recursive:true});
const errors=[],browser=await chromium.launch({headless:true,args:['--enable-unsafe-swiftshader']});
try{
  const page=await browser.newPage({viewport:{width:1440,height:1100},deviceScaleFactor:1});
  page.on('pageerror',error=>errors.push(error.message));
  page.on('console',message=>{if(message.type()==='error')errors.push(message.text());});
  await page.goto(url.href,{waitUntil:'load',timeout:120000});
  await page.waitForFunction(()=>window.__verification?.ready||window.__verification?.error,null,{timeout:120000});
  const initial=await page.evaluate(()=>{
    const q=window.__verification;if(q.error)return{error:q.error};
    return{asset:q.asset,presets:q.presets,geometry:q.geometry(),materials:q.materialStatistics(),alpha:q.imageAlpha(),
      lights:q.lighting(),doors:q.doors(),styles:document.querySelector('#original').contentWindow.__extractionManifest.styles};
  });
  if(initial.error)throw new Error(initial.error);
  console.log(`Initial ${options.asset}: geometry ${initial.geometry.pass}, alpha ${initial.alpha.pass}, lighting ${initial.lights.pass}`);
  if(!initial.geometry.pass||!initial.alpha.pass||!initial.lights.pass||!initial.lights.contact_ao.enabled||initial.doors.length!==9||!initial.materials.uv_adapter.pass||errors.length){
    const failure={asset:initial.asset,geometry:initial.geometry,alpha:initial.alpha,lighting:initial.lights,
      material_contract:initial.materials.uv_adapter,doors:initial.doors.length,browser_errors:errors};
    await writeFile(path.join(root,'build/verify',`refinement-preflight-${options.asset}.json`),JSON.stringify(failure,null,2)+'\n');
    throw new Error(`Initial scene/image/shader contract failed; see build/verify/refinement-preflight-${options.asset}.json.`);
  }
  const cameras=new Set(['doll','exterior_front','living','kitchen','primary_bedroom','covered_porch']);
  const quickCameras=new Set(['doll','exterior_front','living','kitchen','detail_oak','detail_sofa','detail_counter']);
  const desktop=/master|desktop/.test(options.asset);
  const selected=initial.presets.filter(p=>options.quick?quickCameras.has(p.id):!desktop||cameras.has(p.id)||p.detail);
  const styles=options.quick?initial.styles.slice(0,1):initial.styles,results=[];
  for(const style of styles)for(const preset of selected){
    const result=await page.evaluate(({style,camera})=>{
      const q=window.__verification;q.resetDoors({render:false});q.setState({style,camera,display:'both',contactAO:true});q.renderBoth();
      const capture=id=>{const p=document.querySelector(id).contentWindow.__source,c=document.createElement('canvas');
        c.width=p.renderer.domElement.width;c.height=p.renderer.domElement.height;
        const x=c.getContext('2d',{willReadFrequently:true});x.drawImage(p.renderer.domElement,0,0);
        return{canvas:c,pixels:x.getImageData(0,0,c.width,c.height).data,
          camera:{position:p.cam.position.toArray(),quaternion:p.cam.quaternion.toArray(),fov:p.cam.fov,aspect:p.cam.aspect}};};
      const a=capture('#original'),b=capture('#blender');
      if(a.canvas.width!==b.canvas.width||a.canvas.height!==b.canvas.height||JSON.stringify(a.camera)!==JSON.stringify(b.camera))throw new Error('Matched camera contract failed.');
      let sum=0,changed=0,dark=0,clipped=0;
      const pixels=a.canvas.width*a.canvas.height;
      for(let i=0;i<a.pixels.length;i+=4){let delta=0;for(let k=0;k<3;k++){const d=Math.abs(a.pixels[i+k]-b.pixels[i+k]);sum+=d;delta=Math.max(delta,d);}
        if(delta>8)changed++;if(Math.max(b.pixels[i],b.pixels[i+1],b.pixels[i+2])<6)dark++;
        if(Math.min(b.pixels[i],b.pixels[i+1],b.pixels[i+2])>249)clipped++;}
      const c=document.createElement('canvas');c.width=a.canvas.width*2;c.height=a.canvas.height+60;const x=c.getContext('2d');
      x.fillStyle='#14191e';x.fillRect(0,0,c.width,c.height);x.fillStyle='#edf1f4';x.font='600 17px system-ui';
      x.fillText(document.querySelector('#style').selectedOptions[0].textContent+' · '+document.querySelector('#camera').selectedOptions[0].textContent,12,22);
      x.font='14px system-ui';x.fillText('Original HTML · original lighting',12,46);x.fillText(q.asset.label+' · refined daylight + contact shading',a.canvas.width+12,46);
      x.drawImage(a.canvas,0,60);x.drawImage(b.canvas,a.canvas.width,60);
      const materials=q.materialStatistics();delete materials.materials;if(materials.uv_adapter)delete materials.uv_adapter.materials;
      return{inventory:q.inventory(),helpers:q.helpers(),lighting:q.lighting(),materials,
        pixels:{intentional_lighting_and_material_difference:true,mean_absolute_rgb_delta_255:sum/(pixels*3),fraction_pixels_delta_gt8:changed/pixels,
          refined_near_black_fraction:dark/pixels,refined_clipped_white_fraction:clipped/pixels},png:c.toDataURL('image/png')};
    },{style:style.index,camera:preset.id});
    const filename=`${style.id}__${preset.id}.png`;await writeFile(path.join(output,filename),Buffer.from(result.png.split(',')[1],'base64'));delete result.png;
    results.push({style:style.id,camera:preset.id,screenshot:`refinement-review/${options.asset}/${filename}`,...result});
    console.log(`${style.id}/${preset.id}: inventory ${result.inventory.pass}, lights ${result.lighting.pass}, ${result.materials.renderer.draw_calls} geometry + ${result.lighting.last_render.fullscreen_draw_calls} fullscreen calls`);
  }
  const aoProbe=await page.evaluate(()=>{
    const q=window.__verification;q.setState({style:0,camera:'living',contactAO:true});
    const read=()=>{q.renderBoth();const p=document.querySelector('#blender').contentWindow.__source,c=document.createElement('canvas');
      c.width=p.renderer.domElement.width;c.height=p.renderer.domElement.height;const x=c.getContext('2d',{willReadFrequently:true});x.drawImage(p.renderer.domElement,0,0);return x.getImageData(0,0,c.width,c.height).data;};
    const enabled=read();q.setState({contactAO:false});const disabled=read();q.setState({contactAO:true});
    let changed=0,max=0;for(let i=0;i<enabled.length;i+=4){let d=0;for(let k=0;k<3;k++)d=Math.max(d,Math.abs(enabled[i+k]-disabled[i+k]));if(d)changed++;max=Math.max(max,d);}
    return{changed_pixels:changed,max_rgb_delta_255:max,pass:changed>0};
  });
  const restoreProbe=await page.evaluate(async()=>{
    const q=window.__verification;
    const read=()=>{q.renderBoth();const p=document.querySelector('#blender').contentWindow.__source,c=document.createElement('canvas');
      c.width=p.renderer.domElement.width;c.height=p.renderer.domElement.height;const x=c.getContext('2d',{willReadFrequently:true});x.drawImage(p.renderer.domElement,0,0);return x.getImageData(0,0,c.width,c.height).data;};
    await q.setLighting('source');const before=read();await q.setLighting('daylight');read();await q.setLighting('source');const after=read();
    let maximum=0;for(let i=0;i<before.length;i++)maximum=Math.max(maximum,Math.abs(before[i]-after[i]));
    await q.setLighting('daylight');return{max_channel_delta_255:maximum,pass:maximum===0};
  });
  const final=await page.evaluate(()=>({materials:window.__verification.materialStatistics(),geometry:window.__verification.geometry()}));
  if(hash(await readFile(assetFile))!==hash(assetBytes)||hash(await readFile(path.join(root,'config/refined-lighting.json')))!==hash(configBytes)||hash(await readFile(environmentFile))!==hash(environmentBytes))throw new Error('Asset/config/environment changed during review.');
  const compileCoverage={compiled:final.materials.uv_adapter.compiled_materials,expected:inspection.upgraded_materials.length,
    pass:final.materials.uv_adapter.compiled_materials>0&&(options.quick||final.materials.uv_adapter.compiled_materials===inspection.upgraded_materials.length)};
  const textureBudget={loaded_bytes:final.materials.loaded.estimated_texture_instance_rgba8_bytes_with_mips,
    mobile_limit_bytes:128*1024*1024,pass:desktop||final.materials.loaded.estimated_texture_instance_rgba8_bytes_with_mips<=128*1024*1024,
    scope:'Imported asset textures only; environment, shadow and postprocess allocations reported separately. The original reference pane is excluded.'};
  const pass=initial.geometry.pass&&final.geometry.pass&&initial.alpha.pass&&initial.doors.length===9&&aoProbe.pass&&restoreProbe.pass&&
    compileCoverage.pass&&textureBudget.pass&&results.every(r=>r.inventory.pass&&r.helpers.pass&&r.lighting.pass&&!r.materials.shader_errors.length&&r.materials.uv_adapter.pass)&&!errors.length;
  const report={schema_version:1,asset:initial.asset,asset_bytes:assetBytes.length,asset_sha256:hash(assetBytes),lighting_config_sha256:hash(configBytes),
    environment:{bytes:environmentBytes.length,sha256:hash(environmentBytes)},playable_asset_transfer_bytes:assetBytes.length+environmentBytes.length,
    exported_material_contract:inspection.export_contract,image_delivery_contract:imageDelivery,embedded_images:inspection.images,
    source_geometry:initial.geometry,image_alpha:initial.alpha,material_contract:final.materials.uv_adapter,compiled_material_coverage:compileCoverage,
    loaded_material_texture_estimate_bytes:final.materials.loaded.estimated_texture_instance_rgba8_bytes_with_mips,texture_budget:textureBudget,
    ao_probe:aoProbe,source_lighting_restore_probe:restoreProbe,results,summary:{pass,comparisons:results.length,browser_errors:errors,real_phone_performance_verified:false},
    scope:'Matched original versus refined asset/daylight. Original scene identity and transforms remain authoritative; source light positions are unchanged. One shadowed sun; one scene color/depth render plus two fullscreen passes.',
    limitations:['Not a native Blender render comparison.','RGBA texture/render-target estimates are not measured VRAM or FPS.','Screen-space contact shading is view dependent and does not replace baked global illumination.']};
  const filename=`refinement-review-${options.asset}${options.quick?'-quick':''}.json`;
  await writeFile(path.join(root,'build/verify',filename),JSON.stringify(report,null,2)+'\n');console.log(`Saved build/verify/${filename}; ${pass?'PASS':'FAIL'}.`);
  if(!pass)process.exitCode=1;
}finally{await browser.close();}
