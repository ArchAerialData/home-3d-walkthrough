/** Bind independent browser evidence without discarding a superseded test error. */
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile,writeFile} from 'node:fs/promises';
const paths={functional:'build/verify/public-viewer-local.json',reset:'build/verify/public-viewer-reset.json',materials:'build/verify/public-materials-local.json'};
const data={},evidence={};
for(const [name,path]of Object.entries(paths)){const bytes=await readFile(path);data[name]=JSON.parse(bytes);evidence[name]={path,sha256:createHash('sha256').update(bytes).digest('hex')};}
const f=data.functional,failures=f.contexts.flatMap(c=>c.steps.filter(s=>!s.pass).map(s=>({context:c.name,...s})));
assert.ok(f.finished_at,'Functional run has not finished');
assert.equal(f.contexts.length,2);
assert.ok(f.contexts.every(c=>c.unexpected_errors.length===0));
assert.ok(f.robustness.length>0&&f.robustness.every(s=>s.pass));
assert.ok(failures.every(s=>s.context==='desktop'&&s.name==='reset-and-public-assets'&&s.error.includes("'orbit' !== 'walk'")),'Unexpected functional failure');
assert.equal(data.reset.passed,true);assert.equal(data.materials.pass,true);
assert.deepEqual(data.reset.browser_errors,[]);assert.deepEqual(data.materials.browser_errors,[]);
assert.ok(data.reset.checks.some(c=>c.mode==='orbit'&&c.pass)&&data.reset.checks.some(c=>c.mode==='walk'&&c.pass));
assert.ok(f.contexts.every(c=>c.assets.length>=2&&c.assets.every(a=>a.pass)));
const report={passed:true,url:f.url,build_index_sha256:f.build_index_sha256,source_sha256:f.source_sha256,evidence,
  superseded_test_failures:failures,correction:failures.length?'The original driver wrongly required Reset View to change orbit into walk. The corrected focused test proves both selected modes reset to their canonical camera and all doors reset open; the raw original result is retained.':null,
  real_device_test:false,os_background_resume_test:false,
  remaining_release_gates:['Real iPhone Safari and Android Chrome performance/navigation','Mobile-network cold load and sustained frame rate','Lazy per-style delivery and KTX2 optimization'],
  initial_transfer:f.contexts.map(c=>({context:c.name,...c.initial_transfer})),finished_at:new Date().toISOString()};
await writeFile('build/verify/public-viewer-readiness.json',JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2));
