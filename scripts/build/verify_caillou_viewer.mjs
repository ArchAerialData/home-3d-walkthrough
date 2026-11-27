/** Verify the isolated TV presentation locally or on the published anonymous URL. */
import assert from 'node:assert/strict';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {chromium} from 'playwright';
import {Euler,Quaternion,Vector3} from 'three';

const url=process.argv[2]||'http://127.0.0.1:4175/';
const hosted=new URL(url).protocol==='https:';
const metadata=JSON.parse(await readFile('web/public/assets/scene-meta.json'));
const locked=metadata.presentations.singleDisplay===true;
const name=`caillou-furniture-${hosted?'hosted':'local'}`;
const config=JSON.parse(await readFile('config/caillou-plan.json'));
const sha=b=>createHash('sha256').update(b).digest('hex');
const index=await readFile('web/dist/index.html','utf8'),bundle=index.match(/src="([^\"]+\.js)"/)[1].split('/').at(-1);
const expected=new Map([...Object.values(metadata.assets).filter(v=>v.url),...Object.values(metadata.assets.overlays)].map(v=>[v.url,v]));
expected.set(bundle,{sha256:sha(await readFile('web/dist/assets/'+bundle))});
const report={passed:false,url,anonymous:true,real_device_test:false,checks:[],responses:[],browser_errors:[],screenshots:[],started_at:new Date().toISOString()};
await mkdir('build/verify',{recursive:true});
const browser=await chromium.launch({headless:true,args:['--enable-unsafe-swiftshader']});
const pending=[];
const eq=(a,b,t=1e-5)=>assert.ok(Math.max(...a.map((v,i)=>Math.abs(v-b[i])))<t,`Values differ: ${a} / ${b}`);
const pose=config.defaultWalkPose,k=metadata.units.meters_per_foot;
const expectedPosition=[pose.eye[2]*k,pose.eye[1]*k,-pose.eye[0]*k];
const expectedQuaternion=new Quaternion().setFromEuler(new Euler(pose.pitch,pose.yaw+Math.PI/2,0,'YXZ')).toArray();
try{
  for(const device of ['desktop','phone']){
    const viewport=device==='desktop'?{width:837,height:840}:{width:390,height:844};
    const context=await browser.newContext({viewport,isMobile:device==='phone',hasTouch:device==='phone',deviceScaleFactor:1,reducedMotion:'reduce'});
    const page=await context.newPage();page.on('pageerror',e=>report.browser_errors.push(e.message));
    page.on('response',r=>{const filename=new URL(r.url()).pathname.split('/').at(-1),want=expected.get(filename);if(want&&!(r.status()>=300&&r.status()<400))pending.push((async()=>{const b=await r.body();report.responses.push({device,url:r.url(),status:r.status(),bytes:b.length,sha256:sha(b),pass:r.ok()&&sha(b)===want.sha256&&(!want.bytes||want.bytes===b.length)});})().catch(error=>report.responses.push({device,url:r.url(),pass:false,error:error.message})));});
    const ready=async target=>{const response=await page.goto(target,{waitUntil:'domcontentloaded',timeout:120000});assert.equal(response.status(),200);await page.waitForFunction(()=>window.__viewer?.ready||window.__viewer?.error,null,{timeout:120000});assert.equal(await page.evaluate(()=>window.__viewer.error),null);await page.locator('#loading').waitFor({state:'hidden'});};
    const snapshot=()=>page.evaluate(()=>window.__viewer.snapshot());
    const call=async(method,...args)=>page.evaluate(({method,args})=>window.__viewer[method](...args),{method,args});
    const screenshot=async suffix=>{const file=`build/verify/${name}-${device}-${suffix}.png`;await page.screenshot({path:file});report.screenshots.push(file);};
    await ready(url);let state=await snapshot();
    assert.equal(state.variant,'caillou');assert.equal(state.style,0);assert.equal(state.mode,'walk');
    assert.equal(state.sourceMeshes,1786);assert.equal(state.sourceTriangles,218217);assert.equal(state.sourceGeometry.pass,true);assert.equal(state.visibility.pass,true);
    assert.deepEqual(state.variantReplacement.hiddenSourceIds,config.hideSourceIds);assert.equal(state.visibleSourceIds.length,878);
    assert.equal(state.variantReplacement.overlays.length,2);assert.equal(state.variantReplacement.overlays[0].visible,true);assert.equal(state.variantReplacement.overlays[0].triangles,24);
    const bottles=state.variantReplacement.overlays.find(o=>o.id==='caillou_bottles');assert.ok(bottles.visible);assert.equal(bottles.meshes.length,15);
    assert.deepEqual(bottles.meshes.map(m=>m.id).sort(),metadata.caillouVerification.bottle_objects.map(o=>o.overlay_id).sort());
    for(const mesh of bottles.meshes){const proof=metadata.caillouVerification.bottle_objects.find(o=>o.overlay_id===mesh.id);eq(mesh.bounds.min,proof.bounds.min);eq(mesh.bounds.max,proof.bounds.max);assert.equal(mesh.triangles,proof.triangles);}
    assert.ok(!state.visibleSourceIds.includes('source.mesh.000502'));assert.ok(!state.visibleSourceIds.includes('source.mesh.000516'));
    report.checks.push({name:`${device}-ottoman-and-cup-hidden-five-bottles-present`,pass:true,bottleMeshes:bottles.meshes.length,triangles:bottles.triangles});
    eq(state.camera.position,expectedPosition);eq(state.camera.quaternion,expectedQuaternion);
    const expectedFov=Math.min(120,2*Math.atan(Math.tan(pose.fov*Math.PI/360)*Math.max(1,pose.referenceAspect/(viewport.width/viewport.height)))*180/Math.PI);
    assert.ok(Math.abs(state.camera.fov-expectedFov)<1e-8);
    assert.equal(await page.locator('#style-select').inputValue(),'caillou');
    assert.deepEqual(await page.locator('#style-select option').allTextContents(),locked?["Caillou's Plan"]:["Caillou's Plan",'Oxblood & Olive','Teal & Rust','Sage & Sand']);
    if(locked){assert.equal(await page.locator('#layout-controls').isVisible(),false);assert.equal(await page.locator('#style-select').isDisabled(),true);}
    const transforms=await call('sourceTransforms'),initial=state,share=await call('shareUrl');
    const placements=metadata.presentations.variants[0].placementOverrides||[];
    const baseTransforms=placements.length?await call('sourceBaseTransforms'):transforms;
    if(placements.length){
      const originals=baseTransforms,deltas=new Map(placements.flatMap(p=>p.meshSourceIds.map(id=>[id,p.translation])));
      assert.equal(Object.keys(originals).length,1786);assert.deepEqual(Object.keys(transforms).sort(),Object.keys(originals).sort());
      for(const [id,base]of Object.entries(originals)){
        const expected=[...base],delta=deltas.get(id);if(delta)for(let j=0;j<3;j++)expected[12+j]+=delta[j];eq(transforms[id],expected,1e-5);
      }
      assert.equal(deltas.size,15);assert.equal(state.activeAdditionalColliders.length,1);
      assert.equal(state.activeAdditionalColliders[0].id,'caillou.armchair');
      const consoleBounds=(await call('sourceBounds',['source.mesh.000520']))['source.mesh.000520'];
      const tvBounds=state.variantReplacement.overlays[0].bounds;
      assert.ok(Math.abs((consoleBounds.min[0]+consoleBounds.max[0])/2-(tvBounds.min[0]+tvBounds.max[0])/2)<1e-5,'Console remains centered under TV.');
      report.checks.push({name:`${device}-only-fifteen-authorized-transforms-and-centered-console`,pass:true,movedSourceIds:[...deltas.keys()],additionalColliders:state.activeAdditionalColliders});
    }
    assert.equal(new URL(share).searchParams.get('style'),'caillou');assert.equal(new URL(share).searchParams.has('room'),false);
    // Actual projected TV corners must stay inside the phone/desktop viewport.
    const bounds=state.variantReplacement.overlays[0].bounds,q=new Quaternion().fromArray(state.camera.quaternion).invert();
    const projected=[];for(const x of [bounds.min[0],bounds.max[0]])for(const y of [bounds.min[1],bounds.max[1]]){
      const v=new Vector3(x,y,bounds.max[2]).sub(new Vector3().fromArray(state.camera.position)).applyQuaternion(q);
      const scale=Math.tan(state.camera.fov*Math.PI/360);projected.push({x:v.x/(-v.z*scale*(viewport.width/viewport.height)),y:v.y/(-v.z*scale)});
    }
    assert.ok(projected.every(p=>Math.abs(p.x)<.98&&Math.abs(p.y)<.98),'TV must fit the starting view.');
    report.checks.push({name:`${device}-default-pose-and-tv-only-variant`,pass:true,camera:state.camera,projected_tv_corners:projected});
    await screenshot('default');
    if(device==='desktop'&&!locked&&!placements.length){
      await call('setStyle',0);state=await snapshot();assert.equal(state.visibleSourceIds.length,882);assert.equal(state.variant,null);assert.equal(state.variantReplacement.overlays[0].visible,false);
      assert.deepEqual(await call('sourceTransforms'),transforms);assert.deepEqual(state.activeColliders,initial.activeColliders);
      assert.deepEqual(state.lighting,initial.lighting);assert.deepEqual(state.visibleSourceIds.filter(id=>!config.hideSourceIds.includes(id)),initial.visibleSourceIds);
      await screenshot('original-tv-same-view');
    }
    for(const style of [0,1,2])for(const mode of ['walk','orbit']){
      await call('setStyle',style);await call('setMode',mode);state=await snapshot();assert.equal(state.variant,locked?'caillou':null);assert.equal(state.visibility.pass,true);assert.equal(state.sourceGeometry.pass,true);
      assert.equal(state.visibleSourceIds.length,metadata.expected.active[locked?0:style][mode]-(locked?config.hideSourceIds.length:0));assert.ok(state.variantReplacement.overlays.every(o=>o.visible===locked));
      assert.deepEqual(await call('sourceTransforms'),locked?transforms:baseTransforms);
    }
    report.checks.push({name:`${device}-${locked?'single-presentation-enforced-for-all-layout-requests':'three-original-layouts-and-modes-unchanged'}`,pass:true});
    await call('setStyle','caillou');await call('reset');state=await snapshot();eq(state.camera.position,expectedPosition);eq(state.camera.quaternion,expectedQuaternion);
    await call('setRoom','carport');await page.waitForFunction(()=>!window.__viewer.navigationSnapshot().navigating&&!window.__viewer.navigationSnapshot().routePending);
    assert.equal((await snapshot()).camera.fov,72);
    if(device==='phone'){
      const before=await snapshot(),stick=await page.locator('#joystick').boundingBox(),canvas=await page.locator('#viewer').boundingBox();
      const a={id:1,x:stick.x+stick.width/2,y:stick.y+stick.height/2},b={id:2,x:canvas.width*.7,y:canvas.height*.4},cdp=await context.newCDPSession(page);
      await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[a,b]});
      for(let i=1;i<=5;i++){await cdp.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{...a,y:a.y-32},{...b,x:b.x+i*7}]});await page.waitForTimeout(45);}
      await cdp.send('Input.dispatchTouchEvent',{type:'touchCancel',touchPoints:[]});const after=await snapshot();
      assert.ok(Math.hypot(...before.camera.position.map((v,i)=>v-after.camera.position[i]))>.005);assert.deepEqual(after.navigation.joystick,{x:0,y:0});
      report.checks.push({name:'phone-simultaneous-move-look-and-cancel',pass:true});
    }
    await call('setMode','orbit');await call('reset');state=await snapshot();assert.equal(state.mode,'walk');eq(state.camera.position,expectedPosition);eq(state.camera.quaternion,expectedQuaternion);
    report.checks.push({name:`${device}-room-navigation-and-variant-reset`,pass:true});
    // Verify legacy links and the new share link from actual fresh document loads.
    if(device==='desktop')for(const style of [0,1,2]){
      const target=new URL(url);target.searchParams.set('style',String(style));await ready(target.href);state=await snapshot();assert.equal(state.style,locked?0:style);assert.equal(state.variant,locked?'caillou':null);
    }
    await ready(share);state=await snapshot();assert.equal(state.variant,'caillou');eq(state.camera.position,expectedPosition);eq(state.camera.quaternion,expectedQuaternion);
    report.checks.push({name:`${device}-default-share-and-original-deep-links`,pass:true});
    if(device==='phone'){await page.setViewportSize({width:844,height:390});await page.waitForTimeout(150);assert.equal((await snapshot()).camera.fov,72);await screenshot('landscape');}
    await context.close();
  }
  if(!hosted&&metadata.presentations.variants[0].placementOverrides?.length){
    // Test the reversible project configuration without exposing it publicly.
    const context=await browser.newContext({viewport:{width:960,height:720},reducedMotion:'reduce'});
    const restored=structuredClone(metadata);restored.presentations.singleDisplay=false;
    await context.route('**/assets/scene-meta.json',route=>route.fulfill({json:restored}));
    const page=await context.newPage();page.on('pageerror',e=>report.browser_errors.push(e.message));
    const target=new URL(url);target.searchParams.set('qa','1');target.searchParams.set('style','caillou');
    await page.goto(target.href,{waitUntil:'domcontentloaded',timeout:120000});
    await page.waitForFunction(()=>window.__viewer?.ready||window.__viewer?.error,null,{timeout:120000});
    assert.equal(await page.evaluate(()=>window.__viewer.error),null);await page.locator('#loading').waitFor({state:'hidden'});
    const inspection={position:[17*k,5.4*k,-8*k],target:[5.8*k,2.3*k,-6.2*k],fov:72};
    await page.evaluate(p=>window.__viewer.setInspectionCamera(p),inspection);
    const after=`build/verify/${name}-chair-after.png`;await page.screenshot({path:after});report.screenshots.push(after);
    const bottleProof=metadata.caillouVerification.bottle_objects.find(o=>o.overlay_id==='caillou.bottle.01.body');
    const bottleCenter=bottleProof.bounds.min.map((v,i)=>(v+bottleProof.bounds.max[i])/2);
    await page.evaluate(p=>window.__viewer.setInspectionCamera(p),{position:[bottleCenter[0]+.10,bottleProof.bounds.min[1]+.16,bottleCenter[2]+.49],target:[bottleCenter[0],bottleProof.bounds.min[1]+.12,bottleCenter[2]],fov:32});
    const close=`build/verify/${name}-bottle-detail.png`;await page.screenshot({path:close});report.screenshots.push(close);
    const base=await page.evaluate(()=>window.__viewer.sourceBaseTransforms());
    await page.evaluate(()=>window.__viewer.setStyle(0));
    const returned=await page.evaluate(()=>({transforms:window.__viewer.sourceTransforms(),scene:window.__viewer.snapshot(),nav:window.__viewer.navigationSnapshot()}));
    for(const id of Object.keys(base))eq(returned.transforms[id],base[id],1e-8);
    assert.equal(returned.scene.variant,null);assert.equal(returned.scene.activeAdditionalColliders.length,0);assert.equal(returned.scene.visibleSourceIds.length,882);
    assert.ok(returned.scene.visibleSourceIds.includes('source.mesh.000502'));assert.ok(returned.scene.visibleSourceIds.includes('source.mesh.000516'));
    assert.ok(returned.scene.variantReplacement.overlays.every(o=>!o.visible));
    await page.evaluate(p=>window.__viewer.setInspectionCamera(p),inspection);
    const before=`build/verify/${name}-chair-before.png`;await page.screenshot({path:before});report.screenshots.push(before);
    for(const style of [1,2]){
      await page.evaluate(s=>window.__viewer.setStyle(s),style);
      const restoredStyle=await page.evaluate(()=>({transforms:window.__viewer.sourceTransforms(),scene:window.__viewer.snapshot()}));
      for(const id of Object.keys(base))eq(restoredStyle.transforms[id],base[id],1e-8);
      assert.equal(restoredStyle.scene.visibleSourceIds.length,metadata.expected.active[style].walk);
      assert.ok(restoredStyle.scene.variantReplacement.overlays.every(o=>!o.visible));assert.equal(restoredStyle.scene.activeAdditionalColliders.length,0);
    }
    report.checks.push({name:'temporary-lock-restores-original-furniture-and-removes-bottles',pass:true,scope:'Local fixture changes only singleDisplay to false; public metadata remains locked.'});
    // Reconstruct the previous Caillou recipe for a matched before/after view.
    const previous=structuredClone(metadata),oldVariant=previous.presentations.variants[0];
    oldVariant.hideSourceIds=['source.mesh.000531','source.mesh.000532'];oldVariant.overlays=oldVariant.overlays.filter(o=>o.asset==='caillou');
    const oldChair=oldVariant.placementOverrides.find(p=>p.rootSourceId==='source.group.000503');
    oldChair.translation=[-.6993716955184937,0,.5890727043151855];
    oldChair.bounds=Object.fromEntries(['min','max'].map(side=>[side,oldChair.originalBounds[side].map((v,i)=>v+oldChair.translation[i])]));
    oldChair.additionalColliders[0].bounds=[-oldChair.bounds.max[2]/k,-oldChair.bounds.min[2]/k,oldChair.bounds.min[0]/k,oldChair.bounds.max[0]/k];
    oldVariant.placementOverrides=[oldChair];
    await context.unroute('**/assets/scene-meta.json');await context.route('**/assets/scene-meta.json',route=>route.fulfill({json:previous}));
    await page.goto(target.href,{waitUntil:'domcontentloaded',timeout:120000});
    await page.waitForFunction(()=>window.__viewer?.ready||window.__viewer?.error,null,{timeout:120000});assert.equal(await page.evaluate(()=>window.__viewer.error),null);
    await page.locator('#loading').waitFor({state:'hidden'});await page.evaluate(p=>window.__viewer.setInspectionCamera(p),inspection);
    const previousShot=`build/verify/${name}-previous-caillou.png`;await page.screenshot({path:previousShot});report.screenshots.push(previousShot);
    await context.close();
  }
  await Promise.all(pending);assert.ok(report.responses.every(r=>r.pass));for(const filename of expected.keys())assert.ok(report.responses.some(r=>new URL(r.url).pathname.endsWith('/'+filename)));
  assert.deepEqual(report.browser_errors,[]);report.passed=true;
}catch(error){report.error=error.stack;}
finally{await Promise.allSettled(pending);await browser.close();report.finished_at=new Date().toISOString();await writeFile(`build/verify/${name}.json`,JSON.stringify(report,null,2)+'\n');}
console.log(JSON.stringify({passed:report.passed,checks:report.checks.length,screenshots:report.screenshots,browser_errors:report.browser_errors,error:report.error},null,2));
if(!report.passed)process.exitCode=1;
