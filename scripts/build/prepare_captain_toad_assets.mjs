import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {navigationConfig,findSafePoint,findRoute,segmentClear} from '../../web/src/navigation.js';
const sha=b=>createHash('sha256').update(b).digest('hex');
const r=JSON.parse(await readFile('build/captain-toad/verification.json'));
const b=await readFile('build/captain-toad/captain-toad.glb');
assert.equal(sha(b),r.asset_sha256);assert.equal(sha(await readFile('source/blender/captain-toad.blend')),r.source_sha256);
const m=JSON.parse(await readFile('web/public/assets/scene-meta.json'));
const circuits={};
for(const v of m.presentations.variants){
 const nav=navigationConfig(m);nav.camera={...nav.camera,collision_radius:.82};
 const world=m.contextVerification?.worldBounds,k=m.units.meters_per_foot;
 if(world)nav.bounds=[-world[3]/k,-world[2]/k,world[0]/k,world[1]/k];
 nav.colliders=[...nav.colliders.filter(c=>!(v.excludedSourceColliderIndices||[]).includes(c.source_index)),...(v.placementOverrides||[]).flatMap(o=>o.additionalColliders||[]),...(v.additionalColliders||[])];
 const destinations=[{x:1,z:-60},{x:-25,z:-60},{x:-30,z:-45},{x:-15,z:-40},{x:4,z:-25},...['carport','covered_porch','entry','living','kitchen','dining','covered_patio'].map(id=>{const p=nav.rooms.find(r=>r.id===id).view.eye;return id==='covered_patio'?{x:8.14,z:33.3}:{x:p[0],z:p[2]};})];
 // Return through the same room centres, rather than cutting a corner at the
 // back of an inward-swinging French leaf on a long patio-to-driveway diagonal.
 destinations.push(...destinations.slice(1,-1).reverse());
 const points=destinations.map(p=>findSafePoint(p,nav,v.baseStyle));assert.ok(points.every(Boolean));
 const legs=points.map((p,i)=>{const path=findRoute(p,points[(i+1)%points.length],nav,v.baseStyle,[],30000);assert.ok(path,`${v.id} leg ${i}`);assert.ok(path.slice(1).every((p,j)=>segmentClear(path[j],p,nav,v.baseStyle)));return {path,run:i===2,pause:i%3===0?.4:0};});
 circuits[v.id]={nav,legs};
}
m.assets.captainToad={url:'captain-toad.glb',bytes:b.length,sha256:sha(b)};
m.captainToad={...r,circuits};
await writeFile('web/public/assets/captain-toad.glb',b);
await writeFile('web/public/assets/scene-meta.json',JSON.stringify(m)+'\n');
const notices='web/public/THIRD-PARTY-NOTICES.txt';let text=await readFile(notices,'utf8');
if(!text.includes('Mario Kart Tour - Captain Toad')){text+='\nMario Kart Tour - Captain Toad (https://skfb.ly/pqost) by Dola is licensed under Creative Commons Attribution 4.0 (https://creativecommons.org/licenses/by/4.0/). Adapted scale, materials, skeletal animations and interactive roaming. Original game character: Nintendo; no endorsement implied.\n';await writeFile(notices,text);}
console.log('Captain Toad staged; '+Object.keys(circuits).length+' collision-checked roaming circuits.');
