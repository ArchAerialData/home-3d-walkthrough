/** Review PBR material tiers against the preserved scene without overwriting maps.
 * Requires the local verification server. Usage:
 * node scripts/build/verify_materials.mjs [--url http://127.0.0.1:4174/]
 *   [--tier mobile|master|both] [--inspect-only]
 * Full run captures 57 mobile views and 18 selected desktop views. master is a
 * compatibility query key for the 1K desktop export, not the 2K authoring master.
 * All outputs are generated under build/verify/. This is not a phone benchmark.
 */
import { createHash } from 'node:crypto';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
import { inspectGlb } from './extract_original.mjs';
import { inspectMaterialAsset } from './material_asset_contract.mjs';

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const options = { url: 'http://127.0.0.1:4174/', tier: 'both', inspectOnly: false };
const args = process.argv.slice(2);
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--inspect-only') { options.inspectOnly = true; continue; }
  if (!['--url', '--tier'].includes(args[i]) || !args[i + 1]) throw new Error('Expected --url URL, --tier mobile|master|both, or --inspect-only.');
  options[args[i] === '--url' ? 'url' : 'tier'] = args[++i];
}
if (!['mobile', 'master', 'both'].includes(options.tier)) throw new Error('Tier must be mobile, master or both.');
const baseUrl = new URL(options.url);
if (baseUrl.protocol !== 'http:' || !['127.0.0.1', 'localhost', '[::1]'].includes(baseUrl.hostname)) throw new Error('Use the local loopback verification server.');
const tiers = options.tier === 'both' ? ['mobile', 'master'] : [options.tier];
const assetPaths = { mobile: 'build/verify/materials-mobile.glb', master: 'build/verify/materials-desktop.glb' };
const output = path.join(repoRoot, 'build/verify');
const sourceManifest = JSON.parse(await readFile(path.join(repoRoot, 'build/extract/manifest.json'), 'utf8'));
const upgradePlan = JSON.parse(await readFile(path.join(repoRoot, 'build/materials/upgrade-plan.json'), 'utf8'));
if (upgradePlan.source_sha256 !== sourceManifest.source_sha256) throw new Error('Upgrade plan and extracted scene refer to different original HTML.');
const baselineGltf = inspectGlb(await readFile(path.join(repoRoot, 'build/verify/roundtrip.glb')));
const desktopCameras = new Set(['doll', 'exterior_front', 'living', 'kitchen', 'primary_bedroom', 'covered_porch']);
const mobileBudgetBytes = 128 * 1024 * 1024;


