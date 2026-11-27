import {readFile,writeFile} from 'node:fs/promises';
import {navigationConfig,findSafePoint,findRoute,segmentClear} from '../../web/src/navigation.js';
const meta=JSON.parse(await readFile('web/public/assets/scene-meta.json'));
const results=[];
for(const v of meta.presentations.variants.filter(v=>v.id.startsWith('bailey_'))){
 const nav=navigationConfig(meta);
 nav.colliders=[...nav.colliders.filter(c=>!v.excludedSourceColliderIndices.includes(c.source_index)),...v.additionalColliders];
 const start={x:18.8,z:3};
 for(const room of nav.rooms){
  const target=findSafePoint({x:room.view.eye[0],z:room.view.eye[2]},nav,0,[],room.footprints);
  const route=target&&findRoute(start,target,nav,0);
  results.push({variant:v.id,room:room.id,target,passed:!!route&&route.slice(1).every((p,i)=>segmentClear(route[i],p,nav,0)),waypoints:route?.length});
 }
 const k=meta.units.meters_per_foot;
 const a={x:2.48/k,z:6.25/k},b={x:2.48/k,z:10.15/k};
 results.push({variant:v.id,room:'direct_dining_to_patio_aisle',passed:segmentClear(a,b,nav,0)});
 // A reserved one-metre-deep circulation band, rather than a snake-through route.
 const band=[3.35/k,4.35/k,.85/k,3.75/k];
 const intruders=v.additionalColliders.filter(c=>c.bounds[0]<band[1]&&c.bounds[1]>band[0]&&c.bounds[2]<band[3]&&c.bounds[3]>band[2]);
 results.push({variant:v.id,room:'entry_circulation_band',passed:intruders.length===0,intruders:intruders.map(c=>c.id),clearDepthMeters:1});
 results.push({variant:v.id,room:'direct_entry_to_living',passed:segmentClear({x:3.80/k,z:1.2/k},{x:3.80/k,z:3.6/k},nav,0)});
}
await writeFile('build/bailey/routes.json',JSON.stringify({scope:'Static furniture/structure clearance with doors open; all 15 room destinations and direct patio aisle',passed:results.every(r=>r.passed),results},null,2));
console.log(JSON.stringify(results,null,2));
if(results.some(r=>!r.passed))process.exitCode=1;
