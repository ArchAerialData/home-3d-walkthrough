/** Bounded natural-detail review of the built production viewer and seeded HTML.
 * Run only after the detail build is verified, staged, built and served locally.
 * node scripts/build/verify_detail_viewer.mjs [--url URL] [--reference-url URL]
 *   [--report build/verify/detail-browser-report.json] [--desktop-asset]
 * This is browser/asset evidence, not real-phone performance certification.
 */
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
import { expectedRuntimeMaterials, validateRuntimeMaterials } from './public_material_contract.mjs';
import { inspectGlb } from './extract_original.mjs';

const repo = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const options = { url: 'http://127.0.0.1:4175/', referenceUrl: 'http://127.0.0.1:4174/',
  report: 'build/verify/detail-browser-report.json', desktopAsset: false, galleryOnly: false };
const args = process.argv.slice(2);
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--desktop-asset') options.desktopAsset = true;
  else if (args[i] === '--gallery-only') options.galleryOnly = true;
  else if (['--url', '--reference-url', '--report'].includes(args[i]) && args[i + 1]) {
    const key = args[i] === '--reference-url' ? 'referenceUrl' : args[i].slice(2);
    options[key] = args[++i];
  } else throw new Error('Use --url URL, --reference-url URL, --report build/PATH, --desktop-asset, or --gallery-only.');
}
for (const name of ['url', 'referenceUrl']) {
  const url = new URL(options[name]);
  if (!['http:', 'https:'].includes(url.protocol) || !['127.0.0.1', 'localhost', '[::1]'].includes(url.hostname)) {
    throw new Error('This verifier operates only on the locally served project.');
  }
}
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const readJson = async name => JSON.parse(await readFile(path.join(repo, name), 'utf8'));
const output = path.resolve(repo, options.report);
assert.ok(output.startsWith(path.join(repo, 'build') + path.sep), 'Report must stay under build/.');
const screenshotDir = output.replace(/\.json$/, '') + '-screenshots';
await mkdir(screenshotDir, { recursive: true });
const galleryFilename = path.join(repo, 'build/verify/detail-review.html');
async function writeReviewGallery(evidence) {
  const escape = value => String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('"', '&quot;');
  const imagePath = record => path.relative(path.dirname(galleryFilename), path.resolve(repo, record.path)).replaceAll('\\', '/');
  const details = evidence.screenshots.filter(record => record.kind === 'detail');
  const pairs = details.map(detail => {
    const original = evidence.screenshots.find(record => record.kind === 'original' && record.context === detail.context
      && record.style === detail.style && record.view === detail.view);
    if (!original) return '';
    const title = `${detail.context} · ${detail.view.replaceAll('_', ' ')} · style ${detail.style}`;
    return `<section><h2>${escape(title)}</h2><p>${detail.viewport.width} × ${detail.viewport.height} · matched camera and projection</p><div class="pair">`
      + [original, detail].map(record => `<figure><figcaption>${record.kind === 'original' ? 'Original seeded HTML' : 'New detail build'}</figcaption><a href="${escape(imagePath(record))}"><img loading="lazy" src="${escape(imagePath(record))}" alt="${escape(title)} — ${escape(record.kind)}"></a></figure>`).join('')
      + '</div></section>';
  }).join('\n');
  const memory = evidence.metrics.texture_estimates.loaded_rgba8_mip_mib;
  const html = `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Natural detail — matched review</title>
<style>body{margin:0;background:#11181c;color:#e9eee9;font:15px/1.5 system-ui,sans-serif}main{max-width:1600px;margin:auto;padding:28px}h1{font-size:30px;margin:0 0 12px}h2{font-size:19px;margin:0}p{color:#b9c4bf;margin:6px 0 16px}section{padding:24px 0;border-top:1px solid #35423d}.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px}figure{margin:0}figcaption{font-weight:650;margin-bottom:8px}img{display:block;max-width:100%;height:auto;border-radius:10px}code{overflow-wrap:anywhere}a{color:#c9e3d3}@media(max-width:650px){main{padding:16px}.pair{grid-template-columns:1fr}}</style>
<main><h1>Natural detail — matched review</h1><p>${details.length} matched views. The original uses its original lighting; the new build uses the verified viewer lighting. Source geometry and camera placement match. Production controls remain visible.</p>
<p>Mobile asset: ${(evidence.metrics.delivery.mobile_glb_bytes / 1e6).toFixed(2)} MB (${Math.abs(evidence.metrics.delivery.change_percent).toFixed(1)}% ${evidence.metrics.delivery.change_percent < 0 ? 'smaller' : 'larger'} than prior). Imported material textures: ${memory?.toFixed(2)} MiB / 128 MiB ceiling, excluding environment, render targets, geometry and driver overhead. ${evidence.metrics.geometry.original_triangles.toLocaleString('en-US')} triangles; no added source geometry.</p>
<p>Browser checks: ${evidence.passed ? 'PASS' : 'pending or failed'} · <a href="${escape(path.basename(output))}">JSON evidence</a><br>Candidate: <code>${escape(evidence.blend_sha256)}</code><br>Mobile GLB: <code>${escape(evidence.asset_sha256)}</code></p>${pairs}</main></html>`;
  await writeFile(galleryFilename, html);
}
if (options.galleryOnly) {
  const evidence = await readJson(options.report);
  // The earlier estimate used a different basis and is not directly comparable.
  delete evidence.metrics.texture_estimates.previous_loaded_rgba8_mip_mib;
  await writeFile(output, JSON.stringify(evidence, null, 2) + '\n');
  await writeReviewGallery(evidence);
  console.log(path.relative(repo, galleryFilename));
  process.exit(0);
}
const [manifest, metadata, doors, build, delivery] = await Promise.all([
  readJson('build/extract/manifest.json'), readJson('web/public/assets/scene-meta.json'),
  readJson('build/verify/doors-report.json'), readJson('build/detail/build-report.json'),
  readJson('build/detail/delivery-report.json'),
]);
assert.equal(build.local_checks_passed, true, 'Detail build must pass before browser review.');
assert.equal(delivery.blend_sha256, build.candidate.sha256);
const candidateBytes = await readFile(path.resolve(repo, build.candidate.path));
assert.equal(sha(candidateBytes), build.candidate.sha256, 'Candidate changed after the detail build.');
const mobile = delivery.exports.find(item => item.tier === 'mobile');
assert.equal(metadata.assets.model.sha256, mobile.sha256, 'Staged viewer does not contain this detail export.');
const assetBytes = await readFile(path.join(repo, 'web/public/assets', metadata.assets.model.url));
assert.equal(sha(assetBytes), mobile.sha256);
assert.equal(assetBytes.length, mobile.bytes);
const materialExpected = expectedRuntimeMaterials(assetBytes);
const gltf = inspectGlb(assetBytes);
const rgba8Mips = image => image.width * image.height * 4 * 4 / 3;
const originalMobileBytes = 14667108;
const sourceMeshes = manifest.nodes.filter(node => node.type === 'Mesh');
const m = manifest.units.meters_per_foot;
assert.ok(m > 0 && m === metadata.units.meters_per_foot);
const expectedIds = sourceMeshes.map(node => node.source_id).sort();
const matrixDelta = (a, b) => Math.max(...a.map((v, i) => Math.abs(v - b[i])));
const sorted = items => [...items].sort();
function expectedVisible(style, mode) {
  return sourceMeshes.filter(node => node.visible !== false && (!node.style_id || node.style_id === manifest.styles[style].id)
    && (!node.wall_a_member || style === 0) && (mode !== 'orbit' || !node.roof_member)).map(node => node.source_id).sort();
}
function expectedColliders(style) {
  return manifest.runtime.colliders.flatMap((collider, index) => (!collider.group_id
    || collider.group_id === manifest.styles[style].root_id
    || collider.group_id === manifest.runtime.wall_a_id && style === 0) ? [index] : []);
}
function convertedBounds(bounds) {
  return { min: [bounds.min[2] * m, bounds.min[1] * m, -bounds.max[0] * m],
    max: [bounds.max[2] * m, bounds.max[1] * m, -bounds.min[0] * m] };
}
function convertedMatrix(values) {
  // Source local coordinates survived import/export; its root changes frame.
  const result = [...values];
  for (let column = 0; column < 4; column++) {
    result[column * 4] = m * values[column * 4 + 2];
    result[column * 4 + 1] = m * values[column * 4 + 1];
    result[column * 4 + 2] = -m * values[column * 4];
  }
  return result;
}
function boundsError(actual, expected) {
  return Math.max(...['min', 'max'].flatMap(key => expected[key].map((v, i) => Math.abs(v - actual[key][i]))));
}
const report = { schema_version: 1, passed: false, started_at: new Date().toISOString(),
  url: options.url, reference_url: options.referenceUrl, blend_sha256: build.candidate.sha256,
  source_sha256: manifest.source_sha256, seed: manifest.seed, asset_sha256: mobile.sha256,
  build_index_sha256: sha(await readFile(path.join(repo, 'web/dist/index.html'))),
  exports: [], tests: [], screenshots: [], browser_errors: [], errors: [], metrics: {},
  real_device_test: false, controls_regression_repeated: false,
  scope: 'Actual renderer membership, source transforms/bounds, exported door isolation/endpoints, native material and independent UV channels, matched original/detail views. Chromium emulation is not phone hardware or sustained FPS qualification.' };