const assets = {};
for (const tier of tiers) assets[tier] = inspectMaterialAsset(await readFile(path.join(repoRoot, assetPaths[tier])), { upgradePlan, baselineGltf });
const browser = await chromium.launch({ headless: true, args: ['--enable-unsafe-swiftshader'] });
const tierReports = [];
try {
  for (const tier of tiers) {
    const browserErrors = [];
    const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 });
    page.on('pageerror', error => browserErrors.push(error.message));
    page.on('console', message => { if (message.type() === 'error') browserErrors.push(message.text()); });
    const url = new URL(baseUrl); url.searchParams.set('asset', tier); url.searchParams.set('display', 'both'); url.searchParams.set('lighting', 'source');
    await page.goto(url.href, { waitUntil: 'load', timeout: 120000 });
    await page.waitForFunction(() => window.__verification?.ready || window.__verification?.error, null, { timeout: 120000 });
    const initial = await page.evaluate(() => {
      const qa = window.__verification;
      if (qa.error) return { error: qa.error };
      qa.resetDoors({ render: false }); qa.setState({ style: 0, camera: 'doll', display: 'both' });
      return { asset: qa.asset, counts: qa.counts, presets: qa.presets, geometry: qa.geometry(), doors: qa.doors(), materials: qa.materialStatistics(), image_alpha: qa.imageAlpha() };
    });
    if (initial.error) throw new Error(initial.error);
    console.log(`${tier}: initial strict export ${assets[tier].export_contract.pass ? 'PASS' : 'FAIL'}, image alpha ${initial.image_alpha.pass ? 'PASS' : 'FAIL'} (${initial.image_alpha.checked_material_maps} source maps checked)`);
    if (initial.asset.id !== tier || initial.asset.restores_source_bump) throw new Error('Material review selected the wrong asset or enabled source bump restoration.');
    const upgradedInBrowser = initial.materials.materials.filter(material => material.material_upgrade_version === 1);
    const shaderFailures = upgradedInBrowser.filter(material => !material.slots.normalMap || !material.slots.roughnessMap || !material.slots.metalnessMap || material.slots.bumpMap).map(material => material.name);
    const results = [], perStyle = [];
    const selectedCameras = options.inspectOnly ? initial.presets.filter(preset => preset.id === 'doll') :
      tier === 'mobile' ? initial.presets : initial.presets.filter(preset => desktopCameras.has(preset.id) || preset.detail);
    const screenshotDirectory = path.join(output, 'material-review', tier);
    if (!options.inspectOnly) await mkdir(screenshotDirectory, { recursive: true });
    for (const style of sourceManifest.styles) {
      for (const preset of selectedCameras) {
        const measurement = await page.evaluate(({ style, camera, includeImage }) => {
          const qa = window.__verification; qa.resetDoors({ render: false }); qa.setState({ style, camera, display: 'both' });
          const capture = id => {
            const pane = document.querySelector(id).contentWindow.__source;
            pane.renderer.render(pane.scene, pane.cam);
            const source = pane.renderer.domElement, canvas = document.createElement('canvas');
            canvas.width = source.width; canvas.height = source.height;
            const ctx = canvas.getContext('2d', { willReadFrequently: true }); ctx.drawImage(source, 0, 0);
            return { canvas, pixels: ctx.getImageData(0, 0, canvas.width, canvas.height).data,
              camera: { position: pane.cam.position.toArray(), quaternion: pane.cam.quaternion.toArray(), fov: pane.cam.fov, aspect: pane.cam.aspect },
              exposure: pane.renderer.toneMappingExposure };
          };
          const original = capture('#original'), upgraded = capture('#blender');
          if (original.canvas.width !== upgraded.canvas.width || original.canvas.height !== upgraded.canvas.height ||
              JSON.stringify(original.camera) !== JSON.stringify(upgraded.camera) || original.exposure !== upgraded.exposure) throw new Error('Material comparison camera, pixel size or exposure differs.');
          let sum = 0, squared = 0, changed = 0, maximum = 0, opaque = 0;
          const n = original.canvas.width * original.canvas.height;
          for (let i = 0; i < original.pixels.length; i += 4) {
            let pixelMax = 0;
            for (let channel = 0; channel < 3; channel++) {
              const d = Math.abs(original.pixels[i + channel] - upgraded.pixels[i + channel]);
              sum += d; squared += d * d; pixelMax = Math.max(pixelMax, d); maximum = Math.max(maximum, d);
            }
            if (pixelMax > 8) changed++;
            if (original.pixels[i + 3] === 255 && upgraded.pixels[i + 3] === 255) opaque++;
          }
          if (opaque < n * 0.95) throw new Error('Blank/transparent comparison capture.');
          let png;
          if (includeImage) {
            const composite = document.createElement('canvas'); composite.width = original.canvas.width * 2; composite.height = original.canvas.height + 60;
            const ctx = composite.getContext('2d'); ctx.fillStyle = '#14191e'; ctx.fillRect(0, 0, composite.width, composite.height);
            ctx.fillStyle = '#edf1f4'; ctx.font = '600 17px system-ui';
            ctx.fillText(document.querySelector('#style').selectedOptions[0].textContent + ' · ' + document.querySelector('#camera').selectedOptions[0].textContent, 12, 22);
            ctx.font = '14px system-ui'; ctx.fillText('Original HTML · same layout / source lighting', 12, 46);
            ctx.fillText(qa.asset.label + ' · exported PBR maps', original.canvas.width + 12, 46);
            ctx.drawImage(original.canvas, 0, 60); ctx.drawImage(upgraded.canvas, original.canvas.width, 60); png = composite.toDataURL('image/png');
          }
          const statistics = qa.materialStatistics();
          delete statistics.materials;
          if (statistics.uv_adapter) delete statistics.uv_adapter.materials;
          return { inventory: qa.inventory(), helpers: qa.helpers(), material_statistics: statistics,
            width: original.canvas.width, height: original.canvas.height, camera: original.camera,
            pixels: { intentional_material_difference: true, max_rgb_delta_255: maximum,
              mean_absolute_rgb_delta_255: sum / (n * 3), rmse_rgb_delta_255: Math.sqrt(squared / (n * 3)),
              fraction_pixels_max_delta_gt_8: changed / n }, png };
        }, { style: style.index, camera: preset.id, includeImage: !options.inspectOnly });
        if (measurement.png) {
          const name = `${style.id}__${preset.id}.png`;
          await writeFile(path.join(screenshotDirectory, name), Buffer.from(measurement.png.split(',')[1], 'base64'));
          measurement.screenshot = `material-review/${tier}/${name}`;
        }
        delete measurement.png;
        results.push({ style_id: style.id, camera_id: preset.id, mode: preset.mode, ...measurement });
        console.log(`${tier} / ${style.id} / ${preset.id}: inventory ${measurement.inventory.pass ? 'PASS' : 'FAIL'}, helpers ${measurement.helpers.pass ? 'PASS' : 'FAIL'}, ${measurement.material_statistics.renderer.draw_calls} draw calls, ${(measurement.material_statistics.loaded.estimated_texture_instance_rgba8_bytes_with_mips / 1048576).toFixed(1)} MiB loaded texture estimate`);
      }
      const styleResults = results.filter(result => result.style_id === style.id);
      perStyle.push({ style_id: style.id,
        max_main_pass_draw_calls: Math.max(...styleResults.map(result => result.material_statistics.renderer.draw_calls)),
        max_main_pass_triangles: Math.max(...styleResults.map(result => result.material_statistics.renderer.triangles)),
        max_active_texture_estimate_bytes: Math.max(...styleResults.map(result => result.material_statistics.active.estimated_texture_instance_rgba8_bytes_with_mips)),
        max_active_texture_instances: Math.max(...styleResults.map(result => result.material_statistics.active.texture_instances)),
        dollhouse_renderer: styleResults.find(result => result.camera_id === 'doll')?.material_statistics.renderer || null,
        active_textures: styleResults[0].material_statistics.active,
        active_texture_scope: 'First selected camera (dollhouse); maximum over selected cameras is recorded separately.',
        loaded_textures: styleResults[0].material_statistics.loaded });
    }
    const finalMaterials = await page.evaluate(() => window.__verification.materialStatistics());
    const finalAssetHash = createHash('sha256').update(await readFile(path.join(repoRoot, assetPaths[tier]))).digest('hex');
    if (finalAssetHash !== assets[tier].sha256) throw new Error(`The ${tier} GLB changed during review; rerun against a stable export.`);
    const loadedEstimate = finalMaterials.loaded.estimated_texture_instance_rgba8_bytes_with_mips;
    const metadataPass = results.every(result => result.inventory.pass && result.helpers.pass) && initial.geometry.pass && initial.doors.length === 9;
    const mapPass = upgradedInBrowser.length > 0 && !shaderFailures.length && !assets[tier].missing_upgraded_pbr_maps.length && assets[tier].export_contract.pass && initial.image_alpha.pass;
    const adapterPass = finalMaterials.uv_adapter?.pass === true &&
      finalMaterials.uv_adapter.upgraded_materials === upgradedInBrowser.length &&
      finalMaterials.uv_adapter.compiled_materials > 0 &&
      (options.inspectOnly || finalMaterials.uv_adapter.compiled_materials === upgradedInBrowser.length) &&
      !finalMaterials.shader_errors.length && results.every(result => result.material_statistics.uv_adapter?.pass && !result.material_statistics.shader_errors.length);
    tierReports.push({ tier, description: tier === 'master' ? 'Desktop delivery; 1K microdetail maps, not full authoring masters.' : 'Mobile delivery candidate.',
      asset: assets[tier], source_inventory: initial.counts, geometry: initial.geometry,
      doors: initial.doors.map(({ id, clip_name, duration, progress }) => ({ id, clip_name, duration, progress })),
      materials: finalMaterials.materials, material_map_failures: shaderFailures,
      image_alpha: initial.image_alpha,
      uv_adapter: finalMaterials.uv_adapter, shader_errors: finalMaterials.shader_errors,
      gpu_budget: { estimate_kind: 'Distinct imported Texture instances, RGBA8 plus mip chain; conservative estimate, not measured VRAM.',
        loaded_estimated_bytes: loadedEstimate, target_bytes: tier === 'mobile' ? mobileBudgetBytes : null,
        target_met: tier === 'mobile' ? loadedEstimate <= mobileBudgetBytes : null,
        excludes: 'Geometry, shadows, render targets, decode buffers, runtime/browser overhead and duplicated reference textures in this QA tool.' },
      per_style: perStyle, results,
      summary: { contract_pass: metadataPass && mapPass && adapterPass && !browserErrors.length, comparisons: results.length,
        layout_comparisons: results.filter(result => !result.camera_id.startsWith('detail_')).length,
        material_closeups: results.filter(result => result.camera_id.startsWith('detail_')).length,
        source_and_helper_contract_pass: metadataPass, upgraded_material_map_contract_pass: mapPass,
        independent_uv_and_shader_contract_pass: adapterPass,
        browser_errors: browserErrors, real_phone_performance_verified: false } });
    await page.close();
  }
  const report = { schema_version: 1, review_kind: options.inspectOnly ? 'inspection_only' : 'matched_material_review',
    source_sha256: sourceManifest.source_sha256, seed: sourceManifest.seed, browser_version: browser.version(),
    scope: 'Original versus upgraded exported PBR materials using identical geometry, cameras and source lighting. Material pixel differences are intentional; source bump maps are never restored over upgrades.',
    limitations: ['Not a native Blender/Cycles lighting comparison.', 'No FPS, real-phone, memory-pressure or mobile-network performance claim.',
      'Local r128 QA adapter implements KHR detail transforms and shared image/sampler textures. It is not the production renderer selection.',
      'Texture memory figures are estimates; first-playable transfer budget requires the later split/optimized production asset build.',
      'Geometry check here covers source identity, world bounds and triangle counts; full geometry/UV fingerprint checks remain in the Blender stage.'],
    tiers: tierReports,
    summary: { contract_pass: tierReports.every(tier => tier.summary.contract_pass),
      total_comparisons: tierReports.reduce((sum, tier) => sum + tier.results.length, 0),
      mobile_texture_target_met: tierReports.find(tier => tier.tier === 'mobile')?.gpu_budget.target_met ?? null } };
  const reportName = options.inspectOnly ? 'material-inspection.json' : 'material-review.json';
  await writeFile(path.join(output, reportName), JSON.stringify(report, null, 2) + '\n');
  console.log(`Saved build/verify/${reportName}.`);
  if (!report.summary.contract_pass) process.exitCode = 1;
} finally { await browser.close(); }
