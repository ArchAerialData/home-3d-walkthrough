import test from 'node:test';
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const root = fileURLToPath(new URL('../', import.meta.url));
const metadata = { units: { meters_per_foot: .25 }, styles: [{ id: 'one', index: 0 }, { id: 'two', index: 1 }],
  navigation: { frame: 'html_feet', bounds: [-20, 20, -20, 20],
    camera: { eye: 5.4, collision_radius: .75, fov: 72, near: .4, far: 500,
      spawn: { x: -4, z: 0, yaw: 0, pitch: 0 }, orbit: { target: [0, 0, 0], radius: 92, phi: .6, theta: 0 } },
    colliders: [{ bounds: [0, .1, -4, 4], style_mask: 1, source_index: 0 }],
    rooms: [{ id: 'start', label: 'Start', footprints: [[-10, -1, -10, 10]], view: { eye: [-4, 5.4, 0], yaw: 0, pitch: 0 } },
      { id: 'other', label: 'Other', footprints: [[1, 10, -10, 10]], view: { eye: [4, 5.4, 0], yaw: Math.PI, pitch: 0 } }] } };

const html = `<!doctype html><style>body{margin:0}canvas{width:400px;height:700px}#stick{position:absolute;left:20px;top:560px;width:100px;height:100px;touch-action:none}#knob{width:30px;height:30px}</style>
<canvas id="canvas"></canvas><div id="stick"><div id="knob"></div></div><dialog id="menu">Menu</dialog>
<script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js","three/addons/":"/node_modules/three/examples/jsm/"}}</script>
<script type="module">
import {PerspectiveCamera} from 'three';import {createControls} from '/src/controls.js';
const realWorker=window.Worker;window.workers=[];
window.setup=(fakeWorker=false)=>{
 window.controls?.dispose();window.taps=0;
 window.Worker=fakeWorker?class {constructor(){this.handlers={};this.messages=[];workers.push(this)}addEventListener(k,f){this.handlers[k]=f}postMessage(v){this.messages.push(v)}terminate(){}reply(v){this.handlers.message({data:v})}}:realWorker;
 window.camera=new PerspectiveCamera(72,400/700,.1,125);
 window.controls=createControls({camera,canvas:document.querySelector('#canvas'),joystick:document.querySelector('#stick'),knob:document.querySelector('#knob'),metadata:${JSON.stringify(metadata)},onTap:()=>window.taps++});
};setup();window.ready=true;
</script>`;

