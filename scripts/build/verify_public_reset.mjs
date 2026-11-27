/** Focused reset contract: reset the selected mode and original-open doors. */
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { chromium } from 'playwright';

const url=process.argv[2]||'http://127.0.0.1:4175/';
const metadata=JSON.parse(await readFile('web/public/assets/scene-meta.json','utf8'));
const browser=await chromium.launch({headless:true,args:['--enable-unsafe-swiftshader']});
const report={url,passed:false,checks:[],fresh_anonymous_context:true,browser_errors:[]};
try{
  const context=await browser.newContext({viewport:{width:640,height:480},reducedMotion:'reduce'});
  const page=await context.newPage();page.on('pageerror',e=>report.browser_errors.push(e.message));
  await page.goto(url,{waitUntil:'domcontentloaded'});
  await page.waitForFunction(()=>window.__viewer?.ready,null,{timeout:120000});
  const snapshot=()=>page.evaluate(()=>window.__viewer.snapshot());
  const click=id=>page.locator(id).click({noWaitAfter:true,timeout:15000});
  const delta=(a,b)=>Math.max(...a.map((v,i)=>Math.abs(v-b[i])));
  for(const mode of ['orbit','walk']){
    await page.evaluate(mode=>{window.__viewer.setMode(mode);window.__viewer.reset();},mode);
    const initial=await snapshot();
    await page.evaluate(id=>window.__viewer.setDoorProgress(id,0),initial.doors[0].id);
    if(mode==='orbit'){await page.mouse.move(320,240);await page.mouse.wheel(0,-200);}
    else{await page.locator('#viewer').focus();await page.keyboard.down('KeyW');await page.waitForTimeout(180);await page.keyboard.up('KeyW');}
    await click('#menu-toggle');await click('#reset-view');
    const final=await snapshot();
    assert.equal(final.mode,mode);assert.ok(delta(initial.camera.position,final.camera.position)<1e-5);
    assert.ok(delta(initial.camera.quaternion,final.camera.quaternion)<1e-5);
    assert.ok(final.doors.every(d=>Math.abs(d.progress-1)<1e-6&&Math.abs(d.target-1)<1e-6));
    assert.equal(final.navigation.navigating,false);assert.equal(final.navigation.routePending,false);
    report.checks.push({mode,pass:true,position_delta_m:delta(initial.camera.position,final.camera.position)});
  }
  report.assets=[];
  for(const expected of [metadata.assets.model,metadata.assets.environment]){
    const response=await context.request.get(new URL('assets/'+expected.url,url).href);
    const bytes=await response.body(),sha256=createHash('sha256').update(bytes).digest('hex');
    assert.ok(response.ok());assert.equal(bytes.length,expected.bytes);assert.equal(sha256,expected.sha256);
    report.assets.push({url:response.url(),bytes:bytes.length,sha256,pass:true});
  }
  assert.deepEqual(report.browser_errors,[]);report.passed=true;
}catch(error){report.error=error.stack;}
finally{await browser.close();await mkdir('build/verify',{recursive:true});await writeFile('build/verify/public-viewer-reset.json',JSON.stringify(report,null,2)+'\n');}
console.log(JSON.stringify(report,null,2));if(!report.passed)process.exitCode=1;
