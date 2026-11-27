/** One bounded anonymous hosted smoke; full interactions are checked locally. */
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {chromium} from 'playwright';
const url=process.argv[2];assert.ok(url?.startsWith('https://'),'Pass the deployed HTTPS URL');
const prefix=process.argv[3]||'public-viewer';assert.match(prefix,/^[a-z0-9-]+$/,'Use a safe report prefix');
const meta=JSON.parse(await readFile('web/public/assets/scene-meta.json','utf8'));
const html=await readFile('web/dist/index.html','utf8');
const bundle=html.match(/src="([^\"]+\.js)"/)[1].split('/').at(-1);
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const expected=new Map([[meta.assets.model.url,{...meta.assets.model}],[meta.assets.environment.url,{...meta.assets.environment}],
  [bundle,{sha256:sha(await readFile('web/dist/assets/'+bundle))}]]);
const report={url,started_at:new Date().toISOString(),fresh_anonymous_context:true,viewport:{width:390,height:844},real_device_test:false,passed:false,responses:[],browser_errors:[],checks:[]};
const browser=await chromium.launch({headless:true,args:['--enable-unsafe-swiftshader']});
const pending=[];
try{
  const context=await browser.newContext({viewport:report.viewport,hasTouch:true,isMobile:true,deviceScaleFactor:1,reducedMotion:'reduce'});
  const page=await context.newPage();page.setDefaultTimeout(15000);
  page.on('pageerror',error=>report.browser_errors.push(error.message));
  page.on('response',response=>{const filename=new URL(response.url()).pathname.split('/').at(-1),want=expected.get(filename);if(want)pending.push((async()=>{
    const bytes=await response.body(),hash=sha(bytes);report.responses.push({url:response.url(),status:response.status(),bytes:bytes.length,sha256:hash,pass:response.ok()&&hash===want.sha256&&(!want.bytes||bytes.length===want.bytes)});
  })().catch(error=>report.responses.push({url:response.url(),pass:false,error:error.message})));});
  const response=await page.goto(url,{waitUntil:'domcontentloaded',timeout:120000});
  report.document={status:response.status(),url:response.url()};assert.ok(response.ok());
  let frame;const deadline=Date.now()+120000;
  while(Date.now()<deadline&&!frame){for(const candidate of page.frames()){if(await candidate.evaluate(()=>Boolean(window.__viewer)).catch(()=>false)){frame=candidate;break;}}if(!frame)await page.waitForTimeout(150);}
  assert.ok(frame,'Hosted viewer API missing');report.viewer_frame_url=frame.url();
  await frame.waitForFunction(()=>window.__viewer.ready||window.__viewer.error,null,{timeout:120000});
  assert.equal(await frame.evaluate(()=>window.__viewer.error),null);
  await frame.locator('#loading').waitFor({state:'hidden'});
  const snapshot=()=>frame.evaluate(()=>window.__viewer.snapshot());
  let state=await snapshot();assert.equal(state.style,0);assert.equal(state.mode,'walk');assert.equal(state.visibleSourceIds.length,882);assert.equal(state.visibility.pass,true);assert.equal(state.sourceGeometry.pass,true);
  report.checks.push({name:'ready-source-inventory',pass:true,meshes:state.sourceMeshes,triangles:state.sourceTriangles,visible:state.visibleSourceIds.length});
  const click=id=>frame.locator(id).click({noWaitAfter:true,timeout:15000});
  await click('#mode-orbit');state=await snapshot();assert.equal(state.mode,'orbit');assert.equal(state.visibleSourceIds.length,817);
  await click('#menu-toggle');await frame.locator('#style-select').selectOption('1',{noWaitAfter:true});
  if(await frame.locator('#menu-close').isVisible())await click('#menu-close');
  state=await snapshot();assert.equal(state.style,1);assert.equal(state.visibleSourceIds.length,849);
  await click('#mode-walk');await frame.evaluate(()=>window.__viewer.setRoom('carport'));
  await frame.waitForFunction(()=>{const n=window.__viewer.navigationSnapshot();return !n.navigating&&!n.routePending;},null,{timeout:15000});
  report.checks.push({name:'mode-and-style-menu',pass:true});
  const before=await snapshot(),joystick=await frame.locator('#joystick').boundingBox(),canvas=await frame.locator('#viewer').boundingBox();
  const a={id:1,x:joystick.x+joystick.width/2,y:joystick.y+joystick.height/2},b={id:2,x:canvas.x+canvas.width*.7,y:canvas.y+canvas.height*.4};
  const cdp=await context.newCDPSession(page);
  await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[a,b]});
  for(let i=1;i<=5;i++){await cdp.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{...a,y:a.y-32},{...b,x:b.x+i*7}]});await page.waitForTimeout(45);}
  await cdp.send('Input.dispatchTouchEvent',{type:'touchCancel',touchPoints:[]});
  const after=await snapshot(),delta=Math.hypot(...before.camera.position.map((v,i)=>v-after.camera.position[i]));
  assert.ok(delta>.005);assert.ok(Math.max(...before.camera.quaternion.map((v,i)=>Math.abs(v-after.camera.quaternion[i])))>.005);
  assert.deepEqual(after.navigation.joystick,{x:0,y:0});
  report.checks.push({name:'simultaneous-touch-and-cancel',pass:true,moved_m:delta});
  await page.screenshot({path:`build/verify/${prefix}-hosted-phone.png`});
  // Keep a readable published-scene proof after the touch interaction check.
  await frame.evaluate(()=>{window.__viewer.setStyle(0);window.__viewer.setRoom('living');});
  await frame.waitForFunction(()=>{const n=window.__viewer.navigationSnapshot();return !n.navigating&&!n.routePending;},null,{timeout:15000});
  await page.setViewportSize({width:960,height:720});
  report.scene_proof=prefix==='public-viewer'?'build/verify/detail-public-living.png':`build/verify/${prefix}-public-living.png`;
  await page.screenshot({path:report.scene_proof});
  await Promise.all(pending);assert.ok(report.responses.every(r=>r.pass));for(const filename of expected.keys())assert.ok(report.responses.some(r=>new URL(r.url).pathname.endsWith('/'+filename)),`Missing response ${filename}`);
  assert.deepEqual(report.browser_errors,[]);report.passed=true;
}catch(error){report.error=error.stack;}
finally{await Promise.all(pending);await browser.close();report.finished_at=new Date().toISOString();await mkdir('build/verify',{recursive:true});await writeFile(`build/verify/${prefix}-hosted.json`,JSON.stringify(report,null,2)+'\n');}
console.log(JSON.stringify(report,null,2));if(!report.passed)process.exitCode=1;
