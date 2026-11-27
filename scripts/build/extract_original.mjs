import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { createServer } from 'node:http';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

export const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const engineTag = '<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>';
const frameAnchor = 'frame();\n})();';

export function instrumentSource(html, config) {
  html = html.replace(/\r\n/g, '\n');
  if (html.split(engineTag).length !== 2 || html.split(frameAnchor).length !== 2) {
    throw new Error('Source anchors changed. Review instrumentation against the preserved HTML before extraction.');
  }
  const setup = `<script>\nwindow.__extractionConfig=${JSON.stringify(config)};\n` +
    `Math.random=(function(a){return function(){a|=0;a=a+0x6D2B79F5|0;var t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296;};})(${config.seed});\n` +
    `window.requestAnimationFrame=function(){return 0;};\n</script>\n` +
    '<script src="/node_modules/three/build/three.min.js"></script>\n' +
    '<script>THREE.Clock.prototype.getDelta=function(){return 0;};</script>\n' +
    '<script src="/scripts/build/capture_original.js"></script>';
  html = html.replace(engineTag, setup);
  return html.replace(frameAnchor,
    'frame();\nwindow.__source={T,scene,renderer,cam,setStyle,setMode,styleG,wallA,roofG,labelG,fans,rooms,colliders,STY,pos,yaw,pitch,orbit,EYE,R};\n' +
    'window.__captureOriginal();\n})();');
}