report.metrics.delivery = { mobile_glb_bytes: mobile.bytes, previous_mobile_glb_bytes: originalMobileBytes,
  change_bytes: mobile.bytes - originalMobileBytes, change_percent: (mobile.bytes / originalMobileBytes - 1) * 100,
  scope: 'GLB only; excludes application code, separate HDR and HTTP/transport overhead.' };
report.metrics.geometry = { original_source_meshes: sourceMeshes.length, original_triangles: manifest.statistics.triangle_count,
  added_source_meshes: 0, added_triangles: 0, verified_by: 'source-state and full geometry tests below' };
report.metrics.texture_estimates = { glb_image_count: materialExpected.images.length, glb_texture_records: gltf.textures.length,
  image_records_rgba8_mips_mib: materialExpected.images.reduce((sum, image) => sum + rgba8Mips(image), 0) / 2 ** 20,
  texture_records_without_sharing_rgba8_mips_mib: gltf.textures.reduce((sum, texture) => sum + rgba8Mips(materialExpected.images[texture.source]), 0) / 2 ** 20,
  ceiling_mib: 128,
  scope: 'RGBA8 plus approximate complete mip chains (4/3), all styles resident. Image-record sum omits duplicate GPU allocations; texture-record sum intentionally overcounts shared Source uploads. Neither includes environment, shadows, render targets, geometry, decoded CPU images or driver overhead. Actual loaded-source allocation estimate is recorded from the explicit material audit when available.' };
