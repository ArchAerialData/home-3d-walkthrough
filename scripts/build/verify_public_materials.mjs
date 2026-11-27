import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { readFile,writeFile,mkdir } from 'node:fs/promises';
import { chromium } from 'playwright';
import { expectedRuntimeMaterials,validateRuntimeMaterials } from './public_material_contract.mjs';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const args=process.argv.slice(2),options={url:'http://127.0.0.1:4175/',report:'build/verify/public-materials-local.json'};
for(let i=0;i<args.length;i+=2){if(!['--url','--report'].includes(args[i])||!args[i+1])throw new Error('Use --url URL --report PATH');options[args[i].slice(2)]=args[i+1];}
const output=path.resolve(root,options.report);if(!output.startsWith(path.join(root,'build')+path.sep))throw new Error('Output must remain in build');
const metadata=JSON.parse(await readFile(path.join(root,'web/public/assets/scene-meta.json'),'utf8'));
const expected=expectedRuntimeMaterials(await readFile(path.join(root,'web/public/assets',metadata.assets.model.url)));
const browser=await chromium.launch({headless:true,args:['--enable-unsafe-swiftshader']});let report;
try{
  const page=await browser.newPage({viewport:{width:1000,height:800}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(options.url,{waitUntil:'domcontentloaded',timeout:120000});let frame;
  const deadline=Date.now()+120000;
  while(!frame&&Date.now()<deadline){for(const candidate of page.frames())if(await candidate.evaluate(()=>Boolean(window.__viewer)).catch(()=>false)){frame=candidate;break;}if(!frame)await page.waitForTimeout(150);}
  if(!frame)throw new Error('Viewer missing');
  await frame.waitForFunction(()=>window.__viewer?.ready||window.__viewer?.error,null,{timeout:120000});
  const audit=await frame.evaluate(async()=>{if(window.__viewer.error)throw new Error(window.__viewer.error);return window.__viewer.materialAudit();});
  report={...validateRuntimeMaterials(expected,audit,metadata.materialFlags),url:options.url,browser_errors:errors};
  if(errors.length)report.pass=false;
}catch(error){report={pass:false,failures:[{error:error.message}],url:options.url};}
finally{await browser.close();await mkdir(path.dirname(output),{recursive:true});await writeFile(output,JSON.stringify(report,null,2)+'\n');}
console.log(JSON.stringify(report,null,2));if(!report.pass)process.exitCode=1;
