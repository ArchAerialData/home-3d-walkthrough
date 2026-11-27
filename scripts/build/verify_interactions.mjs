/** Validate exported helper metadata and independent door animation endpoints.
 * Requires the local comparison server (npm run verify:serve).
 * Usage: node scripts/build/verify_interactions.mjs
 *   [--url http://127.0.0.1:4174/] [--doors-report build/verify/doors-report.json]
 * Writes build/verify/interaction-report.json. No production assets are changed.
 */
import { createHash } from 'node:crypto';
import { createReadStream } from 'node:fs';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const args = process.argv.slice(2);
const options = { url: 'http://127.0.0.1:4174/', report: 'build/verify/doors-report.json' };
for (let i = 0; i < args.length; i += 2) {
  if (!args[i + 1] || !['--url', '--doors-report'].includes(args[i])) throw new Error('Expected --url URL or --doors-report PATH.');
  options[args[i] === '--url' ? 'url' : 'report'] = args[i + 1];
}
const url = new URL(options.url);
if (url.protocol !== 'http:' || !['127.0.0.1', 'localhost', '[::1]'].includes(url.hostname)) throw new Error('Use the local loopback verification server.');
const expectedReport = JSON.parse(await readFile(path.resolve(repoRoot, options.report), 'utf8'));
if (!Array.isArray(expectedReport.doors) || expectedReport.doors.length !== 9) throw new Error('Expected door report must contain exactly nine entries in doors[].');
const output = path.join(repoRoot, 'build/verify');
await mkdir(output, { recursive: true });
const browserErrors = [];
const browser = await chromium.launch({ headless: true, args: ['--enable-unsafe-swiftshader'] });
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 });
  page.on('pageerror', error => browserErrors.push(error.message));
  page.on('console', message => { if (message.type() === 'error') browserErrors.push(message.text()); });
  await page.goto(url.href, { waitUntil: 'load', timeout: 120000 });
  await page.waitForFunction(() => window.__verification?.ready || window.__verification?.error, null, { timeout: 120000 });
  const initial = await page.evaluate(() => ({ error: window.__verification.error, doors: window.__verification.doors?.(),
    asset: window.__verification.asset, source_sha256: window.__verification.sourceSha256 }));
  if (initial.error) throw new Error(initial.error);
  if (initial.doors.length !== 9) throw new Error(`Expected nine exported door rigs/clips, found ${initial.doors.length}.`);
  const results = [];
  for (const expected of expectedReport.doors) {
    const result = await page.evaluate(({ expected, toleranceM }) => {
      const qa = window.__verification;
      qa.resetDoors({ render: false }); qa.setState({ style: 0, camera: 'doll', display: 'both' });
      const rig = qa.doors().find(door => door.id === expected.id);
      const failures = [];
      if (!rig) return { id: expected.id, pass: false, failures: ['Door missing from exported GLB.'] };
      if (rig.clip_name !== expected.clip_name) failures.push('Clip name differs from contract.');
      if (Math.abs(rig.duration - 1) > 1e-6) failures.push('Door clip duration is not one second.');
      if (Math.abs(rig.open_deg - expected.open_deg) > 1e-6) failures.push('Signed opening angle differs from contract.');
      const ids = expected.components.map(component => component.source_id);
      if (JSON.stringify([...rig.source_component_ids].sort()) !== JSON.stringify([...ids].sort())) failures.push('Door source component IDs differ from contract.');
      const componentIds = new Set(ids), before = qa.sourceTransforms();
      const compareUnrelated = matrices => {
        let max = 0; const moved = [];
        for (const [id, baseline] of Object.entries(before)) {
          if (componentIds.has(id)) continue;
          const current = matrices[id];
          const delta = current ? Math.max(...baseline.map((value, i) => Math.abs(value - current[i]))) : Infinity;
          max = Math.max(max, delta);
          if (delta > 1e-7) moved.push(id);
        }
        return { max_matrix_delta: max, moved_source_ids: moved };
      };
      const measureBounds = (actual, field) => expected.components.map(component => {
        const measured = actual[component.source_id], reference = component[field];
        const error = measured && reference ? Math.max(...['min', 'max'].flatMap(key =>
          reference[key].map((value, i) => Math.abs(value - measured[key][i]) * qa.metersPerFoot))) : Infinity;
        return { source_id: component.source_id, max_bounds_error_m: error, actual_bounds_html: measured || null,
          expected_bounds_html: reference || null, pass: error <= toleranceM };
      });
      qa.setDoorProgress(expected.id, 0, { render: false });
      const closedMatrices = qa.sourceTransforms(), closedIsolation = compareUnrelated(closedMatrices);
      const closed = measureBounds(qa.sourceBounds(ids), 'closed_bounds_html');
      qa.setDoorProgress(expected.id, 0.5, { render: false });
      const midpoint = qa.sourceTransforms(), midpointIsolation = compareUnrelated(midpoint);
      const midpointMoves = ids.every(id => midpoint[id] && before[id] && closedMatrices[id] &&
        Math.max(...midpoint[id].map((value, i) => Math.abs(value - before[id][i]))) > 1e-4 &&
        Math.max(...midpoint[id].map((value, i) => Math.abs(value - closedMatrices[id][i]))) > 1e-4);
      qa.setDoorProgress(expected.id, 1, { render: false });
      const openMatrices = qa.sourceTransforms(), openIsolation = compareUnrelated(openMatrices);
      const opened = measureBounds(qa.sourceBounds(ids), 'open_bounds_html');
      const motionObserved = ids.every(id => before[id] && closedMatrices[id] &&
        Math.max(...before[id].map((value, i) => Math.abs(value - closedMatrices[id][i]))) > 1e-4);
      if (!motionObserved) failures.push('A selected door component did not move at its closed endpoint.');
      if (!midpointMoves) failures.push('Door animation midpoint is not distinct from both endpoints.');
      if ([closedIsolation, midpointIsolation, openIsolation].some(check => check.moved_source_ids.length)) failures.push('Door animation moved unrelated source objects.');
      if (closed.some(check => !check.pass)) failures.push('Closed endpoint bounds differ from expected source-derived pose.');
      if (opened.some(check => !check.pass)) failures.push('Open endpoint does not return to the original source pose.');
      return { id: expected.id, clip_name: rig.clip_name, pass: failures.length === 0, failures, duration: rig.duration,
        open_deg: rig.open_deg, source_component_ids: ids, tracks: rig.tracks,
        motion_observed: motionObserved, midpoint_distinct: midpointMoves, closed, opened,
        unrelated_object_checks: { closed: closedIsolation, midpoint: midpointIsolation, reopened: openIsolation } };
    }, { expected, toleranceM: expectedReport.tolerance_m || 1e-4 });
    results.push(result);
    console.log(`${result.id}: ${result.pass ? 'PASS' : 'FAIL'}${result.failures.length ? ' ' + result.failures.join(' ') : ''}`);
  }
  const styleHelpers = [];
  for (let style = 0; style < 3; style++) {
    styleHelpers.push(await page.evaluate(style => {
      const qa = window.__verification; qa.resetDoors({ render: false }); qa.setState({ style, camera: 'doll', display: 'both' });
      return { style_index: style, ...qa.helpers() };
    }, style));
  }
  // Exercise the actual UI and its requestAnimationFrame playback once in each
  // direction as well as evaluating every exported clip's endpoints above.
  const first = expectedReport.doors[0].id;
  let uiPlaybackPass = false, uiPlaybackError = null, uiPlaybackState = null;
  const uiBegan = performance.now();
  try {
    await page.selectOption('#door', first);
    await page.getByRole('button', { name: 'Close selected door', exact: true }).click();
    await page.waitForFunction(id => window.__verification.doors().find(door => door.id === id).progress === 0, first, { timeout: 30000 });
    await page.getByRole('button', { name: 'Open selected door', exact: true }).click();
    await page.waitForFunction(id => window.__verification.doors().find(door => door.id === id).progress === 1, first, { timeout: 30000 });
    await page.getByRole('button', { name: 'Restore original door poses', exact: true }).click();
    uiPlaybackPass = true;
  } catch (error) {
    uiPlaybackError = error.message;
    uiPlaybackState = await page.evaluate(id => ({ door: window.__verification.doors().find(door => door.id === id),
      note: document.querySelector('#door-note').textContent, button: document.querySelector('#toggle-door').textContent }), first);
    console.error(`UI playback check failed: ${uiPlaybackError}`);
  }
  const hash = createHash('sha256');
  const assetPaths = { baseline: '/build/verify/roundtrip.glb', mobile: '/build/verify/materials-mobile.glb', master: '/build/verify/materials-desktop.glb',
    refined_mobile: '/build/verify/refined-mobile.glb', refined_desktop: '/build/verify/refined-desktop.glb' };
  if (assetPaths[initial.asset.id] !== initial.asset.path) throw new Error('Unrecognized QA asset path for interaction report.');
  for await (const chunk of createReadStream(path.join(repoRoot, initial.asset.path.slice(1)))) hash.update(chunk);
  const assetHash = hash.digest('hex');
  const report = {
    schema_version: 1,
    scope: 'Actual glTF door animation tracks: independent closed/midpoint/source-open poses, unchanged unrelated geometry, hidden room/collision/spawn/camera helper metadata and style-specific collision membership.',
    limitations: ['This verifies metadata/animations in the local comparison harness, not a production walking/collision controller.', 'No native phone performance claim.'],
    asset: initial.asset, asset_glb_sha256: assetHash, source_sha256: initial.source_sha256,
    ...(initial.asset.id === 'baseline' ? { roundtrip_glb_sha256: assetHash } : {}),
    browser_version: browser.version(), tolerance_m: expectedReport.tolerance_m || 1e-4,
    summary: { pass: results.every(result => result.pass) && styleHelpers.every(check => check.pass) && uiPlaybackPass && !browserErrors.length,
      door_count: results.length, doors_passed: results.filter(result => result.pass).length,
      helper_styles_passed: styleHelpers.filter(check => check.pass).length, ui_close_open_reset_pass: uiPlaybackPass,
      ui_playback_error: uiPlaybackError, ui_playback_state_on_failure: uiPlaybackState,
      ui_playback_wall_time_ms: performance.now() - uiBegan,
      browser_errors: browserErrors },
    doors: results, helpers_by_style: styleHelpers,
  };
  const reportName = initial.asset.id === 'baseline' ? 'interaction-report.json' : initial.asset.id.startsWith('refined_') ?
    `refinement-interaction-${initial.asset.id.slice('refined_'.length)}.json` : `material-interaction-${initial.asset.id}.json`;
  await writeFile(path.join(output, reportName), JSON.stringify(report, null, 2) + '\n');
  console.log(`Saved build/verify/${reportName}.`);
  if (!report.summary.pass) process.exitCode = 1;
} finally { await browser.close(); }