const persist = () => writeFile(output, JSON.stringify(report, null, 2) + '\n');
async function test(name, action) {
  const started = performance.now();
  try {
    const details = await action(); report.tests.push({ name, pass: true, details, elapsed_ms: performance.now() - started });
    console.log(`${name}: PASS`); return details;
  } catch (error) {
    report.tests.push({ name, pass: false, error: error.message, elapsed_ms: performance.now() - started });
    console.error(`${name}: FAIL ${error.message}`); return null;
  } finally { await persist(); }
}
function recordErrors(page, context) {
  page.on('pageerror', error => report.browser_errors.push({ context, kind: 'pageerror', message: error.message }));
  page.on('console', message => { if (message.type() === 'error') report.browser_errors.push({ context, kind: 'console', message: message.text() }); });
  page.on('requestfailed', request => report.browser_errors.push({ context, kind: 'requestfailed', url: request.url(), message: request.failure()?.errorText }));
}
async function ready(page) {
  await page.waitForFunction(() => window.__viewer?.ready || window.__viewer?.error, null, { timeout: 120000 });
  const error = await page.evaluate(() => window.__viewer.error); assert.equal(error, null, error);
  await page.locator('#loading').waitFor({ state: 'hidden', timeout: 15000 });
  assert.equal(await page.locator('script[src*="/@vite/client"]').count(), 0, 'Use a frozen production build.');
}
const state = page => page.evaluate(() => window.__viewer.snapshot());
async function renderFrame(page) { await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))); }
function checkMembership(snapshot, style, mode) {
  assert.equal(snapshot.style, style); assert.equal(snapshot.mode, mode);
  assert.deepEqual(sorted(snapshot.visibleSourceIds), expectedVisible(style, mode));
  assert.deepEqual([...snapshot.activeColliders].sort((a, b) => a - b), expectedColliders(style));
  assert.equal(snapshot.visibility.pass, true); assert.equal(snapshot.batching.pass, true);
  assert.equal(snapshot.sourceGeometry.pass, true); assert.deepEqual(snapshot.visibleHelpers, []);
  assert.equal(snapshot.assetIntegrityVerified, true); assert.equal(snapshot.assets.model.sha256, mobile.sha256);
  assert.equal(snapshot.sourceMeshes, sourceMeshes.length);
  assert.equal(snapshot.sourceTriangles, manifest.statistics.triangle_count);
}
async function checkAllGeometry(page) {
  const observed = await page.evaluate(() => ({ transforms: __viewer.sourceTransforms(), bounds: __viewer.sourceBounds() }));
  assert.deepEqual(sorted(Object.keys(observed.transforms)), expectedIds);
  assert.deepEqual(sorted(Object.keys(observed.bounds)), expectedIds);
  let maxTransformError = 0, maxBoundsError = 0;
  for (const node of sourceMeshes) {
    maxTransformError = Math.max(maxTransformError, matrixDelta(convertedMatrix(node.matrix_world), observed.transforms[node.source_id]));
    maxBoundsError = Math.max(maxBoundsError, boundsError(observed.bounds[node.source_id], convertedBounds(node.bounds_world)));
  }
  assert.ok(maxTransformError <= 1e-4, `Source transform error ${maxTransformError}`);
  assert.ok(maxBoundsError <= 1e-4, `Source bounds error ${maxBoundsError}m`);
  return { source_meshes: sourceMeshes.length, max_transform_error: maxTransformError, max_bounds_error_m: maxBoundsError };
}
async function checkDoors(page) {
  const results = [];
  for (const door of doors.doors) {
    const measurement = await page.evaluate(door => {
      const q = window.__viewer, ids = door.components.map(c => c.source_id);
      q.setDoorProgress(door.id, 1); const before = q.sourceTransforms();
      q.setDoorProgress(door.id, 0); const closed = q.sourceBounds(ids), closedTransforms = q.sourceTransforms();
      q.setDoorProgress(door.id, .5); const middleTransforms = q.sourceTransforms();
      q.setDoorProgress(door.id, 1); const opened = q.sourceBounds(ids);
      return { before, closed, closedTransforms, middleTransforms, opened };
    }, door);
    const selected = new Set(door.components.map(c => c.source_id));
    let closedError = 0, openError = 0;
    for (const component of door.components) {
      const id = component.source_id;
      closedError = Math.max(closedError, boundsError(measurement.closed[id], convertedBounds(component.closed_bounds_html)));
      openError = Math.max(openError, boundsError(measurement.opened[id], convertedBounds(component.open_bounds_html)));
      assert.ok(matrixDelta(measurement.before[id], measurement.middleTransforms[id]) > 1e-4);
      assert.ok(matrixDelta(measurement.closedTransforms[id], measurement.middleTransforms[id]) > 1e-4);
    }
    assert.ok(Math.max(closedError, openError) <= (doors.tolerance_m || 1e-4));
    for (const id of expectedIds) if (!selected.has(id)) {
      assert.ok(matrixDelta(measurement.before[id], measurement.closedTransforms[id]) <= 1e-5, `${door.id} moved ${id}`);
      assert.ok(matrixDelta(measurement.before[id], measurement.middleTransforms[id]) <= 1e-5, `${door.id} midpoint moved ${id}`);
    }
    results.push({ id: door.id, closed_error_m: closedError, open_error_m: openError, unrelated_source_meshes_unchanged: true });
    console.log(`Door ${door.id}: endpoints and isolation PASS`);
  }
  assert.equal(results.length, 9);
  return results;
}
async function makeReference(context, name) {
  const page = await context.newPage(); recordErrors(page, `${name}:reference`);
  const url = new URL(options.referenceUrl); url.searchParams.set('display', 'original');
  url.searchParams.set('asset', 'baseline'); url.searchParams.set('view', 'living');
  await page.goto(url.href, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await page.waitForFunction(() => window.__verification?.ready || window.__verification?.error, null, { timeout: 120000 });
  const error = await page.evaluate(() => window.__verification.error); assert.equal(error, null, error);
  await page.addStyleTag({ content: 'header,footer,.pane h2{display:none!important}#views{height:100vh!important}.pane{height:100vh!important}#original{height:100vh!important;flex:none!important}' });
  const frameElement = await page.locator('#original').elementHandle();
  const frame = await frameElement.contentFrame();
  assert.ok(frame, 'Seeded original iframe missing.');
  await frame.waitForFunction(() => window.__source && window.__extractionManifest);
  const provenance = await frame.evaluate(() => ({ hash: __extractionManifest.source_sha256, seed: __extractionManifest.seed }));
  assert.equal(provenance.hash, manifest.source_sha256); assert.equal(provenance.seed, manifest.seed);
  return { page, frame };
}
async function capturePair(page, reference, preset, view, style) {
  await page.bringToFront();
  await page.evaluate(({ view, style }) => {
    __viewer.setStyle(style);
    if (view === 'orbit') { __viewer.setMode('orbit'); __viewer.reset(); }
    else if (!__viewer.setRoom(view)) throw new Error(`Cannot select ${view}`);
  }, { view, style });
  await renderFrame(page);
  const snapshot = await state(page);
  assert.equal(snapshot.mode, view === 'orbit' ? 'orbit' : 'walk');
  if (view !== 'orbit') { assert.equal(snapshot.navigation.roomId, view); assert.equal(snapshot.navigation.navigating, false); }
  const prefix = `${preset.name}-style${style}-${view}`;
  const production = path.join(screenshotDir, `${prefix}-detail.png`);
  await page.screenshot({ path: production, animations: 'disabled' });
  await reference.page.bringToFront();
  const matched = await reference.frame.evaluate(({ snapshot, width, height, m }) => {
    const s = window.__source, T = window.THREE;
    s.setStyle(snapshot.style); s.setMode(snapshot.mode === 'orbit' ? 'doll' : 'walk');
    const p = snapshot.camera.position;
    s.cam.position.set(-p[2] / m, p[1] / m, p[0] / m);
    s.cam.quaternion.copy(new T.Quaternion(0, -Math.SQRT1_2, 0, Math.SQRT1_2).multiply(new T.Quaternion().fromArray(snapshot.camera.quaternion)));
    s.cam.fov = snapshot.camera.fov; s.cam.near = snapshot.navigation.nearMeters / m;
    s.cam.far = snapshot.navigation.farMeters / m; s.cam.aspect = width / height;
    s.renderer.setPixelRatio(1); s.renderer.setSize(width, height);
    s.cam.updateProjectionMatrix(); s.cam.updateMatrixWorld(true); s.scene.updateMatrixWorld(true);
    s.renderer.render(s.scene, s.cam);
    return { eye_html: s.cam.position.toArray(), quaternion_html: s.cam.quaternion.toArray(), fov: s.cam.fov,
      pixels: [s.renderer.domElement.width, s.renderer.domElement.height] };
  }, { snapshot, ...preset.viewport, m });
  assert.deepEqual(matched.pixels, [preset.viewport.width, preset.viewport.height]);
  const original = path.join(screenshotDir, `${prefix}-original.png`);
  await reference.frame.locator('canvas').screenshot({ path: original, animations: 'disabled' });
  for (const [kind, filename] of [['detail', production], ['original', original]]) {
    report.screenshots.push({ path: path.relative(repo, filename).replaceAll('\\', '/'), sha256: sha(await readFile(filename)),
      kind, context: preset.name, asset_tier: 'mobile', style, mode: snapshot.mode, view,
      camera: snapshot.camera, matched_original_camera: matched, viewport: preset.viewport,
      note: kind === 'detail' ? 'Production UI remains visible over the matched scene.' : 'Seeded original lighting/materials; camera/projection matched to production, including orbit42deg.' });
  }
  return { view, style, camera: snapshot.camera, render: snapshot.render };
}

await persist();
const browser = await chromium.launch({ headless: true, args: ['--enable-unsafe-swiftshader'] });
try {
  for (const preset of [{ name: 'desktop', viewport: { width: 960, height: 720 }, hasTouch: false, isMobile: false },
    { name: 'phone', viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true }]) {
    const context = await browser.newContext({ viewport: preset.viewport, hasTouch: preset.hasTouch, isMobile: preset.isMobile,
      deviceScaleFactor: 1, reducedMotion: 'reduce' });
    const page = await context.newPage(); recordErrors(page, preset.name); page.setDefaultTimeout(20000);
    try {
      await page.goto(options.url, { waitUntil: 'domcontentloaded', timeout: 120000 }); await ready(page);
      await test(`${preset.name}:six-style-mode-states`, async () => {
        const states = await page.evaluate(() => {
          const states = []; for (let style = 0; style < 3; style++) for (const mode of ['walk', 'orbit']) {
            __viewer.setStyle(style); __viewer.setMode(mode); states.push(__viewer.snapshot());
          } __viewer.setStyle(0); __viewer.setMode('walk'); return states;
        });
        for (const snapshot of states) checkMembership(snapshot, snapshot.style, snapshot.mode);
        return states.map(s => ({ style: s.style, mode: s.mode, meshes: s.visibleSourceIds.length, colliders: s.activeColliders.length, batching: s.batching.pass }));
      });
      if (preset.name === 'desktop') {
        await test('all-source-mesh-transforms-and-bounds', () => checkAllGeometry(page));
        await test('nine-door-endpoints-midpoints-isolation', () => checkDoors(page));
        await test('native-material-UV-channel-alpha-contract', async () => {
          const audit = await page.evaluate(() => __viewer.materialAudit());
          const result = validateRuntimeMaterials(materialExpected, audit, metadata.materialFlags);
          assert.equal(result.pass, true, JSON.stringify(result.failures));
          const memory = audit.texture_memory;
          assert.ok(memory && Number.isFinite(memory.rgba8_mip_bytes) && memory.allocation_count > 0,
            'Loaded material texture allocation audit is required.');
          report.metrics.texture_estimates.loaded_source_allocations = memory.allocation_count;
          report.metrics.texture_estimates.loaded_rgba8_mip_bytes = memory.rgba8_mip_bytes;
          report.metrics.texture_estimates.loaded_rgba8_mip_mib = memory.rgba8_mip_bytes / 2 ** 20;
          report.metrics.texture_estimates.loaded_basis = memory.basis;
          assert.ok(memory.rgba8_mip_bytes <= 128 * 2 ** 20,
            `Imported material textures exceed 128 MiB: ${memory.rgba8_mip_bytes / 2 ** 20}`);
          return { ...result, texture_memory: memory };
        });
      }
      const reference = await makeReference(context, preset.name);
      const views = preset.name === 'desktop'
        ? [['living', 0], ['living', 1], ['living', 2], ['covered_porch', 0], ['uncovered_patio', 0], ['orbit', 0]]
        : [['living', 0], ['orbit', 0]];
      for (const [view, style] of views) {
        await test(`${preset.name}:matched-${view}-style${style}`, () => capturePair(page, reference, preset, view, style));
      }
      report.metrics[preset.name] = { production_asset_tier: 'mobile', viewport: preset.viewport,
        chromium_touch_emulation: preset.hasTouch, sustained_performance_measured: false };
    } finally { await context.close(); }
  }
  report.exports.push({ tier: 'mobile', sha256: mobile.sha256, passed: report.tests.every(t => t.pass) && report.browser_errors.length === 0,
    coverage: 'Actual production loader on desktop and emulated phone; membership, geometry, materials, doors, matched views.' });
  if (options.desktopAsset) {
    const desktop = delivery.exports.find(item => item.tier === 'desktop');
    const bytes = await readFile(path.resolve(repo, desktop.path)); assert.equal(sha(bytes), desktop.sha256);
    const expected = expectedRuntimeMaterials(bytes);
    const context = await browser.newContext({ viewport: { width: 960, height: 720 }, deviceScaleFactor: 1, reducedMotion: 'reduce' });
    const page = await context.newPage(); recordErrors(page, 'desktop-delivery-smoke');
    const override = structuredClone(metadata); override.assets.model = { url: 'detail-desktop-qa.glb', bytes: bytes.length, sha256: desktop.sha256 };
    await page.route('**/assets/scene-meta.json', route => route.fulfill({ contentType: 'application/json', body: JSON.stringify(override) }));
    await page.route('**/assets/detail-desktop-qa.glb', route => route.fulfill({ contentType: 'model/gltf-binary', body: bytes }));
    try {
      const result = await test('desktop-delivery-native-loader-smoke', async () => {
        await page.goto(options.url, { waitUntil: 'domcontentloaded', timeout: 120000 }); await ready(page);
        const snapshot = await state(page); assert.equal(snapshot.assets.model.sha256, desktop.sha256);
        const geometry = await checkAllGeometry(page), audit = await page.evaluate(() => __viewer.materialAudit());
        const materials = validateRuntimeMaterials(expected, audit, metadata.materialFlags);
        assert.equal(materials.pass, true, JSON.stringify(materials.failures)); return { geometry, materials };
      });
      report.exports.push({ tier: 'desktop', sha256: desktop.sha256, passed: Boolean(result),
        coverage: 'Same native production loader; test-only metadata/asset routing to exact desktop export. Public app continues serving mobile export.' });
    } finally { await context.close(); }
  }
} catch (error) { report.errors.push(error.stack || error.message); }
finally {
  await browser.close();
  // Reject accidental stale evidence if any candidate/staged binary changed mid-run.
  for (const [filename, expected] of [[build.candidate.path, build.candidate.sha256],
    [path.join('web/public/assets', metadata.assets.model.url), mobile.sha256], ['web/dist/index.html', report.build_index_sha256]]) {
    if (sha(await readFile(path.resolve(repo, filename))) !== expected) report.errors.push(`Artifact changed during QA: ${filename}`);
  }
  report.finished_at = new Date().toISOString();
  report.passed = report.tests.length >= 13 && report.screenshots.length === 16 && report.tests.every(t => t.pass) && report.exports.length > 0
    && report.exports.every(e => e.passed) && !report.browser_errors.length && !report.errors.length;
  await persist();
  await writeReviewGallery(report);
}
console.log(JSON.stringify({ passed: report.passed, report: path.relative(repo, output), tests: report.tests.length,
  screenshots: report.screenshots.length, exports: report.exports.map(e => ({ tier: e.tier, passed: e.passed })),
  failures: report.tests.filter(t => !t.pass), errors: report.errors, browser_errors: report.browser_errors }, null, 2));
if (!report.passed) process.exitCode = 1;
