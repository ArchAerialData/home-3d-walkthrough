import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { instrumentSource, repoRoot, inspectGlb } from './extract_original.mjs';

test('instrumentation retains the source body while replacing only explicit hooks', async () => {
  const source = await readFile(path.join(repoRoot, 'reference/original-walkthrough/index.html'), 'utf8');
  const config = { seed: 20261124, styles: ['oxblood_olive', 'teal_rust', 'sage_sand'] };
  const html = instrumentSource(source, config);
  assert.equal(html, instrumentSource(source, config));
  assert.ok(html.indexOf('Math.random=') < html.indexOf('/node_modules/three/build/three.min.js'));
  assert.ok(html.includes('THREE.Clock.prototype.getDelta=function(){return 0;}'));
  assert.ok(html.includes('window.__captureOriginal();'));
  assert.ok(html.includes("var STY=["));
  assert.throws(() => instrumentSource(source.replace('frame();', 'frame(1);'), config), /Source anchors changed/);
});

test('GLB validation rejects malformed headers before accessing data', () => {
  assert.throws(() => inspectGlb(Buffer.alloc(20)), /Invalid GLB header/);
});
