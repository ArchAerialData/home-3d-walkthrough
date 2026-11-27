/** Reproduce fixed-camera comparisons of original HTML and Blender roundtrip.
 * Usage: node scripts/build/verify_roundtrip.mjs [--url http://127.0.0.1:4174/]
 * Without --url, reuses the expected local QA server or starts/stops a child.
 * Writes only build/verify/visual-report.json and build/verify/screenshots/*.png.
 * Pixel differences are diagnostic; geometry inventory mismatches fail the run.
 */
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { createReadStream } from 'node:fs';
import { access, mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const argv = process.argv.slice(2);
if (argv.length && (argv.length !== 2 || argv[0] !== '--url')) {
  throw new Error('Usage: node scripts/build/verify_roundtrip.mjs [--url http://127.0.0.1:4174/]');
}
const baseUrl = new URL(argv.length ? argv[1] : 'http://127.0.0.1:4174/');
if (baseUrl.protocol !== 'http:' || !['127.0.0.1', 'localhost', '[::1]'].includes(baseUrl.hostname)) {
  throw new Error('Verification is limited to the local loopback QA server.');
}
if (baseUrl.searchParams.has('asset') && baseUrl.searchParams.get('asset') !== 'baseline') {
  throw new Error('Baseline fidelity verification requires asset=baseline. Use verify_materials.mjs for upgraded assets.');
}
const output = path.join(repoRoot, 'build/verify');
const screenshotDir = path.join(output, 'screenshots');
await access(path.join(output, 'roundtrip.glb'));
await access(path.join(repoRoot, 'build/extract/original.seeded.html'));
await mkdir(screenshotDir, { recursive: true });

async function sha256(filename) {
  const hash = createHash('sha256');
  for await (const chunk of createReadStream(filename)) hash.update(chunk);
  return hash.digest('hex');
}

async function expectedServerAvailable() {
  try {
    const response = await fetch(baseUrl, { signal: AbortSignal.timeout(1500) });
    const body = await response.text();
    if (response.ok && body.includes('Original / Blender extraction comparison')) return true;
    throw new Error(`Port is serving a different application: ${baseUrl.origin}`);
  } catch (error) {
    if (error.message?.startsWith('Port is serving')) throw error;
    return false;
  }
}

let serverProcess, browser;
const browserErrors = [];
try {
  if (!(await expectedServerAvailable())) {
    if (argv.length) throw new Error(`The verification viewer is unavailable at ${baseUrl.href}`);
    serverProcess = spawn(process.execPath, [path.join(repoRoot, 'scripts/build/serve_verification.mjs'), '--port', '4174'],
      { cwd: repoRoot, windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'] });
    let serverError = '';
    serverProcess.stderr.on('data', chunk => { serverError += chunk.toString(); });
    const deadline = Date.now() + 10000;
    while (!(await expectedServerAvailable())) {
      if (serverProcess.exitCode !== null || Date.now() > deadline) throw new Error(`Could not start QA server. ${serverError}`);
      await new Promise(resolve => setTimeout(resolve, 100));
    }
  }
  browser = await chromium.launch({ headless: true, args: ['--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 });
  page.on('pageerror', error => browserErrors.push(error.message));
  await page.goto(baseUrl.href, { waitUntil: 'load', timeout: 120000 });
  await page.waitForFunction(() => window.__verification?.ready || window.__verification?.error, null, { timeout: 120000 });
  const initialization = await page.evaluate(() => ({ error: window.__verification.error,
    counts: window.__verification.counts, presets: window.__verification.presets,
    styles: document.querySelector('#original').contentWindow.__extractionManifest.styles }));
  if (initialization.error) throw new Error(initialization.error);
  const results = [];
  for (const style of initialization.styles) {
    for (const preset of initialization.presets) {
      const measurement = await page.evaluate(({ style, camera }) => {
        const qa = window.__verification;
        qa.resetDoors({ render: false });
        qa.setState({ style, camera, display: 'both' });
        const inventory = qa.inventory();
        const helpers = qa.helpers();
        const capture = id => {
          const pane = document.querySelector(id).contentWindow.__source;
          // The render and canvas copy must be synchronous: preserveDrawingBuffer
          // is false and deferred WebGL canvas reads could otherwise be blank.
          pane.renderer.render(pane.scene, pane.cam);
          const source = pane.renderer.domElement;
          const canvas = document.createElement('canvas'); canvas.width = source.width; canvas.height = source.height;
          const ctx = canvas.getContext('2d', { willReadFrequently: true });
          ctx.drawImage(source, 0, 0);
          return { canvas, pixels: ctx.getImageData(0, 0, canvas.width, canvas.height).data,
            camera: { position: pane.cam.position.toArray(), quaternion: pane.cam.quaternion.toArray(),
              fov: pane.cam.fov, near: pane.cam.near, far: pane.cam.far, aspect: pane.cam.aspect },
            renderer: { exposure: pane.renderer.toneMappingExposure, tone_mapping: pane.renderer.toneMapping,
              output_encoding: pane.renderer.outputEncoding, pixel_ratio: pane.renderer.getPixelRatio(),
              shadow_map_type: pane.renderer.shadowMap.type } };
        };
        const left = capture('#original'), right = capture('#blender');
        if (left.canvas.width !== right.canvas.width || left.canvas.height !== right.canvas.height) {
          throw new Error('Comparison panes have different pixel dimensions.');
        }
        if (JSON.stringify(left.camera) !== JSON.stringify(right.camera) || JSON.stringify(left.renderer) !== JSON.stringify(right.renderer)) {
          throw new Error('Comparison cameras or renderer settings differ.');
        }
        const pixelCount = left.canvas.width * left.canvas.height;
        let absoluteSum = 0, squareSum = 0, maximum = 0, above1 = 0, above8 = 0, above32 = 0;
        let opaqueLeft = 0, opaqueRight = 0;
        for (let i = 0; i < left.pixels.length; i += 4) {
          let pixelMax = 0;
          for (let c = 0; c < 3; c++) {
            const difference = Math.abs(left.pixels[i + c] - right.pixels[i + c]);
            absoluteSum += difference; squareSum += difference * difference;
            maximum = Math.max(maximum, difference); pixelMax = Math.max(pixelMax, difference);
          }
          if (pixelMax > 1) above1++;
          if (pixelMax > 8) above8++;
          if (pixelMax > 32) above32++;
          if (left.pixels[i + 3] === 255) opaqueLeft++;
          if (right.pixels[i + 3] === 255) opaqueRight++;
        }
        if (opaqueLeft < pixelCount * 0.95 || opaqueRight < pixelCount * 0.95) {
          throw new Error('Unexpected transparent pixels in capture; check WebGL capture timing.');
        }
        const composite = document.createElement('canvas');
        composite.width = left.canvas.width * 2; composite.height = left.canvas.height + 58;
        const ctx = composite.getContext('2d');
        ctx.fillStyle = '#14191e'; ctx.fillRect(0, 0, composite.width, composite.height);
        ctx.fillStyle = '#edf1f4'; ctx.font = '600 17px system-ui';
        const label = document.querySelector('#style').selectedOptions[0].textContent + ' · ' +
          document.querySelector('#camera').selectedOptions[0].textContent;
        ctx.fillText(label, 12, 22); ctx.font = '14px system-ui';
        ctx.fillText('Original HTML · seeded baseline', 12, 46);
        ctx.fillText('Blender 5.3 · roundtrip geometry / PBR materials', left.canvas.width + 12, 46);
        ctx.drawImage(left.canvas, 0, 58); ctx.drawImage(right.canvas, left.canvas.width, 58);
        return {
          width: left.canvas.width, height: left.canvas.height, camera: left.camera, renderer: left.renderer,
          inventory, helpers, door_poses: qa.doors().map(door => ({ id: door.id, progress: door.progress })),
          pixels: { count: pixelCount, max_rgb_delta_255: maximum,
            mean_absolute_rgb_delta_255: absoluteSum / (pixelCount * 3),
            rmse_rgb_delta_255: Math.sqrt(squareSum / (pixelCount * 3)),
            fraction_pixels_max_delta_gt_1: above1 / pixelCount,
            fraction_pixels_max_delta_gt_8: above8 / pixelCount,
            fraction_pixels_max_delta_gt_32: above32 / pixelCount,
            opaque_fraction_original: opaqueLeft / pixelCount, opaque_fraction_blender: opaqueRight / pixelCount },
          png: composite.toDataURL('image/png'),
        };
      }, { style: style.index, camera: preset.id });
      const screenshotName = `${style.id}__${preset.id}.png`;
      await writeFile(path.join(screenshotDir, screenshotName), Buffer.from(measurement.png.split(',')[1], 'base64'));
      delete measurement.png;
      const investigation = measurement.pixels.fraction_pixels_max_delta_gt_8 > 0.05;
      results.push({ style_id: style.id, camera_id: preset.id, mode: preset.mode,
        screenshot: `screenshots/${screenshotName}`, investigate_visual_difference: investigation, ...measurement });
      console.log(`${style.id} / ${preset.id}: ${(100 * measurement.pixels.fraction_pixels_max_delta_gt_8).toFixed(3)}% pixels differ >8/255; inventory ${measurement.inventory.pass ? 'PASS' : 'FAIL'}; helpers ${measurement.helpers.pass ? 'PASS' : 'FAIL'}${investigation ? ' [investigate]' : ''}`);
    }
  }
  const manifest = JSON.parse(await readFile(path.join(repoRoot, 'build/extract/manifest.json'), 'utf8'));
  const inventoryFailures = results.filter(result => !result.inventory.pass).map(result => `${result.style_id}/${result.camera_id}`);
  const helperFailures = results.filter(result => !result.helpers.pass).map(result => ({ view: `${result.style_id}/${result.camera_id}`, errors: result.helpers.failures }));
  const flags = results.filter(result => result.investigate_visual_difference).map(result => `${result.style_id}/${result.camera_id}`);
  const report = {
    schema_version: 1,
    scope: 'Seeded original HTML versus Blender 5.3 roundtrip geometry and PBR materials with matched source lighting/cameras and restored unsupported bump/render metadata.',
    limitations: ['Not a native Blender lighting comparison.', 'Not phone performance validation.',
      'Seeded baseline is not an exact capture of random details from an earlier unseeded live instance.',
      'Pixel thresholds are diagnostic flags, not standalone fidelity acceptance criteria.'],
    source_sha256: manifest.source_sha256, seed: manifest.seed,
    roundtrip_glb_sha256: await sha256(path.join(output, 'roundtrip.glb')),
    browser_version: browser.version(), viewport: { width: 1440, height: 1000 }, device_scale_factor: 1,
    diagnostic_rule: 'Flag for investigation when more than 5% of pixels have any RGB channel difference greater than 8/255.',
    inventory: initialization.counts,
    summary: { comparisons: results.length, inventory_pass: inventoryFailures.length === 0,
      inventory_failures: inventoryFailures, helper_contract_pass: helperFailures.length === 0,
      helper_failures: helperFailures, comparisons_flagged_for_investigation: flags.length,
      flagged_views: flags, browser_errors: browserErrors,
      max_mean_absolute_rgb_delta_255: Math.max(...results.map(result => result.pixels.mean_absolute_rgb_delta_255)),
      max_fraction_pixels_delta_gt_8: Math.max(...results.map(result => result.pixels.fraction_pixels_max_delta_gt_8)) },
    results,
  };
  await writeFile(path.join(output, 'visual-report.json'), JSON.stringify(report, null, 2) + '\n');
  console.log(`Saved ${results.length} paired PNGs and build/verify/visual-report.json.`);
  if (inventoryFailures.length || helperFailures.length || browserErrors.length) process.exitCode = 1;
} finally {
  if (browser) await browser.close();
  if (serverProcess && serverProcess.exitCode === null) serverProcess.kill();
}