test('real browser controls: simultaneous touch, cancellation, orbit pinch and stale routes', { timeout: 45000 }, async t => {
  const server = createServer(async (request, response) => {
    try {
      if (request.url === '/') { response.setHeader('content-type', 'text/html'); response.end(html); return; }
      const target = path.resolve(root, '.' + decodeURIComponent(new URL(request.url, 'http://local').pathname));
      if (!target.startsWith(root)) throw new Error('Invalid test path');
      response.setHeader('content-type', 'text/javascript'); response.end(await readFile(target));
    } catch { response.writeHead(404); response.end(); }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  let browser;
  try {
    browser = await chromium.launch({ headless: true });
    const context = await browser.newContext({ viewport: { width: 400, height: 700 }, hasTouch: true, isMobile: true });
    const page = await context.newPage(), errors = [];
    page.on('pageerror', error => errors.push(String(error)));
    await page.goto(`http://127.0.0.1:${server.address().port}/`);
    await page.waitForFunction(() => window.ready === true);
    const cdp = await context.newCDPSession(page);
    const touch = (type, points) => cdp.send('Input.dispatchTouchEvent', { type,
      touchPoints: points.map(([id, x, y]) => ({ id, x, y, radiusX: 2, radiusY: 2, force: 1 })) });

    await t.test('thumb movement and look drag can operate simultaneously without a door tap', async () => {
      await touch('touchStart', [[1, 70, 610], [2, 280, 220]]);
      await touch('touchMove', [[1, 70, 575], [2, 240, 245]]);
      await page.evaluate(() => { for (let i = 0; i < 10; i++) controls.update(.05); });
      const moved = await page.evaluate(() => controls.snapshot());
      assert.ok(Math.abs(moved.positionHtml.z) > .1);
      assert.ok(Math.abs(moved.positionHtml.yaw) > .1);
      await touch('touchEnd', []);
      const before = await page.evaluate(() => controls.snapshot().positionHtml);
      await page.evaluate(() => controls.update(.05));
      assert.deepEqual(await page.evaluate(() => controls.snapshot().positionHtml), before);
      assert.equal(await page.evaluate(() => taps), 0);
    });

    await t.test('blur and an opened dialog clear held keys and joystick input', async () => {
      await page.keyboard.down('KeyW');
      await page.evaluate(() => window.dispatchEvent(new Event('blur')));
      assert.equal(await page.evaluate(() => controls.snapshot().keysHeld), 0);
      await page.keyboard.up('KeyW');
      await touch('touchStart', [[1, 70, 575]]);
      await page.evaluate(() => document.querySelector('#menu').showModal());
      await page.waitForFunction(() => controls.snapshot().joystick.y === 0);
      await page.keyboard.down('KeyW');
      assert.equal(await page.evaluate(() => controls.snapshot().keysHeld), 0);
      await page.keyboard.up('KeyW'); await touch('touchEnd', []);
      await page.evaluate(() => document.querySelector('#menu').close());
    });

    await t.test('orbit pinches zoom and blur cancels captured orbit pointers', async () => {
      await page.evaluate(() => controls.setMode('orbit'));
      const before = await page.evaluate(() => camera.position.length());
      await touch('touchStart', [[1, 140, 300], [2, 260, 300]]);
      await touch('touchMove', [[1, 90, 300], [2, 310, 300]]);
      await page.evaluate(() => controls.update(.05));
      assert.ok(await page.evaluate(() => camera.position.length()) < before);
      await page.evaluate(() => window.dispatchEvent(new Event('blur')));
      await touch('touchEnd', []);
      await page.evaluate(() => controls.setMode('walk'));
      assert.equal(await page.evaluate(() => controls.snapshot().fieldOfView), 72);
      assert.equal(await page.evaluate(() => controls.snapshot().nearMeters), .1);
    });

    await t.test('a real worker returns a safe route and an unavailable worker safely teleports', async () => {
      await page.evaluate(() => { setup(); controls.goToRoom('other'); });
      await page.waitForFunction(() => !controls.snapshot().routePending);
      assert.equal(await page.evaluate(() => controls.snapshot().navigating), true);
      await page.evaluate(() => { for (let i = 0; i < 100; i++) controls.update(.05); });
      const arrived = await page.evaluate(() => controls.snapshot());
      assert.equal(arrived.roomId, 'other', JSON.stringify(arrived));
      assert.equal(await page.evaluate(() => controls.snapshot().navigating), false);
      await page.evaluate(() => { setup(true); controls.goToRoom('other'); workers.at(-1).handlers.error(); });
      assert.equal(await page.evaluate(() => controls.snapshot().roomId), 'other');
      assert.equal(await page.evaluate(() => controls.snapshot().navigating), false);
    });

    await t.test('selecting the current room finishes an orientation-only transition', async () => {
      await page.evaluate(() => { setup(); controls.setStyle(1); controls.goToRoom('other', { immediate: true }); });
      // Turn the camera without moving from the room preset, then choose it again.
      await touch('touchStart', [[1, 280, 220]]);
      await touch('touchMove', [[1, 240, 220]]);
      await touch('touchEnd', []);
      const before = await page.evaluate(() => controls.snapshot());
      assert.ok(Math.abs(before.positionHtml.yaw - Math.PI) > .1);
      await page.evaluate(() => controls.goToRoom('other'));
      assert.equal(await page.evaluate(() => controls.snapshot().navigating), true);
      await page.evaluate(() => controls.update(.05));
      const during = await page.evaluate(() => controls.snapshot());
      assert.equal(during.positionHtml.x, before.positionHtml.x);
      assert.equal(during.positionHtml.z, before.positionHtml.z);
      assert.ok(Math.abs(during.positionHtml.yaw - Math.PI) < Math.abs(before.positionHtml.yaw - Math.PI));
      assert.notEqual(during.positionHtml.yaw, Math.PI);
      await page.evaluate(() => { for (let i = 0; i < 20; i++) controls.update(.05); });
      const after = await page.evaluate(() => controls.snapshot());
      assert.equal(after.navigating, false);
      assert.equal(after.positionHtml.yaw, Math.PI);
      assert.equal(after.positionHtml.x, before.positionHtml.x);
      assert.equal(after.positionHtml.z, before.positionHtml.z);
    });

    await t.test('captured walk poses preserve exact position and adapt framing only until room selection or reset',async()=>{
      const pose={frame:'html_feet',eye:[-5,6,1],yaw:-1.6,pitch:-.02,fov:72,referenceAspect:1};
      await page.evaluate(pose=>{setup();window.testPose=pose;controls.setWalkPose(pose);controls.update(.05);},pose);
      const current=await page.evaluate(()=>({state:controls.snapshot(),position:camera.position.toArray(),matches:controls.matchesWalkPose(testPose)}));
      assert.deepEqual(current.position,[.25,1.5,1.25]);assert.equal(current.matches,true);
      assert.ok(Math.abs(current.state.fieldOfView-2*Math.atan(Math.tan(72*Math.PI/360)/(400/700))*180/Math.PI)<1e-8);
      await page.evaluate(()=>{camera.aspect=.1;controls.resize();});assert.equal(await page.evaluate(()=>camera.fov),120);
      await page.evaluate(()=>{camera.aspect=2;controls.resize();});assert.ok(Math.abs(await page.evaluate(()=>camera.fov)-72)<1e-8);
      await page.evaluate(()=>{controls.setMode('orbit');controls.setMode('walk');});
      assert.equal(await page.evaluate(()=>controls.matchesWalkPose(testPose)),true);
      const before=await page.evaluate(()=>controls.snapshot().positionHtml);
      assert.equal(await page.evaluate(()=>controls.setWalkPose({...testPose,eye:[.05,6,0]})),false);
      assert.deepEqual(await page.evaluate(()=>controls.snapshot().positionHtml),before);
      await page.evaluate(()=>controls.goToRoom('other',{immediate:true}));
      const room=await page.evaluate(()=>controls.snapshot());assert.equal(room.positionHtml.y,5.4);assert.equal(room.walkReferenceAspect,null);assert.ok(Math.abs(room.fieldOfView-72)<1e-8);
      await page.evaluate(()=>{controls.setWalkPose(testPose);controls.reset();});
      assert.equal(await page.evaluate(()=>controls.snapshot().walkReferenceAspect),null);
      assert.equal(await page.evaluate(()=>controls.snapshot().positionHtml.y),5.4);
    });
    await t.test('Caillou placement collisions are additional, block the moved chair and clear for original styles',async()=>{
      const variant={id:'caillou',placementOverrides:[{rootSourceId:'source.group.chair',colliderOverrides:[],additionalColliders:[{id:'caillou.armchair',bounds:[-6,-5,-1,1],style_mask:1}]}]};
      await page.evaluate(variant=>{setup();controls.setPresentation(variant,0);},variant);
      const selected=await page.evaluate(()=>controls.snapshot());
      assert.deepEqual(selected.activeColliderIndices,[0]);assert.deepEqual(selected.activeColliderIds,[0,'caillou.armchair']);assert.equal(selected.activeAdditionalColliders.length,1);
      await page.keyboard.down('KeyA');await page.evaluate(()=>{for(let i=0;i<10;i++)controls.update(.05);});await page.keyboard.up('KeyA');
      assert.ok(await page.evaluate(()=>controls.positionHtml.x)>=-4.25-1e-8);
      await page.evaluate(()=>controls.setPresentation(null,0));
      assert.deepEqual(await page.evaluate(()=>controls.snapshot().activeAdditionalColliders),[]);
      assert.deepEqual(await page.evaluate(()=>controls.snapshot().activeColliderIds),[0]);
      await page.keyboard.down('KeyA');await page.evaluate(()=>{for(let i=0;i<10;i++)controls.update(.05);});await page.keyboard.up('KeyA');
      assert.ok(await page.evaluate(()=>controls.positionHtml.x)<-6);
    });
    await t.test('stale worker responses cannot move the camera after style, mode, input, pose or reset', async () => {
      for (const action of ['style', 'mode', 'key', 'reset','pose']) {
        await page.evaluate(() => { setup(true); controls.goToRoom('other'); });
        assert.equal(await page.evaluate(() => controls.snapshot().routePending), true);
        await page.evaluate(action => {
          if (action === 'style') controls.setStyle(1);
          else if (action === 'mode') controls.setMode('orbit');
          else if (action === 'reset') controls.reset();
          else if(action==='pose')controls.setWalkPose({frame:'html_feet',eye:[-5,5.4,1],yaw:1,pitch:0,fov:72});
          else window.dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyW', bubbles: true }));
        }, action);
        const before = await page.evaluate(() => controls.snapshot().positionHtml);
        await page.evaluate(() => { const w = workers.at(-1), request = w.messages[0]; w.reply({ token: request.token, path: [request.start, request.goal] }); });
        assert.deepEqual(await page.evaluate(() => controls.snapshot().positionHtml), before);
        assert.equal(await page.evaluate(() => controls.snapshot().navigating), false);
      }
    });
    await t.test('Exit resumes walking beside obstacles throughout the expanded outdoors',async()=>{
      await page.evaluate(()=>{setup();controls.setVehicleBounds([-44,-40,-5,-1]);controls.setSuspended(true);});
      for(const eye of [[100,5.4,-100],[-150,5.4,240],[0,5.4,0]]){
        const result=await page.evaluate(eye=>controls.resumeWalkNear({frame:'html_feet',eye,yaw:0,pitch:0,fov:72}),eye);assert.equal(result,true);
        const before=await page.evaluate(()=>controls.snapshot().positionHtml);
        await page.evaluate(()=>{window.dispatchEvent(new KeyboardEvent('keydown',{code:'KeyW'}));controls.update(.05);window.dispatchEvent(new KeyboardEvent('keyup',{code:'KeyW'}));});
        const after=await page.evaluate(()=>controls.snapshot().positionHtml);assert.ok(Math.hypot(after.x-before.x,after.z-before.z)>0);
      }
    });
    assert.deepEqual(errors, []);
    await context.close();
  } finally { await browser?.close(); await new Promise(resolve => server.close(resolve)); }
});
