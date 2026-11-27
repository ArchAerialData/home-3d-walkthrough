/** Exercise the production viewer in fresh desktop/touch Chromium contexts.
 * This is layout/functional verification, never a real-phone FPS certification.
 * Usage: node scripts/build/verify_public_viewer.mjs [--url URL] [--quick|--readiness]
 *   [--report build/verify/public-viewer-local.json] [--resume build/checkpoint.json]
 */
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const repo = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const options = { url: 'http://127.0.0.1:4175/', quick: false, report: 'build/verify/public-viewer-local.json' };
for (let i = 0; i < process.argv.slice(2).length; i++) {
  const args = process.argv.slice(2), arg = args[i];
  if (arg === '--quick') options.quick = true;
  else if (arg === '--readiness') options.readiness = true;
  else if (['--url', '--report', '--resume'].includes(arg) && args[i + 1]) options[arg.slice(2)] = args[++i];
  else throw new Error('Use --url URL, --report PATH, --resume PATH, --quick or --readiness.');
}
const url = new URL(options.url);
if (!['http:', 'https:'].includes(url.protocol)) throw new Error('Use an HTTP(S) viewer URL.');
const output = path.resolve(repo, options.report);
if (!output.startsWith(path.join(repo, 'build') + path.sep)) throw new Error('Reports must remain under build/.');
const screenshots = output.replace(/\.json$/, '') + '-screenshots';
await mkdir(screenshots, { recursive: true });
const manifest = JSON.parse(await readFile(path.join(repo, 'build/extract/manifest.json'), 'utf8'));
const metadata = JSON.parse(await readFile(path.join(repo, 'web/public/assets/scene-meta.json'), 'utf8'));
const doorReport = JSON.parse(await readFile(path.join(repo, 'build/verify/doors-report.json'), 'utf8'));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const resume = options.resume ? JSON.parse(await readFile(path.resolve(repo, options.resume), 'utf8')) : null;
if(resume){
  assert.equal(resume.source_sha256,manifest.source_sha256);
  for(const item of resume.artifacts)assert.equal(hash(await readFile(path.resolve(repo,item.path))),item.sha256,`Reused evidence changed: ${item.path}`);
}
const ids = values => [...new Set(values)].sort();
const positionDelta = (a, b) => Math.hypot(...a.map((value, index) => value - b[index]));
const matrixDelta = (a, b) => Math.max(...a.map((value, index) => Math.abs(value - b[index])));
const report = { schema_version: 1, url: url.href, started_at: new Date().toISOString(), quick: options.quick, readiness: Boolean(options.readiness),
  fresh_anonymous_contexts: true, browser: 'Chromium', real_device_test: false,
  os_background_resume_test: false, source_sha256: manifest.source_sha256, expected_assets: metadata.assets,
  contexts: [], robustness: [], passed: false, reused_evidence: resume };
report.build_index_sha256=hash(await readFile(path.join(repo,'web/dist/index.html')));
const browser = await chromium.launch({ headless: true, args: ['--enable-unsafe-swiftshader'] });

