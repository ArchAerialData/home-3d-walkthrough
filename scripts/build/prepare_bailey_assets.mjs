import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const sha=b=>createHash('sha256').update(b).digest('hex');
const m=JSON.parse(await readFile('web/public/assets/scene-meta.json'));
const c=m.presentations.variants.find(v=>v.id==='caillou');
const originalCaillou=structuredClone(c);
const shared=['caillou_exterior_doors','caillou_patio','caillou_lexus','caillou_context'];
const ids=['bailey_v1','bailey_v2','bailey_v3'];
const patio=JSON.parse(await readFile('build/patio/delivery.json'));
const sharedHide=[...patio.replaced,'source.mesh.000097',...m.exteriorDoorVerification.hiddenSourceIds];
for(const spec of c.overlays)if(shared.includes(spec.asset))spec.visibleVariantIds=['caillou',...ids];
m.presentations.variants=m.presentations.variants.filter(v=>!ids.includes(v.id));
const reports=[];
for(const id of ids){
 const r=JSON.parse(await readFile(`build/bailey/${id}.json`)),b=await readFile(`build/bailey/${id}.glb`);
 assert.ok(r.passed);assert.equal(sha(b),r.asset_sha256);assert.equal(sha(await readFile(`source/blender/${id}.blend`)),r.source_sha256);
 assert.ok(!r.hideSourceIds.includes('source.mesh.000531')&&!r.hideSourceIds.includes('source.mesh.000532'));
 assert.ok(r.triangles<150000&&r.bytes<30000000);
 m.assets.overlays[id]={url:`${id}.glb`,bytes:b.length,sha256:sha(b)};
 m.presentations.variants.push({id,label:r.label,caption:r.caption,baseStyle:0,lazy:true,
   hideSourceIds:[...new Set([...sharedHide,...r.hideSourceIds])],materialBindings:r.materialBindings,placementOverrides:r.placementOverrides,
   additionalColliders:[...structuredClone(c.additionalColliders),...r.additionalColliders],excludedSourceColliderIndices:r.excludedSourceColliderIndices,
   overlays:[{asset:id,replacesSourceIds:[],addedOverlayIds:r.overlay_ids,hiddenOverlayIds:r.hiddenOverlayIds,roofOverlayIds:r.roofOverlayIds}]});
 await writeFile(`web/public/assets/${id}.glb`,b);reports.push({id,bytes:b.length,triangles:r.triangles,meshes:r.meshes,materials:Object.keys(r.materialBindings).length});
}
m.presentations.singleDisplay=false;m.presentations.hideOriginalStyles=true;m.presentations.default='bailey_v3';
const withoutVisibility=structuredClone(c);for(const s of withoutVisibility.overlays)delete s.visibleVariantIds;
for(const s of originalCaillou.overlays)delete s.visibleVariantIds;
assert.deepEqual(withoutVisibility,originalCaillou,'Caillou content must remain unchanged');
m.baileyVerification={passed:true,variants:reports,caillouContentUnchanged:true,normalTvSourceIds:['source.mesh.000531','source.mesh.000532']};
await writeFile('web/public/assets/scene-meta.json',JSON.stringify(m)+'\n');console.log(JSON.stringify(m.baileyVerification));
