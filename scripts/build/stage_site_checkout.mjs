// Isolate the public Site's source history from Blender production/source Git.
import { cp, mkdir, readFile, readdir, rm, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const web = path.join(root, 'web');
const checkout = path.join(root, 'build', 'sites', 'home-viewer');
const hosting = JSON.parse(await readFile(path.join(web, '.openai', 'hosting.json'), 'utf8'));
if (!hosting.project_id || hosting.static?.directory !== 'dist') throw new Error('Registered static Site identity is required.');
await readFile(path.join(web, 'dist', 'index.html'));
await mkdir(checkout, { recursive: true });
try {
  const existing = JSON.parse(await readFile(path.join(checkout, '.openai', 'hosting.json'), 'utf8'));
  if (existing.project_id !== hosting.project_id) throw new Error('Refusing to replace another Site.');
} catch (error) { if (error.code !== 'ENOENT') throw error; }

for (const name of ['src', 'public', 'dist', '.openai']) {
  const destination = path.resolve(checkout, name);
  if (path.dirname(destination) !== checkout || !['src', 'public', 'dist', '.openai'].includes(path.basename(destination))) throw new Error('Unsafe staging destination.');
  // These four generated directories are the only replaced paths. Never touch
  // Site .git, credentials, or any other repository's working tree.
  await rm(destination, { recursive: true, force: true });
  await cp(path.join(web, name), destination, { recursive: true });
}
for (const name of ['index.html', 'package.json', 'package-lock.json', 'README.md']) {
  await cp(path.join(web, name), path.join(checkout, name));
}
await writeFile(path.join(checkout, '.gitignore'), 'node_modules/\ndist/\n.sites-runtime/\n');
// Public delivery assets are intentionally versioned in this separate Site
// repository; the authoring repository continues to reproduce/ignore them.
const files = await readdir(path.join(checkout, 'dist'));
console.log(JSON.stringify({ checkout, project_id: hosting.project_id, dist: files, note: 'Built web source and immutable delivery assets staged; publish with Sites source helper.' }));