async function viewerFrame(page) {
  const deadline = Date.now() + 120000;
  while (Date.now() < deadline) {
    for (const frame of page.frames()) {
      try { if (await frame.evaluate(() => Boolean(window.__viewer))) return frame; } catch { /* Navigating frame. */ }
    }
    await page.waitForTimeout(150);
  }
  throw new Error('No production viewer API appeared, including in embedded frames.');
}
async function ready(page) {
  const frame = await viewerFrame(page);
  await frame.waitForFunction(() => window.__viewer?.ready || window.__viewer?.error, null, { timeout: 120000 });
  const error = await frame.evaluate(() => window.__viewer.error);
  if (error) throw new Error(error);
  await frame.locator('#loading').waitFor({ state: 'hidden', timeout: 10000 });
  return frame;
}
const snapshot = frame => frame.evaluate(() => window.__viewer.snapshot());
const call = (frame, method, value) => frame.evaluate(async ({ method, value }) => window.__viewer[method](value), { method, value });
// These buttons do not navigate. Explicitly avoid Playwright's navigation
// barrier, which can stall after a completed native-dialog click in this build.
const click = (frame,selector) => frame.locator(selector).click({noWaitAfter:true,timeout:15000});
async function openMenu(frame) {
  if (!await frame.locator('#viewer-menu').evaluate(element => element.open)) await click(frame,'#menu-toggle');
}
async function select(frame, selector, value) {
  await openMenu(frame);
  await frame.locator(selector).selectOption(String(value));
}
function expectedVisible(style, mode) {
  return manifest.nodes.filter(node => node.type === 'Mesh'
    && (!node.style_id || node.style_id === manifest.styles[style].id)
    && (!node.wall_a_member || style === 0)
    && (mode !== 'orbit' || !node.roof_member)).map(node => node.source_id).sort();
}
function expectedColliders(style) {
  return manifest.runtime.colliders.flatMap((collider, index) => {
    const enabled = !collider.group_id || collider.group_id === manifest.styles[style].root_id
      || collider.group_id === manifest.runtime.wall_a_id && style === 0;
    return enabled ? [index] : [];
  });
}
function colliderIds(state) {
  return state.activeColliders.map(value => typeof value === 'number' ? value : value.source_index ?? value.source_collision_index).sort((a, b) => a - b);
}
function expectedBounds(bounds) {
  const s = .3048;
  return { min: [bounds.min[2] * s, bounds.min[1] * s, -bounds.max[0] * s],
    max: [bounds.max[2] * s, bounds.max[1] * s, -bounds.min[0] * s] };
}
function compareDoorBounds(actual, expected, field) {
  let maximum = 0;
  for (const component of expected.components) {
    const reference = expectedBounds(component[field]), measured = actual[component.source_id];
    assert.ok(measured, `Missing source bounds: ${component.source_id}`);
    maximum = Math.max(maximum, ...['min', 'max'].flatMap(key => reference[key].map((value, i) => Math.abs(value - measured[key][i]))));
  }
  assert.ok(maximum <= (doorReport.tolerance_m || 1e-4), `Door bounds error ${maximum}m`);
  return maximum;
}
async function checkLayout(frame) {
  const result = await frame.evaluate(() => {
    const targets = [...document.querySelectorAll('button,select')].map(element => {
      const rect = element.getBoundingClientRect(), style = getComputedStyle(element);
      return { id: element.id, width: rect.width, height: rect.height,
        visible: rect.width > 0 && rect.height > 0 && style.visibility !== 'hidden' && style.display !== 'none' };
    }).filter(item => item.visible);
    const primary = ['#joystick', '.mode-control', '#door-action'].flatMap(selector => {
      const element = document.querySelector(selector), rect = element?.getBoundingClientRect();
      return rect?.width && rect.height && getComputedStyle(element).visibility !== 'hidden'
        ? [{ selector, left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom }] : [];
    });
    const overlaps = [];
    for(let i=0;i<primary.length;i++)for(let j=i+1;j<primary.length;j++){
      const a=primary[i],b=primary[j],width=Math.min(a.right,b.right)-Math.max(a.left,b.left),height=Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top);
      if(width>1&&height>1)overlaps.push([a.selector,b.selector]);
    }
    return { viewport: [innerWidth, innerHeight], horizontalOverflow: document.documentElement.scrollWidth > innerWidth + 1,
      smallTargets: targets.filter(item => item.width < 43.5 || item.height < 43.5), targets, primaryControlOverlaps: overlaps };
  });
  assert.equal(result.horizontalOverflow, false, 'Horizontal page overflow');
  assert.deepEqual(result.smallTargets, [], 'Visible controls smaller than 44 CSS pixels');
  assert.deepEqual(result.primaryControlOverlaps, [], 'Primary scene controls overlap');
  return result;
}

