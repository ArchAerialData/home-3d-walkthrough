/** Bounded botanical geometry review of production and the seeded original.
 * Run only after the botanical build is verified, staged, built and served locally.
 * node scripts/build/verify_botanical_viewer.mjs [--url URL] [--reference-url URL]
 *   [--report build/verify/botanical-browser-report.json] [--gallery-only]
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
import { createBotanicalOverrides } from './prepare_web_assets.mjs';
import { parseGlb } from './optimize_detail_delivery.mjs';

const repo = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const options = { url: 'http://127.0.0.1:4175/?qa=1', referenceUrl: 'http://127.0.0.1:4174/',
  report: 'build/verify/botanical-browser-report.json', desktopAsset: false, galleryOnly: false };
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
const galleryFilename = path.join(repo, 'build/verify/botanical-review.html');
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
      + [original, detail].map(record => `<figure><figcaption>${record.kind === 'original' ? 'Original seeded HTML' : 'Botanical geometry build'}</figcaption><a href="${escape(imagePath(record))}"><img loading="lazy" src="${escape(imagePath(record))}" alt="${escape(title)} — ${escape(record.kind)}"></a></figure>`).join('')
      + '</div></section>';
  }).join('\n');
  const memory = evidence.metrics.texture_estimates.loaded_rgba8_mip_mib;
  const transfer=evidence.metrics.cold_transfer;
  const coldSummary=transfer?`<p>Cold local preview: ${(transfer.encoded_body_bytes/1e6).toFixed(3)} MB encoded bodies, ${(transfer.transfer_bytes/1e6).toFixed(3)} MB response transfer against a 15 MB target. Fresh anonymous Chromium context before reference loading; page Performance entries only. Public-CDN compression and real-phone network behavior are not measured here.</p>`:'';
  const renderRows=(evidence.metrics.render_samples||[]).map(row=>`<tr><td>${escape(row.context)} · ${escape(row.view)}</td><td>${row.main.calls}</td><td>${row.main.triangles.toLocaleString('en-US')}</td><td>${row.other_passes.fullscreen_calls}</td><td>${row.batching.active_style_batches} / ${row.batching.resident_batches}</td></tr>`).join('');
  const html = `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Botanical geometry — matched review</title>
<style>body{margin:0;background:#11181c;color:#e9eee9;font:15px/1.5 system-ui,sans-serif}main{max-width:1600px;margin:auto;padding:28px}h1{font-size:30px;margin:0 0 12px}h2{font-size:19px;margin:0}p{color:#b9c4bf;margin:6px 0 16px}section{padding:24px 0;border-top:1px solid #35423d}.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px}figure{margin:0}figcaption{font-weight:650;margin-bottom:8px}img{display:block;max-width:100%;height:auto;border-radius:10px}code{overflow-wrap:anywhere}a{color:#c9e3d3}table{border-collapse:collapse;margin:18px 0}th,td{text-align:left;padding:8px 15px;border-bottom:1px solid #35423d}@media(max-width:650px){main{padding:16px}.pair{grid-template-columns:1fr}th,td{padding:5px}}</style>
<main><h1>Botanical geometry — matched review</h1><p>${details.length} matched views. All original source transforms and 1,690 untouched meshes remain exact within tolerance. The 86 foliage objects and ten existing trunks have explicitly validated replacement/branch geometry. Cameras match; the original retains its lighting and the new build uses the verified viewer lighting.</p>
<p>Mobile asset: ${(evidence.metrics.delivery.mobile_glb_bytes / 1e6).toFixed(2)} MB (${Math.abs(evidence.metrics.delivery.change_percent).toFixed(1)}% ${evidence.metrics.delivery.change_percent < 0 ? 'smaller' : 'larger'} than prior). Imported material textures: ${memory?.toFixed(2)} MiB / 128 MiB ceiling, excluding environment, render targets, geometry and driver overhead. ${evidence.metrics.geometry.actual_triangles.toLocaleString('en-US')} actual triangles; original count ${evidence.metrics.geometry.original_triangles.toLocaleString('en-US')}.</p>
<p>Browser checks: ${evidence.passed ? 'PASS' : 'pending or failed'} · <a href="${escape(path.basename(output))}">JSON evidence</a><br>Candidate: <code>${escape(evidence.blend_sha256)}</code><br>Mobile GLB: <code>${escape(evidence.asset_sha256)}</code></p>
${coldSummary}<table><thead><tr><th>Sample</th><th>Main calls</th><th>Main triangles</th><th>Fullscreen calls</th><th>Active / resident batches</th></tr></thead><tbody>${renderRows}</tbody></table><p>Single-frame render work at pixel ratio 1, with all layouts loaded. Batch visibility is before frustum culling. These are Chromium/emulated-phone counters, not FPS, GPU timing or real-phone performance.</p>${pairs}</main></html>`;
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
const [manifest, metadata, doors, build, delivery, saved] = await Promise.all([
  readJson('build/extract/manifest.json'), readJson('web/public/assets/scene-meta.json'),
  readJson('build/verify/doors-report.json'), readJson('build/botanical/build-report.json'),
  readJson('build/botanical/delivery-report.json'), readJson('build/verify/botanical-saved-report.json'),
]);
assert.equal(build.local_checks_passed, true, 'Botanical build must pass before browser review.');
assert.equal(delivery.blend_sha256, build.candidate.sha256);
const candidateBytes = await readFile(path.resolve(repo, build.candidate.path));
assert.equal(sha(candidateBytes), build.candidate.sha256, 'Candidate changed after the botanical build.');
const mobile = delivery.exports.find(item => item.tier === 'mobile');
assert.equal(metadata.assets.model.sha256, mobile.sha256, 'Staged viewer does not contain this botanical export.');
const assetBytes = await readFile(path.join(repo, 'web/public/assets', metadata.assets.model.url));
assert.equal(sha(assetBytes), mobile.sha256);
assert.equal(assetBytes.length, mobile.bytes);
const materialExpected = expectedRuntimeMaterials(assetBytes);
const gltf = inspectGlb(assetBytes);
const overrides = createBotanicalOverrides(manifest, parseGlb(assetBytes), saved);
assert.deepEqual(metadata.botanicalOverrides, overrides);
assert.equal(metadata.botanical.blend_sha256, build.candidate.sha256);
assert.equal(metadata.botanical.saved_report_sha256, sha(await readFile(path.join(repo, 'build/verify/botanical-saved-report.json'))));
const rgba8Mips = image => image.width * image.height * 4 * 4 / 3;
const originalMobileBytes = 11600180;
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
function inspectionPose(view,style,viewport){
  let eye,target,fov=48;
  if(view==='tree-whole'){eye=[-45,13,30];target=[-13,12,10];fov=52;}
  else if(view==='tree-leaves'){eye=[-30,17,10];target=[-20,17,9];fov=45;}
  else{
    const start=[540,1081,1558][style],items=sourceMeshes.filter(n=>{const id=Number(n.source_id.split('.').at(-1));return id>=start&&id<=start+10;});
    assert.equal(items.length,11);
    const b={min:[0,1,2].map(axis=>Math.min(...items.map(n=>n.bounds_world.min[axis]))),max:[0,1,2].map(axis=>Math.max(...items.map(n=>n.bounds_world.max[axis])))};
    const center=b.min.map((v,i)=>(v+b.max[i])/2),height=b.max[1]-b.min[1],direction=style===1?-1:1;
    target=[center[0],view==='plant-leaves'?b.min[1]+height*.76:center[1],center[2]];
    const width=((b.max[0]-b.min[0])+(b.max[2]-b.min[2]))/Math.SQRT2,aspect=viewport.width/viewport.height;
    const fitDistance=Math.max(height,width/aspect)/(2*Math.tan(fov*Math.PI/360))*1.22/Math.SQRT2;
    const distance=view==='plant-leaves'?2.8:fitDistance;
    eye=[target[0]+distance,target[1]+.35,target[2]+direction*distance];
  }
  const convert=([x,y,z])=>[z*m,y*m,-x*m];
  return{position:convert(eye),target:convert(target),fov};
}
const report = { schema_version: 1, passed: false, started_at: new Date().toISOString(),
  url: options.url, reference_url: options.referenceUrl, blend_sha256: build.candidate.sha256,
  source_sha256: manifest.source_sha256, seed: manifest.seed, asset_sha256: mobile.sha256,
  build_index_sha256: sha(await readFile(path.join(repo, 'web/dist/index.html'))),
  exports: [], tests: [], screenshots: [], browser_errors: [], errors: [], metrics: {},
  real_device_test: false, controls_regression_repeated: false,
  scope: 'Actual renderer membership, unchanged source transforms and 1690 untouched bounds, 96 declared botanical bounds/counts, door endpoints/isolation, materials and UV channels, matched tree/plant views. Chromium emulation is not phone hardware or sustained FPS qualification.' };
report.metrics.delivery = { mobile_glb_bytes: mobile.bytes, previous_mobile_glb_bytes: originalMobileBytes,
  change_bytes: mobile.bytes - originalMobileBytes, change_percent: (mobile.bytes / originalMobileBytes - 1) * 100,
  scope: 'GLB only; excludes application code, separate HDR and HTTP/transport overhead.' };
report.metrics.geometry = { original_source_meshes: sourceMeshes.length, original_triangles: manifest.statistics.triangle_count,
  actual_triangles: metadata.expected.triangles, botanical_meshes: Object.keys(overrides).length, untouched_meshes: sourceMeshes.length - Object.keys(overrides).length,
  added_source_meshes: 0, added_triangles: metadata.expected.triangles-manifest.statistics.triangle_count, verified_by: 'source-state and explicit botanical/untouched geometry tests below' };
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
function recordRenderSample(snapshot,preset,view){
  const render=snapshot.render;
  for(const name of['calls','triangles','fullscreenCalls'])assert.ok(Number.isFinite(render[name])&&render[name]>=0,`Missing renderer counter ${name}`);
  assert.ok(render.calls>0&&render.triangles>0);
  const visible=new Set(snapshot.visibleSourceIds),active=snapshot.batching.records.filter(batch=>batch.source_ids.some(id=>visible.has(id)));
  const row={context:preset.name,view,style:snapshot.style,mode:snapshot.mode,viewport:preset.viewport,pixel_ratio:render.pixelRatio,
    main:{calls:render.calls,triangles:render.triangles,points:render.points,lines:render.lines},
    other_passes:{fullscreen_calls:render.fullscreenCalls,fullscreen_quad_triangles:render.fullscreenCalls*2,
      basis:'Fullscreen call count is reported by the executed post-render path; triangle count uses its two-triangle quad. Separate shadow-pass counters are not exposed.'},
    batching:{resident_batches:snapshot.batching.batches,active_style_batches:active.length,
      batched_source_meshes_all_styles:snapshot.batching.source_ids_checked,active_batched_source_meshes:active.reduce((sum,batch)=>sum+batch.source_ids.length,0),
      active_draw_savings_before_culling:active.reduce((sum,batch)=>sum+batch.source_ids.length-1,0)},
    visible_source_meshes:snapshot.visibleSourceIds.length,visible_source_triangles:snapshot.visibleTriangles,
    post_enabled:snapshot.post.enabled,post_target_bytes:snapshot.post.targetBytes,
    scope:'Single settled scene-render sample using actual renderer.info counters. Includes shadow draws only if updated in that sample. Post passes are separate; batch visibility precedes frustum culling. No FPS or real-device performance claim.'};
  (report.metrics.render_samples??=[]).push(row);return row;
}
async function recordColdTransfer(page){
  await page.waitForLoadState('networkidle',{timeout:15000});
  const observed=await page.evaluate(()=>{
    const pick=entry=>({url:entry.name,initiator_type:entry.entryType==='navigation'?'document':entry.initiatorType,
      encoded_body_bytes:entry.encodedBodySize,decoded_body_bytes:entry.decodedBodySize,transfer_bytes:entry.transferSize,
      duration_ms:entry.duration});
    return{document:pick(performance.getEntriesByType('navigation')[0]),
      resources:performance.getEntriesByType('resource').filter(entry=>/^https?:/.test(entry.name)).map(pick)};
  });
  for(const suffix of['/assets/scene-meta.json','/assets/'+metadata.assets.model.url,'/assets/'+metadata.assets.environment.url])
    assert.ok(observed.resources.some(entry=>new URL(entry.url).pathname.endsWith(suffix)),`Missing cold-transfer resource ${suffix}`);
  const all=[observed.document,...observed.resources],sum=key=>all.reduce((total,entry)=>total+entry[key],0);
  report.metrics.cold_transfer={context:'desktop',fresh_anonymous_context:true,captured_before_reference_viewer:true,
    encoded_body_bytes:sum('encoded_body_bytes'),decoded_body_bytes:sum('decoded_body_bytes'),transfer_bytes:sum('transfer_bytes'),
    target_bytes:15000000,encoded_body_within_target:sum('encoded_body_bytes')<=15000000,transfer_within_target:sum('transfer_bytes')<=15000000,
    zero_transfer_http_resources:observed.resources.filter(entry=>entry.transfer_bytes===0).length,...observed,
    scope:'Fresh local production-preview Chromium context after network idle, before any comparison page. Navigation + HTTP resource Performance entries only; transferSize includes response headers, encodedBodySize reflects observed response compression. Excludes request/TLS/protocol overhead and resources absent from page Performance entries (for example worker-internal fetches). Not a public-CDN or real-phone network measurement.'};
}
function checkMembership(snapshot, style, mode) {
  assert.equal(snapshot.style, style); assert.equal(snapshot.mode, mode);
  assert.deepEqual(sorted(snapshot.visibleSourceIds), expectedVisible(style, mode));
  assert.deepEqual([...snapshot.activeColliders].sort((a, b) => a - b), expectedColliders(style));
  assert.equal(snapshot.visibility.pass, true); assert.equal(snapshot.batching.pass, true);
  assert.equal(snapshot.sourceGeometry.pass, true); assert.deepEqual(snapshot.visibleHelpers, []);
  assert.equal(snapshot.assetIntegrityVerified, true); assert.equal(snapshot.assets.model.sha256, mobile.sha256);
  assert.equal(snapshot.sourceMeshes, sourceMeshes.length);
  assert.equal(snapshot.sourceTriangles, metadata.expected.triangles);
  assert.equal(snapshot.originalSourceTriangles, manifest.statistics.triangle_count);
  assert.equal(snapshot.botanicalMeshes, 96);
  assert.equal(snapshot.sourceGeometry.untouched_meshes, 1690);
  assert.equal(snapshot.botanicalGeometry.length, 96);
  assert.deepEqual(snapshot.botanicalGeometry.map(n=>n.id).sort(),Object.keys(overrides).sort());
  for(const node of snapshot.botanicalGeometry){
    assert.equal(node.triangles,overrides[node.id].triangles);assert.equal(node.normalAttribute,true);
    assert.equal(node.materialId,node.kind==='trunk'?'mat.source.000029':'mat.botanical.shared');
    if(node.kind!=='trunk')assert.equal(node.uvAttribute,true);
  }
}
async function checkAllGeometry(page) {
  const observed = await page.evaluate(() => ({ transforms: __viewer.sourceTransforms(), bounds: __viewer.sourceBounds() }));
  assert.deepEqual(sorted(Object.keys(observed.transforms)), expectedIds);
  assert.deepEqual(sorted(Object.keys(observed.bounds)), expectedIds);
  let maxTransformError = 0, maxBoundsError = 0, maxUntouchedBoundsError = 0;
  for (const node of sourceMeshes) {
    maxTransformError = Math.max(maxTransformError, matrixDelta(convertedMatrix(node.matrix_world), observed.transforms[node.source_id]));
    const error=boundsError(observed.bounds[node.source_id],overrides[node.source_id]?.bounds||convertedBounds(node.bounds_world));
    maxBoundsError=Math.max(maxBoundsError,error);if(!overrides[node.source_id])maxUntouchedBoundsError=Math.max(maxUntouchedBoundsError,error);
  }
  assert.ok(maxTransformError <= 1e-4, `Source transform error ${maxTransformError}`);
  assert.ok(maxBoundsError <= 1e-4, `Source bounds error ${maxBoundsError}m`);
  return { source_meshes: sourceMeshes.length, untouched_meshes:1690, botanical_meshes:96, max_transform_error: maxTransformError, max_bounds_error_m: maxBoundsError,max_untouched_bounds_error_m:maxUntouchedBoundsError };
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
  const pose=inspectionPose(view,style,preset.viewport);
  const before=await page.evaluate(({style,pose})=>{
    __viewer.clearInspectionCamera();__viewer.setStyle(style);__viewer.setMode('walk');
    const before=__viewer.snapshot();__viewer.setInspectionCamera(pose);return before;
  },{style,pose});
  await renderFrame(page);
  const snapshot = await state(page);
  assert.equal(snapshot.mode,'walk');assert.equal(snapshot.inspection,true);
  assert.ok(matrixDelta(snapshot.camera.position,pose.position)<1e-8);assert.equal(snapshot.camera.fov,pose.fov);
  if(view==='tree-leaves')recordRenderSample(snapshot,preset,view);
  const prefix = `${preset.name}-style${style}-${view}`;
  const production = path.join(screenshotDir, `${prefix}-botanical.png`);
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
      note: kind === 'detail' ? 'Production UI remains visible; a guarded local QA camera provides the closeup.' : 'Seeded original lighting/materials; camera and projection exactly matched to the botanical closeup.' });
  }
  await page.bringToFront();
  const restored=await page.evaluate(()=>{__viewer.clearInspectionCamera();return __viewer.snapshot();});
  assert.equal(restored.inspection,false);assert.deepEqual(restored.camera,before.camera);
  await renderFrame(page);const resumed=await state(page);assert.equal(resumed.inspection,false);
  assert.ok(matrixDelta(resumed.camera.position,before.camera.position)<1e-8,'Controls did not resume at the restored pose.');
  return { view, style, camera: snapshot.camera, render: snapshot.render,inspection_restored:true };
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
        if(preset.name==='desktop')await recordColdTransfer(page);
        await page.evaluate(()=>{__viewer.setStyle(0);__viewer.setRoom('living');});
        await renderFrame(page);recordRenderSample(await state(page),preset,'ready-living');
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
        ? [['tree-whole',0],['tree-leaves',0],['plant-whole',0],['plant-leaves',0],['plant-whole',1],['plant-whole',2]]
        : [['tree-leaves',0],['plant-whole',0]];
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
    && report.exports.every(e => e.passed) && !report.browser_errors.length && !report.errors.length
    && report.metrics.render_samples?.length===4 && !!report.metrics.cold_transfer;
  await persist();
  await writeReviewGallery(report);
}
console.log(JSON.stringify({ passed: report.passed, report: path.relative(repo, output), tests: report.tests.length,
  screenshots: report.screenshots.length, exports: report.exports.map(e => ({ tier: e.tier, passed: e.passed })),
  failures: report.tests.filter(t => !t.pass), errors: report.errors, browser_errors: report.browser_errors }, null, 2));
if (!report.passed) process.exitCode = 1;