export async function startStaticServer(root = repoRoot) {
  const rootPath = path.resolve(root);
  const mime = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript',
    '.json': 'application/json', '.png': 'image/png', '.glb': 'model/gltf-binary' };
  const server = createServer(async (request, response) => {
    try {
      const pathname = decodeURIComponent(new URL(request.url, 'http://localhost').pathname);
      const target = path.resolve(rootPath, `.${pathname}`);
      if (target !== rootPath && !target.startsWith(rootPath + path.sep)) {
        response.writeHead(403).end(); return;
      }
      const contents = await readFile(target);
      response.writeHead(200, { 'content-type': mime[path.extname(target)] || 'application/octet-stream', 'cache-control': 'no-store' });
      response.end(contents);
    } catch { response.writeHead(404).end(); }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  return { server, url: `http://127.0.0.1:${server.address().port}` };
}

export function inspectGlb(buffer) {
  if (buffer.toString('ascii', 0, 4) !== 'glTF' || buffer.readUInt32LE(4) !== 2 || buffer.readUInt32LE(8) !== buffer.length) {
    throw new Error('Invalid GLB header/length.');
  }
  const length = buffer.readUInt32LE(12);
  if (buffer.readUInt32LE(16) !== 0x4e4f534a) throw new Error('Missing GLB JSON chunk.');
  return JSON.parse(buffer.toString('utf8', 20, 20 + length).trim());
}

export function validateManifest(manifest, gltf) {
  if (manifest.frame !== 'html_feet' || manifest.three_revision !== '128') throw new Error('Unexpected source frame/engine.');
  const ids = new Set(manifest.nodes.map(node => node.source_id));
  if (ids.size !== manifest.nodes.length) throw new Error('Duplicate source IDs.');
  if (manifest.styles.length !== 3 || manifest.runtime.rooms.length !== 15 || manifest.statistics.sprite_count !== 15) {
    throw new Error('Source style/room/label inventory changed. Review the baseline.');
  }
  const exportedIds = new Set((gltf.nodes || []).map(node => node.extras?.source_id));
  const sourceMeshes = manifest.nodes.filter(node => node.geometry);
  for (const node of sourceMeshes) {
    if (!exportedIds.has(node.source_id)) throw new Error(`Mesh missing from GLB: ${node.source_id}`);
    if (!node.geometry.positions.length || node.geometry.positions.some(value => !Number.isFinite(value))) {
      throw new Error(`Invalid source vertices: ${node.source_id}`);
    }
    if (node.geometry.positions.length % 3 || node.geometry.triangle_count % 1) throw new Error(`Malformed geometry: ${node.source_id}`);
  }
  for (const node of manifest.nodes) {
    if (node.parent_id && !ids.has(node.parent_id)) throw new Error(`Missing parent: ${node.source_id}`);
    if (node.matrix_world.length !== 16 || node.matrix_world.some(value => !Number.isFinite(value))) throw new Error('Invalid matrix.');
  }
  if (manifest.styles.some(style => !manifest.statistics.style_mesh_counts[style.id])) throw new Error('Empty staging style.');
  if (!manifest.nodes.some(node => node.wall_a_member && node.geometry)) throw new Error('Missing kitchen variant wall.');
  if (!manifest.runtime.fans.length || manifest.runtime.fans.some(id => !ids.has(id))) throw new Error('Missing fan groups.');
  return { passed: true, source_mesh_count: sourceMeshes.length, gltf_node_count: gltf.nodes.length,
    gltf_mesh_count: gltf.meshes.length, preserved_mesh_ids: sourceMeshes.length };
}

export async function extractOriginal() {
  const config = JSON.parse(await readFile(path.join(repoRoot, 'config/extraction.json'), 'utf8'));
  const sourcePath = path.join(repoRoot, config.source);
  const source = await readFile(sourcePath);
  config.source_sha256 = createHash('sha256').update(source).digest('hex');
  config.units = JSON.parse(execFileSync(process.env.PYTHON || 'python', ['-c',
    'import json,sys;sys.path.insert(0,"core");from walkthrough.units import FT_TO_M;print(json.dumps({"meters_per_foot":FT_TO_M}))'],
  { cwd: repoRoot, encoding: 'utf8' }));
  const output = path.join(repoRoot, config.output);
  await mkdir(path.join(output, 'textures'), { recursive: true });
  await mkdir(path.join(output, 'screenshots'), { recursive: true });
  await writeFile(path.join(output, 'original.seeded.html'), instrumentSource(source.toString('utf8'), config));
  const serving = await startStaticServer();
  let browser;
  try {
    browser = await chromium.launch({ headless: true, args: ['--enable-unsafe-swiftshader'] });
    const page = await browser.newPage({ viewport: config.viewport, deviceScaleFactor: 1 });
    const errors = [];
    const warnings = new Set();
    page.on('pageerror', error => errors.push(error.message));
    page.on('console', message => { if (message.type() === 'warning') warnings.add(message.text()); });
    await page.goto(`${serving.url}/${config.output}/original.seeded.html`, { waitUntil: 'load' });
    await page.waitForFunction(() => !!window.__extractionManifest, null, { timeout: 60000 });
    if (errors.length) throw new Error(errors.join('\n'));
    const manifest = await page.evaluate(() => window.__extractionManifest);
    manifest.environment = { browser_version: browser.version(), platform: process.platform,
      node_version: process.version, viewport: config.viewport, device_scale_factor: 1,
      note: 'Seeded geometry is reproducible; label rasterization depends on available platform fonts.' };
    for (const image of manifest.images) {
      const imageBytes = Buffer.from(image.data_url.split(',')[1], 'base64');
      image.sha256 = createHash('sha256').update(imageBytes).digest('hex');
      await writeFile(path.join(output, image.path), imageBytes);
      delete image.data_url;
    }
    await page.addScriptTag({ url: `${serving.url}/node_modules/three/examples/js/exporters/GLTFExporter.js` });
    const binary = await page.evaluate(async () => {
      const result = await new Promise(resolve => new THREE.GLTFExporter().parse(window.__source.scene, resolve,
        { binary: true, onlyVisible: false, truncateDrawRange: false }));
      const bytes = new Uint8Array(result);
      let encoded = '';
      for (let i = 0; i < bytes.length; i += 32768) encoded += String.fromCharCode(...bytes.subarray(i, i + 32768));
      return btoa(encoded);
    });
    const glb = Buffer.from(binary, 'base64');
    const validation = validateManifest(manifest, inspectGlb(glb));
    manifest.artifacts = { glb: 'original.glb', glb_sha256: createHash('sha256').update(glb).digest('hex'), glb_bytes: glb.length };
    await writeFile(path.join(output, 'original.glb'), glb);
    await writeFile(path.join(output, 'manifest.json'), JSON.stringify(manifest));
    for (let style = 0; style < config.styles.length; style++) {
      await page.evaluate(index => {
        const s = window.__source;
        s.setStyle(index); s.setMode('doll');
        s.cam.position.set(19.8 + 48, 70, 9 + 50);
        s.cam.lookAt(new s.T.Vector3(19.8, 0, 9));
        s.renderer.render(s.scene, s.cam);
      }, style);
      await page.screenshot({ path: path.join(output, 'screenshots', `${config.styles[style]}.png`) });
    }
    const sourceAfter = createHash('sha256').update(await readFile(sourcePath)).digest('hex');
    if (sourceAfter !== config.source_sha256) throw new Error('Preserved source changed during extraction.');
    const report = { ...validation, source_sha256: config.source_sha256, seed: config.seed,
      statistics: manifest.statistics, glb_bytes: glb.length, warnings: [...warnings].filter(text => text.includes('GLTFExporter')),
      non_mesh_metadata: 'Sprites, ambient/hemisphere lights, camera/control state and collision arrays retained in manifest.',
      source_unchanged: true };
    await writeFile(path.join(output, 'validation.json'), JSON.stringify(report, null, 2) + '\n');
    console.log(JSON.stringify(report, null, 2));
    return report;
  } finally {
    if (browser) await browser.close();
    await new Promise(resolve => serving.server.close(resolve));
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  extractOriginal().catch(error => { console.error(error.stack); process.exitCode = 1; });
}