try {
  for (const preset of [{ name: 'desktop', viewport: { width: 1440, height: 960 }, hasTouch: false, isMobile: false },
    { name: 'phone-portrait', viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true }]) {
    const context = await browser.newContext({ viewport: preset.viewport, hasTouch: preset.hasTouch, isMobile: preset.isMobile,
      deviceScaleFactor: 1, reducedMotion: 'reduce' });
    const page = await context.newPage(), cdp = await context.newCDPSession(page);
    const result = { name: preset.name, emulated_touch: preset.hasTouch, viewport: preset.viewport, steps: [],
      browser_errors: [], failed_requests: [], assets: [], initial_transfer: null };
    report.contexts.push(result);
    let phase = 'initial', transferred = 0;
    await cdp.send('Network.enable');
    cdp.on('Network.loadingFinished', event => { transferred += event.encodedDataLength; });
    page.on('pageerror', error => result.browser_errors.push({ phase, message: error.message }));
    page.on('console', message => { if (message.type() === 'error') result.browser_errors.push({ phase, message: message.text() }); });
    page.on('requestfailed', request => result.failed_requests.push({ phase, url: request.url(), error: request.failure()?.errorText }));
    const pendingAssets = [];
    page.on('response', response => {
      const name = new URL(response.url()).pathname.split('/').pop();
      const expected = Object.values(metadata.assets).find(item => item.url === name);
      if (expected) pendingAssets.push((async () => {
        const bytes = await response.body();
        result.assets.push({ url: response.url(), status: response.status(), bytes: bytes.length, sha256: hash(bytes),
          expected_sha256: expected.sha256, pass: response.ok() && bytes.length === expected.bytes && hash(bytes) === expected.sha256 });
      })().catch(error => result.assets.push({ url: response.url(), pass: false, error: error.message })));
    });
    async function step(name, action) {
      phase = name;
      try { const details = await action(); result.steps.push({ name, pass: true, details }); console.log(`${preset.name}: ${name} PASS`); return details; }
      catch (error) { result.steps.push({ name, pass: false, error: error.message }); console.error(`${preset.name}: ${name} FAIL ${error.message}`); return null; }
      finally { await writeFile(output,JSON.stringify(report,null,2)+'\n'); }
    }
    try {
      const start = performance.now();
      await page.goto(url.href, { waitUntil: 'domcontentloaded', timeout: 120000 });
      let frame = await ready(page);
      result.build_mode = await frame.locator('script[src*="/@vite/client"]').count() ? 'vite-development' : 'built-static';
      result.initial_transfer = { chromium_encoded_bytes: transferred, first_ready_ms: performance.now() - start,
        provisional_15mb_target_met: transferred <= 15_000_000,
        note: 'Fresh Chromium context; encoded response bytes include headers, exclude transport overhead. Development-module transfer differs from a static build. Not a phone-network benchmark.' };
      result.viewer_frame_url = frame.url();
      await step('initial-state', async () => {
        const state = await snapshot(frame);
        assert.equal(state.style, 0); assert.equal(state.mode, 'walk');
        assert.deepEqual(ids(state.visibleSourceIds), expectedVisible(0, 'walk'));
        assert.deepEqual(colliderIds(state), expectedColliders(0));
        assert.equal(state.doors.length, 9);
        assert.equal(state.navigation.activeDoorObstacleCount, 9);
        assert.equal(state.sourceGeometry.pass, true);
        assert.equal(state.batching.pass, true);
        assert.equal(state.visibility.pass, true);
        assert.deepEqual(state.visibleHelpers, []);
        assert.equal(state.upgradedMaterials.length, 131);
        return { mode: state.mode, style: state.style, render: state.render, batching: state.batching ?? state.batchValidation };
      });
      await step('all-style-and-roof-inventories', async () => {
        if(preset.name==='desktop'&&resume?.desktop_styles)return{reused:true,evidence:resume.desktop_styles};
        const states = [];
        for (let style = 0; style < 3; style++) {
          await select(frame, '#style-select', style);
          for (const mode of ['walk', 'orbit']) {
            await click(frame,`#mode-${mode}`);
            const state = await snapshot(frame);
            assert.equal(state.style, style); assert.equal(state.mode, mode);
            assert.deepEqual(ids(state.visibleSourceIds), expectedVisible(style, mode));
            assert.deepEqual(colliderIds(state), expectedColliders(style));
            assert.equal(state.visibility.pass, true);
            assert.deepEqual(state.visibleHelpers, []);
            states.push({ style, mode, visible_sources: state.visibleSourceIds.length, colliders: colliderIds(state).length, render: state.render });
            await frame.evaluate(() => new Promise(resolve => requestAnimationFrame(resolve)));
            if(!options.readiness)await page.screenshot({ path: path.join(screenshots, `${preset.name}-style${style}-${mode}.png`) });
          }
        }
        await select(frame, '#style-select', 0); await click(frame,'#mode-walk');
        return states;
      });
      await step('room-menu-and-help', async () => {
        if(preset.name==='desktop'&&resume?.desktop_room_and_help)return{reused:true,evidence:resume.desktop_room_and_help};
        const reusedRooms=preset.name==='desktop'?(resume?.desktop_room_ids||[]):[];
        const rooms = metadata.rooms.slice(0, options.quick ? 3 : options.readiness ? 5 : undefined).filter(room=>!reusedRooms.includes(room.id)), visited = [...reusedRooms];
        for (const room of rooms) {
          await select(frame, '#room-select', room.id);
          await frame.waitForFunction(id=>{
            const q=window.__viewer;if(!q?.ready)return false;
            const state=q.navigationSnapshot?.()??q.snapshot().navigation;
            return state.roomId===id&&!state.navigating&&!state.routePending;
          },room.id,{timeout:20000,polling:100});
          const state = await snapshot(frame); assert.equal(state.room?.id??state.room,room.id);assert.equal(state.mode, 'walk'); visited.push(room.id);
          console.log(`${preset.name}: selected room ${room.id}`);
        }
        await openMenu(frame); await click(frame,'#help-toggle');
        assert.equal(await frame.locator('#help-content').isVisible(), true);
        const menuLayout = await checkLayout(frame);
        await click(frame,'#help-toggle'); await click(frame,'#menu-close');
        await call(frame, 'setRoom', 'living');
        return { visited, reused_room_ids:reusedRooms, menuLayout };
      });
      if (!preset.hasTouch) await step('independent-door-endpoints', async () => {
        const checks = [];
        await call(frame, 'reset');
        for (const expected of doorReport.doors.slice(0, options.quick ? 1 : undefined)) {
          const componentIds = expected.components.map(item => item.source_id), selected = new Set(componentIds);
          const before = await frame.evaluate(() => window.__viewer.sourceTransforms());
          const initial = (await snapshot(frame)).doors.find(item => item.id === expected.id);
          assert.ok(initial.progress >= .999, `${expected.id} must start at original-open pose`);
          await frame.evaluate(id=>window.__viewer.setDoorProgress(id,0),expected.id);
          const closed = await frame.evaluate(ids => window.__viewer.sourceBounds(ids), componentIds);
          const closedError = compareDoorBounds(closed, expected, 'closed_bounds_html');
          const after = await frame.evaluate(() => window.__viewer.sourceTransforms());
          const moved = Object.keys(before).filter(id => !selected.has(id) && matrixDelta(before[id], after[id]) > 1e-5);
          assert.deepEqual(moved, [], 'Door animation moved unrelated source meshes');
          await frame.evaluate(id=>window.__viewer.setDoorProgress(id,.5),expected.id);
          const midpoint=await frame.evaluate(()=>window.__viewer.sourceTransforms());
          assert.ok(componentIds.every(id=>matrixDelta(before[id],midpoint[id])>1e-4&&matrixDelta(after[id],midpoint[id])>1e-4),'Door midpoint is not distinct from both endpoints');
          assert.deepEqual(Object.keys(before).filter(id=>!selected.has(id)&&matrixDelta(before[id],midpoint[id])>1e-5),[],'Door midpoint moved unrelated meshes');
          await frame.evaluate(id=>window.__viewer.setDoorProgress(id,1),expected.id);
          const opened = await frame.evaluate(ids => window.__viewer.sourceBounds(ids), componentIds);
          checks.push({ id: expected.id, closed_error_m: closedError, open_error_m: compareDoorBounds(opened, expected, 'open_bounds_html') });
          console.log(`${preset.name}: checked door ${expected.id}`);
        }
        return checks;
      });
      await step(preset.hasTouch ? 'simultaneous-touch-move-look-and-cancel' : 'keyboard-and-mouse-navigation', async () => {
        await call(frame, 'setRoom', 'carport');
        await page.waitForTimeout(150);
        const before = await snapshot(frame), box = await frame.locator('#viewer').boundingBox();
        if (preset.hasTouch) {
          const joystick = await frame.locator('#joystick').boundingBox(); assert.ok(joystick);
          const a = { id: 1, x: joystick.x + joystick.width/2, y: joystick.y + joystick.height/2 };
          const b = { id: 2, x: box.x + box.width*.68, y: box.y + box.height*.45 };
          await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [a, b] });
          for (let i=1;i<=8;i++) { await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ ...a, y:a.y-35 }, { ...b, x:b.x+i*6 }] }); await page.waitForTimeout(35); }
          await cdp.send('Input.dispatchTouchEvent', { type: 'touchCancel', touchPoints: [] });
        } else {
          await frame.locator('#viewer').focus(); await page.keyboard.down('KeyW'); await page.waitForTimeout(350); await page.keyboard.up('KeyW');
          await page.mouse.move(box.x+box.width*.6, box.y+box.height*.45); await page.mouse.down();
          await page.mouse.move(box.x+box.width*.6+70, box.y+box.height*.45+10, { steps:8 }); await page.mouse.up();
        }
        const after = await snapshot(frame);
        assert.ok(positionDelta(before.camera.position, after.camera.position) > .005, 'Walk input did not move camera');
        assert.ok(matrixDelta(before.camera.quaternion, after.camera.quaternion) > .005, 'Look input did not rotate camera');
        await page.waitForTimeout(250); const stopped = await snapshot(frame);
        assert.ok(positionDelta(after.camera.position, stopped.camera.position) < 1e-4, 'Movement continued after release/cancel');
        return { moved_m: positionDelta(before.camera.position, after.camera.position), stopped_delta_m: positionDelta(after.camera.position, stopped.camera.position) };
      });
      if(!preset.hasTouch) await step('menu-cancels-held-movement', async()=>{
        await frame.locator('#viewer').focus();await page.keyboard.down('KeyW');
        await page.waitForTimeout(100);await openMenu(frame);await page.waitForTimeout(100);
        const paused=await snapshot(frame);assert.equal(paused.navigation.keysHeld,0);
        await page.waitForTimeout(200);const still=await snapshot(frame);
        assert.ok(positionDelta(paused.camera.position,still.camera.position)<1e-4,'Camera moves behind open menu');
        await page.keyboard.up('KeyW');await click(frame,'#menu-close');await page.waitForTimeout(150);
        const resumed=await snapshot(frame);assert.ok(positionDelta(still.camera.position,resumed.camera.position)<1e-4,'Held movement resumes after closing menu');
        return{keys_cleared:true,resumed_without_motion:true};
      });
      await step('orbit-zoom-and-layout', async () => {
        await click(frame,'#mode-orbit'); const before = await snapshot(frame);
        const box = await frame.locator('#viewer').boundingBox(), x=box.x+box.width/2, y=box.y+box.height/2;
        if (preset.hasTouch) {
          await cdp.send('Input.dispatchTouchEvent', {type:'touchStart',touchPoints:[{id:1,x:x-45,y},{id:2,x:x+45,y}]});
          await cdp.send('Input.dispatchTouchEvent', {type:'touchMove',touchPoints:[{id:1,x:x-85,y},{id:2,x:x+85,y}]});
          await cdp.send('Input.dispatchTouchEvent', {type:'touchEnd',touchPoints:[]});
        } else { await page.mouse.move(x,y); await page.mouse.wheel(0,-250); }
        await page.waitForTimeout(200); const after=await snapshot(frame);
        assert.ok(positionDelta(before.camera.position,after.camera.position)>.01,'Orbit zoom did not move camera');
        const portrait = await checkLayout(frame);
        await page.screenshot({ path:path.join(screenshots,`${preset.name}-orbit.png`) });
        if(preset.hasTouch){
          await page.setViewportSize({width:844,height:390});await page.waitForTimeout(200);await checkLayout(frame);
          await page.screenshot({path:path.join(screenshots,'phone-landscape-orbit.png')});
          await click(frame,'#mode-walk');await checkLayout(frame);
          await page.setViewportSize({width:360,height:780});await page.waitForTimeout(200);await checkLayout(frame);
          await page.screenshot({path:path.join(screenshots,'phone-narrow-walk.png')});
        }
        return { portrait, orbit_zoom_delta_m:positionDelta(before.camera.position,after.camera.position) };
      });
      await step('reset-and-public-assets', async () => {
        if(preset.hasTouch){await page.setViewportSize(preset.viewport);await page.waitForTimeout(150);}
        const modeBeforeReset=(await snapshot(frame)).mode;
        await openMenu(frame); await click(frame,'#reset-view');
        const state = await snapshot(frame); assert.equal(state.mode,modeBeforeReset,'Reset must retain the selected navigation mode');
        assert.ok(state.doors.every(door=>Math.abs(door.progress-1)<1e-6&&Math.abs(door.target-1)<1e-6),'Reset must restore original-open door poses');
        assert.equal(state.navigation.navigating,false);assert.equal(state.navigation.routePending,false);
        await Promise.all(pendingAssets);
        assert.ok(result.assets.length >= 2, 'Expected model and environment responses');
        assert.ok(result.assets.every(item => item.pass), 'A public model/environment response differs from the verified asset');
        await page.screenshot({path:path.join(screenshots,`${preset.name}-${state.mode}.png`)});
        return { state:{style:state.style,mode:state.mode,room:state.room}, assets:result.assets };
      });
      if(!options.quick) await step('graphics-context-loss-recovery', async () => {
        const supported=await frame.evaluate(()=>{const canvas=document.querySelector('#viewer'),gl=canvas.getContext('webgl2');const ext=gl?.getExtension('WEBGL_lose_context');if(!ext)return false;ext.loseContext();return true;});
        assert.ok(supported,'Context-loss extension unavailable');
        await frame.locator('#retry').waitFor({state:'visible',timeout:10000});
        await frame.locator('#retry').click();frame=await ready(page);
        return { user_visible_retry:true,recovered:(await snapshot(frame)).mode };
      });
    } catch(error) { result.steps.push({name:'viewer-startup',pass:false,error:error.message}); }
    finally { await Promise.all(pendingAssets); await context.close(); }
    result.unexpected_errors=result.browser_errors.filter(item=>item.phase!=='graphics-context-loss-recovery');
    result.passed=result.steps.every(item=>item.pass)&&result.unexpected_errors.length===0;
  }
  if(!options.quick){
    const context=await browser.newContext({viewport:{width:390,height:844},hasTouch:true,isMobile:true,deviceScaleFactor:1,reducedMotion:'reduce'});
    let failedOnce=false;
    await context.route('**/*',route=>{
      if(!failedOnce&&new URL(route.request().url()).pathname.endsWith('/'+metadata.assets.model.url)){failedOnce=true;return route.abort('failed');}
      return route.continue();
    });
    try{
      const page=await context.newPage();await page.goto(url.href,{waitUntil:'domcontentloaded',timeout:120000});
      let frame=await viewerFrame(page);
      await frame.waitForFunction(()=>Boolean(window.__viewer.error),null,{timeout:120000});
      await frame.locator('#retry').waitFor({state:'visible',timeout:10000});
      const message=await frame.locator('#loading-label').textContent();
      await frame.locator('#retry').click();frame=await ready(page);
      assert.ok(failedOnce);assert.deepEqual(ids((await snapshot(frame)).visibleSourceIds),expectedVisible(0,'walk'));
      report.robustness.push({name:'asset-failure-and-visible-retry',pass:true,initial_message:message});
    }catch(error){report.robustness.push({name:'asset-failure-and-visible-retry',pass:false,error:error.message});}
    finally{await context.close();}
  }
  report.passed=report.contexts.length===2&&report.contexts.every(item=>item.passed)&&report.robustness.every(item=>item.pass);
} finally {
  report.finished_at=new Date().toISOString();
  await browser.close(); await mkdir(path.dirname(output),{recursive:true});
  await writeFile(output,JSON.stringify(report,null,2)+'\n');
}
console.log(JSON.stringify({passed:report.passed,report:path.relative(repo,output),contexts:report.contexts.map(item=>({name:item.name,passed:item.passed,failures:item.steps.filter(step=>!step.pass),errors:item.unexpected_errors}))},null,2));
if(!report.passed)process.exitCode=1;
