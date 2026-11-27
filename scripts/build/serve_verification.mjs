/** Local, read-only server for the original/Blender roundtrip comparison.
 * Usage: node scripts/build/serve_verification.mjs [--port 4174]
 * Serves only the verification UI, generated extraction/verification artifacts,
 * and the pinned three.js dependency. Never binds to a public interface.
 */
import http from 'node:http';
import { createReadStream } from 'node:fs';
import { stat } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const args = process.argv.slice(2);
let port = 4174;
if (args.length) {
  if (args.length !== 2 || args[0] !== '--port' || !/^\d+$/.test(args[1])) {
    throw new Error('Usage: node scripts/build/serve_verification.mjs [--port 4174]');
  }
  port = Number(args[1]);
  if (port < 1 || port > 65535) throw new Error('Port must be between 1 and 65535.');
}

const exactPaths = new Set([
  '/scripts/build/verification.html',
  '/scripts/build/verification.js',
  '/scripts/build/material_uv_adapter.js',
  '/scripts/build/refined_lighting.js',
  '/config/refined-lighting.json',
  '/scripts/build/capture_original.js',
]);
const allowedPrefixes = ['/build/extract/', '/build/verify/', '/node_modules/three/'];
const contentTypes = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8', '.json': 'application/json; charset=utf-8',
  '.glb': 'model/gltf-binary', '.gltf': 'model/gltf+json', '.bin': 'application/octet-stream',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
  '.ktx2': 'image/ktx2', '.wasm': 'application/wasm',
};

const server = http.createServer(async (request, response) => {
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    response.writeHead(405, { Allow: 'GET, HEAD' });
    response.end('Read-only server.');
    return;
  }
  try {
    const url = new URL(request.url, `http://127.0.0.1:${port}`);
    let pathname = decodeURIComponent(url.pathname);
    if (pathname === '/') pathname = '/scripts/build/verification.html';
    if (pathname.includes('\\') || pathname.includes('\0') || pathname.split('/').some(part => part === '..' || part === '.') ||
        (!exactPaths.has(pathname) && !allowedPrefixes.some(prefix => pathname.startsWith(prefix)))) {
      response.writeHead(404); response.end('Not found.'); return;
    }
    const filename = path.resolve(repoRoot, '.' + pathname);
    if (!filename.startsWith(repoRoot + path.sep)) {
      response.writeHead(403); response.end('Forbidden.'); return;
    }
    const info = await stat(filename);
    if (!info.isFile()) throw Object.assign(new Error('Not a file.'), { code: 'ENOENT' });
    response.writeHead(200, {
      'Content-Type': contentTypes[path.extname(filename).toLowerCase()] || 'application/octet-stream',
      'Content-Length': info.size,
      'Cache-Control': 'no-store',
      'X-Content-Type-Options': 'nosniff',
    });
    if (request.method === 'HEAD') response.end();
    else createReadStream(filename).pipe(response);
  } catch (error) {
    response.writeHead(error.code === 'ENOENT' ? 404 : 400);
    response.end(error.code === 'ENOENT' ? 'Not found. Run extraction and Blender import first.' : 'Invalid request.');
  }
});

server.listen(port, '127.0.0.1', () => {
  console.log(`Verification viewer: http://127.0.0.1:${port}/`);
  console.log('Original and roundtrip assets only; this is not the production viewer.');
});
server.on('error', error => { console.error(error.message); process.exitCode = 1; });
for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, () => server.close(() => process.exit(0)));
