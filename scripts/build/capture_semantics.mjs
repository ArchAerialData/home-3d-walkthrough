/** Replay the preserved HTML without changing geometry, recording construction provenance. */
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
import { instrumentSource, startStaticServer, repoRoot } from './extract_original.mjs';

const digest = value => createHash('sha256').update(value).digest('hex');

export async function captureSemantics() {
  const sourcePath = path.join(repoRoot, 'reference/original-walkthrough/index.html');
  const baselinePath = path.join(repoRoot, 'build/extract/manifest.json');
  const sourceBytes = await readFile(sourcePath);
  const baselineBytes = await readFile(baselinePath);
  const baseline = JSON.parse(baselineBytes);
  if (digest(sourceBytes) !== baseline.source_sha256) throw new Error('Source/extraction hash mismatch.');
  const source = sourceBytes.toString('utf8').replace(/\r\n/g, '\n');
  const config = { seed: baseline.seed, source_sha256: baseline.source_sha256,
    styles: baseline.styles.map(style => style.id), units: baseline.units };
  let html = instrumentSource(source, config);
  // Recording Error stacks and WeakMap entries never calls THREE or Math.random.
  // Keep the hook on the existing script line, leaving a constant source-line offset.
  const hook = 'Error.stackTraceLimit=32;window.__creationTraces=new WeakMap();const originalAdd=THREE.Object3D.prototype.add;' +
    'THREE.Object3D.prototype.add=function(...objects){const trace=(new Error()).stack;' +
    'for(const object of objects){if(!window.__creationTraces.has(object))window.__creationTraces.set(object,trace);}' +
    'return originalAdd.apply(this,objects);};';
  html = html.replace('THREE.Clock.prototype.getDelta=function(){return 0;};',
    'THREE.Clock.prototype.getDelta=function(){return 0;};' + hook);
  html = html.replace('window.__captureOriginal();', 'window.__source.M=M;window.__source.TX=TX;window.__captureOriginal();');
  const marker = '/* ---------- units are feet.';
  const lineOffset = html.slice(0, html.indexOf(marker)).split('\n').length - source.slice(0, source.indexOf(marker)).split('\n').length;
  const output = path.join(repoRoot, 'build/organize');
  await mkdir(output, { recursive: true });
  await writeFile(path.join(output, 'source.provenance.html'), html);
  const serving = await startStaticServer();
  let browser;
  try {
    browser = await chromium.launch({ headless: true, args: ['--enable-unsafe-swiftshader'] });
    const page = await browser.newPage({ viewport: baseline.environment.viewport, deviceScaleFactor: 1 });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(`${serving.url}/build/organize/source.provenance.html`, { waitUntil: 'load', timeout: 90000 });
    await page.waitForFunction(() => !!window.__extractionManifest, null, { timeout: 90000 });
    if (errors.length) throw new Error(errors.join('\n'));
    const replay = await page.evaluate(() => {
      const traces = {};
      window.__source.scene.traverse(object => { traces[object.userData.source_id] = window.__creationTraces.get(object) || ''; });
      const s = window.__source;
      const materialAliases = {};
      for (const [key, material] of Object.entries(s.M)) {
        if (material.userData.source_id) materialAliases[material.userData.source_id] = key;
      }
      const imageAliases = {};
      s.scene.traverse(object => {
        for (const material of !object.material ? [] : Array.isArray(object.material) ? object.material : [object.material]) {
          const matches = {};
          for (const slot of ['map', 'bumpMap', 'normalMap']) {
            if (!material[slot]) continue;
            const keys = Object.entries(s.TX).filter(([key, texture]) => texture.image === material[slot].image).map(([key]) => key);
            if (keys.length) matches[slot] = keys;
          }
          imageAliases[material.userData.source_id] = matches;
        }
      });
      return { nodes: window.__extractionManifest.nodes, traces, materialAliases, imageAliases };
    });
    if (replay.nodes.length !== baseline.nodes.length) throw new Error('Replay node count differs.');
    const records = [];
    for (let i = 0; i < baseline.nodes.length; i++) {
      const expected = baseline.nodes[i];
      const actual = replay.nodes[i];
      for (const field of ['source_id', 'parent_id', 'type', 'matrix_world', 'geometry', 'material_ids', 'style_id', 'roof_member', 'wall_a_member', 'visible']) {
        if (JSON.stringify(expected[field]) !== JSON.stringify(actual[field])) throw new Error(`Replay differs: ${expected.source_id}.${field}`);
      }
      const frames = [];
      for (const line of replay.traces[expected.source_id].split('\n')) {
        const match = /at\s+(?:(.*?)\s+\()?http:\/\/127\.0\.0\.1:\d+\/build\/organize\/source\.provenance\.html:(\d+):(\d+)\)?/.exec(line.trim());
        if (!match) continue;
        const number = Number(match[2]) - lineOffset;
        if (number < 32 || number > 574) continue;
        frames.push({ function: match[1] || '', line: number, column: Number(match[3]) });
      }
      records.push({ source_id: expected.source_id, frames });
    }
    const result = { schema_version: 1, source_sha256: baseline.source_sha256,
      extraction_manifest_sha256: digest(baselineBytes), seed: baseline.seed,
      replay_validation: { passed: true, nodes: records.length, meshes: baseline.statistics.mesh_count,
        compared: ['node identity', 'hierarchy', 'transforms', 'all geometry arrays', 'materials', 'variants', 'visibility'] },
      materials: baseline.materials.map(material => ({ source_id: material.source_id,
        source_material_key: replay.materialAliases[material.source_id] || null,
        source_texture_keys: replay.imageAliases[material.source_id] || {} })),
      source_lines: Object.fromEntries(source.split('\n').map((line, i) => [String(i + 1), line])),
      nodes: records };
    await writeFile(path.join(output, 'provenance.json'), JSON.stringify(result, null, 2) + '\n');
    if (digest(await readFile(sourcePath)) !== baseline.source_sha256 || digest(await readFile(baselinePath)) !== digest(baselineBytes)) {
      throw new Error('Source or baseline changed during read-only provenance capture.');
    }
    console.log(JSON.stringify({ path: 'build/organize/provenance.json', ...result.replay_validation }));
    return result;
  } finally {
    if (browser) await browser.close();
    await new Promise(resolve => serving.server.close(resolve));
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  captureSemantics().catch(error => { console.error(error.stack); process.exitCode = 1; });
}
