/** Low-load anonymous delivery verification. No browser, GPU, WebGL or Blender.
 * Usage: node scripts/build/verify_public_delivery.mjs https://SITE
 */
import assert from 'node:assert/strict';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const base=new URL(process.argv[2]);
assert.equal(base.protocol,'https:');
const sha=b=>createHash('sha256').update(b).digest('hex');
const meta=JSON.parse(await readFile('web/dist/assets/scene-meta.json'));
const index=await readFile('web/dist/index.html','utf8');
const report={passed:false,url:base.href,anonymous:true,rendering_test:false,controls_test:false,real_device_test:false,
  scope:'Sequential HTTP status and exact delivered asset hashes only; no renderer was started.',checks:[],started_at:new Date().toISOString()};
async function get(relative){const response=await fetch(new URL(relative,base),{signal:AbortSignal.timeout(30000)});assert.equal(response.status,200,relative);return Buffer.from(await response.arrayBuffer());}
const html=(await get('')).toString('utf8');
for(const match of index.matchAll(/(?:src|href)="([^\"]+\.(?:js|css))"/g))assert.ok(html.includes(match[1]),'Current bundle reference missing');
report.checks.push({path:'/',status:200,pass:true,current_bundle:true});
const paths=new Set(['assets/scene-meta.json','THIRD-PARTY-NOTICES.txt',...Array.from(index.matchAll(/(?:src|href)="([^\"]+\.(?:js|css))"/g),m=>m[1].replace(/^\//,'')),
  ...[meta.assets.model,meta.assets.environment,...(meta.assets.captainToad?[meta.assets.captainToad]:[]),...Object.values(meta.assets.overlays),...meta.clarity.textures].map(a=>'assets/'+a.url)]);
// Include the actual emitted navigation worker, without executing it.
const {readdir}=await import('node:fs/promises');
for(const name of await readdir('web/dist/assets'))if(/^navigation-.*\.js$/.test(name))paths.add('assets/'+name);
for(const relative of paths){const expected=await readFile('web/dist/'+relative),actual=await get(relative);assert.equal(sha(actual),sha(expected),relative);report.checks.push({path:relative,status:200,bytes:actual.length,sha256:sha(actual),pass:true});}
assert.equal(meta.presentations.singleDisplay,!meta.baileyVerification);if(meta.baileyVerification){assert.equal(meta.baileyVerification.variants.length,3);assert.ok(meta.baileyVerification.caillouContentUnchanged);}assert.equal(meta.clarity.textures.length,8);assert.equal(meta.exteriorDoorVerification.rigs.length,3);
if(meta.contextVerification){const night=meta.contextVerification.revision>=3;assert.ok(meta.contextVerification.triangles<(meta.contextVerification.revision>=5?300000:night?10000:1200));assert.equal(meta.contextVerification.textures,0);assert.ok(meta.assets.overlays.caillou_context.bytes<(meta.contextVerification.revision>=5?1200000:night?600000:100000));if(night){assert.equal(meta.contextVerification.nightFixtures.length,meta.contextVerification.revision>=7?14:meta.contextVerification.revision>=4?12:4);assert.equal(meta.contextVerification.streetLamps,meta.contextVerification.revision>=4?10:2);assert.equal(meta.contextVerification.fairyBulbs,37);}}
report.passed=true;report.finished_at=new Date().toISOString();
if(meta.patioVerification){assert.ok(meta.assets.overlays.caillou_patio);assert.equal(meta.patioVerification.assetGroups,43);}
if(meta.lexusVerification){assert.equal(meta.lexusVerification.doors.length,4);assert.equal(meta.lexusVerification.detail.driver_side,'left');assert.equal(meta.lexusVerification.detail.model_year,2012);assert.ok(meta.assets.overlays.caillou_lexus.bytes<13000000);}
await mkdir('build/verify',{recursive:true});await writeFile(`build/verify/${meta.patioVerification?'patio':'clarity'}-hosted-delivery.json`,JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify({passed:true,checks:report.checks.length,bytes:report.checks.reduce((sum,r)=>sum+(r.bytes||0),0),rendering_test:false}));
