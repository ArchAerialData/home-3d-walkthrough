/** Stage verified production assets without modifying their binary contents. */
import { readFile, writeFile, mkdir, copyFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import assert from 'node:assert/strict';
import { Matrix4, Vector3, Quaternion, Box3 } from 'three';
import { inspectGlb } from './extract_original.mjs';
import { parseGlb, accessorComponentBytes } from './optimize_detail_delivery.mjs';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const roomViews={living:[10.5,10,90],entry:[18.8,3,180],dining:[8.5,25,90],kitchen:[18,22,180],hall:[25.2,5,180],
  bedroom_2:[30,4,270],guest_bath:[31,15.8,90],primary_bath:[37.5,18.5,0],primary_bedroom:[34,24,180],
  bedroom_3:[27,-6,270],laundry_storage:[35,-13,0],covered_porch:[16.5,-6.5,180],carport:[20,-22,180],
  covered_patio:[14,39,0],uncovered_patio:[33,39,0]};
const flagKeys=['depthTest','depthWrite','colorWrite','polygonOffset','polygonOffsetFactor','polygonOffsetUnits',
  'premultipliedAlpha','dithering','toneMapped','wireframe','visible'];

const boundsError=(a,b)=>Math.max(...['min','max'].flatMap(side=>a[side].map((v,i)=>Math.abs(v-b[side][i]))));
const fromBlenderBounds=b=>({min:[b.min[0],b.min[2],-b.max[1]],max:[b.max[0],b.max[2],-b.min[1]]});
const validBounds=b=>b&&['min','max'].every(side=>Array.isArray(b[side])&&b[side].length===3&&b[side].every(Number.isFinite));

/** Only the original 86 foliage objects and their ten connected trunks change.
 * Derive bounds/counts from decoded export positions; extras alone are not proof. */
export function createBotanicalOverrides(manifest,document,saved){
  const botanical=saved.botanical;
  assert.equal(saved.passed,true,'Reopened botanical check must pass.');
  assert.equal(botanical?.version,1,'Verified botanical report missing.');
  const source=manifest.nodes.filter(n=>n.type==='Mesh');
  const foliage=source.filter(n=>n.material_ids.includes('mat.source.000030')).sort((a,b)=>a.source_id.localeCompare(b.source_id));
  assert.equal(foliage.length,86,'Original foliage inventory differs.');
  const numeric=id=>Number(id.split('.').at(-1)),sourceById=new Map(source.map(n=>[n.source_id,n]));
  const trunks=foliage.filter((n,i)=>!i||numeric(n.source_id)!==numeric(foliage[i-1].source_id)+1).map(n=>{
    const id=`source.mesh.${String(numeric(n.source_id)-1).padStart(6,'0')}`,trunk=sourceById.get(id);
    assert.ok(trunk?.material_ids.includes('mat.source.000029'),`${id}: source plant trunk missing.`);return trunk;
  });
  assert.equal(trunks.length,10,'Original plant trunk inventory differs.');
  const trunkIds=new Set(trunks.map(n=>n.source_id)),allowed=[...foliage,...trunks];
  const ids=allowed.map(n=>n.source_id).sort();
  assert.deepEqual([...botanical.modified_source_ids].sort(),ids,'Botanical replacement allowlist differs.');
  const records=new Map(botanical.objects.map(n=>[n.source_id,n]));
  assert.equal(records.size,96,'Duplicate or missing botanical object records.');
  assert.deepEqual([...records.keys()].sort(),ids,'Botanical object records differ.');
  const {json}=document,parents=new Map(),world=new Map();
  json.nodes.forEach((node,index)=>{for(const child of node.children||[]){assert.ok(!parents.has(child),'Multiple glTF node parents.');parents.set(child,index);}});
  const matrix=index=>{
    if(world.has(index))return world.get(index);
    const node=json.nodes[index],local=node.matrix?new Matrix4().fromArray(node.matrix):new Matrix4().compose(
      new Vector3().fromArray(node.translation||[0,0,0]),new Quaternion().fromArray(node.rotation||[0,0,0,1]),new Vector3().fromArray(node.scale||[1,1,1]));
    const result=parents.has(index)?new Matrix4().multiplyMatrices(matrix(parents.get(index)),local):local;
    world.set(index,result);return result;
  };
  const exported=new Map();
  json.nodes.forEach((node,index)=>{if(node.mesh!==undefined&&node.extras?.source_id){assert.ok(!exported.has(node.extras.source_id),'Duplicate exported source mesh.');exported.set(node.extras.source_id,{node,index});}});
  assert.deepEqual([...exported.keys()].sort(),source.map(n=>n.source_id).sort(),'Exported source inventory differs.');
  const result={},k=manifest.units.meters_per_foot;
  for(const original of allowed){
    const id=original.source_id,record=records.get(id),{node,index}=exported.get(id),primitives=json.meshes[node.mesh].primitives;
    assert.equal(primitives.length,1,`${id}: one botanical atlas primitive required.`);
    const primitive=primitives[0];assert.equal(primitive.mode??4,4,`${id}: triangles required.`);
    const isTrunk=trunkIds.has(id);
    assert.equal(record.kind==='trunk',isTrunk,`${id}: botanical kind differs.`);
    assert.equal(json.materials[primitive.material]?.extras?.source_id,isTrunk?'mat.source.000029':'mat.botanical.shared',`${id}: botanical material identity differs.`);
    const accessor=json.accessors[primitive.attributes.POSITION];
    assert.equal(accessor.type,'VEC3');assert.equal(accessor.componentType,5126);assert.ok(!accessor.normalized);
    const positions=accessorComponentBytes(document,primitive.attributes.POSITION),box=new Box3(),point=new Vector3(),transform=matrix(index);
    for(let v=0;v<accessor.count;v++){point.set(positions.readFloatLE(v*12),positions.readFloatLE(v*12+4),positions.readFloatLE(v*12+8)).applyMatrix4(transform);assert.ok(point.toArray().every(Number.isFinite));box.expandByPoint(point);}
    const bounds={min:box.min.toArray(),max:box.max.toArray()},triangles=(primitive.indices===undefined?accessor.count:json.accessors[primitive.indices].count)/3;
    const extras=JSON.parse(node.extras.botanical_bounds_gltf_json);
    assert.ok(validBounds(extras)&&validBounds(record.original_bounds_world_m)&&validBounds(record.new_bounds_world_m),'Invalid botanical bounds.');
    assert.ok(boundsError(bounds,extras)<=1e-4,`${id}: exported bounds extras differ from geometry.`);
    assert.ok(boundsError(bounds,fromBlenderBounds(record.new_bounds_world_m))<=1e-4,`${id}: native/exported bounds differ.`);
    const b=original.bounds_world,originalBounds={min:[b.min[2]*k,b.min[1]*k,-b.max[0]*k],max:[b.max[2]*k,b.max[1]*k,-b.min[0]*k]};
    assert.ok(boundsError(originalBounds,fromBlenderBounds(record.original_bounds_world_m))<=1e-4,`${id}: original native bounds differ.`);
    assert.ok(Number.isInteger(triangles)&&triangles>0);
    assert.equal(triangles,record.triangles,`${id}: native triangle count differs.`);
    assert.equal(triangles,node.extras.botanical_triangles,`${id}: exported triangle extras differ.`);
    const expected=[...original.matrix_world];for(let c=0;c<4;c++){expected[c*4]=k*original.matrix_world[c*4+2];expected[c*4+1]=k*original.matrix_world[c*4+1];expected[c*4+2]=-k*original.matrix_world[c*4];}
    assert.ok(Math.max(...transform.elements.map((v,i)=>Math.abs(v-expected[i])))<=1e-4,`${id}: original world transform changed.`);
    result[id]={kind:record.kind,bounds,triangles,primitiveCount:1,originalBounds,originalTriangles:original.geometry.triangle_count};
  }
  return result;
}

export function createRuntimeMetadata(manifest,gltf,lighting,delivery,botanical=null){
  const scale=manifest.units.meters_per_foot;
  if(!(scale>0))throw new Error('Source unit contract missing.');
  const point=([x,y,z])=>[z*scale,y*scale,-x*scale];
  const nodes=new Map(manifest.nodes.map(n=>[n.source_id,n]));
  const styleMasks=new Map(manifest.styles.map(s=>[s.id,1<<s.index]));
  const mask=node=>node.style_id?styleMasks.get(node.style_id):node.wall_a_member?1:7;
  const meshStates=manifest.nodes.filter(n=>n.type==='Mesh').map(n=>({id:n.source_id,styleMask:mask(n),roof:!!n.roof_member,
    visible:n.visible!==false,castShadow:!!n.cast_shadow,receiveShadow:!!n.receive_shadow,
    renderOrder:n.render_order||0,frustumCulled:n.frustum_culled!==false,triangles:n.geometry.triangle_count,
    bounds:{min:point([n.bounds_world.max[0],n.bounds_world.min[1],n.bounds_world.min[2]]),
      max:point([n.bounds_world.min[0],n.bounds_world.max[1],n.bounds_world.max[2]])}}));
  if(botanical)for(const state of meshStates){const override=botanical.overrides[state.id];if(override)Object.assign(state,{bounds:override.bounds,triangles:override.triangles,botanical:true});}
  const triangles=meshStates.reduce((sum,n)=>sum+n.triangles,0);
  if(botanical){assert.equal(Object.keys(botanical.overrides).length,96);assert.ok(triangles<220000,'Botanical source triangle ceiling exceeded.');}
  const rooms=gltf.nodes.filter(n=>n.extras?.helper_kind==='room').map(n=>{
    const h=n.extras,v=roomViews[h.room_id];if(!v)throw new Error(`Missing reviewed camera: ${h.room_id}`);
    return{id:h.room_id,label:h.label,footprints:JSON.parse(h.footprints_html_json),
      view:{eye:[v[0],manifest.runtime.camera.eye,v[1]],yaw:v[2]*Math.PI/180,pitch:0}};
  });
  const roomOrder=manifest.runtime.rooms.map(r=>r[0]);rooms.sort((a,b)=>roomOrder.indexOf(a.label)-roomOrder.indexOf(b.label));
  const colliders=manifest.runtime.colliders.map((c,index)=>({source_index:index,bounds:c.bounds,
    style_mask:c.group_id?mask(nodes.get(c.group_id)):7}));
  if(rooms.length!==15||colliders.length!==62||meshStates.length!==1786)throw new Error('Unexpected source inventory.');
  const active=manifest.styles.map(s=>({style:s.id,walk:meshStates.filter(n=>n.visible&&(n.styleMask&(1<<s.index))).length,
    orbit:meshStates.filter(n=>n.visible&&!n.roof&&(n.styleMask&(1<<s.index))).length,
    colliders:colliders.filter(c=>c.style_mask&(1<<s.index)).length}));
  const materialFlags=Object.fromEntries(manifest.materials.map(m=>[m.source_id,Object.fromEntries(flagKeys.filter(k=>k in m).map(k=>[k,m[k]]))]));
  const lights=manifest.nodes.filter(n=>n.light).map(n=>({id:n.source_id,type:n.type,styleMask:mask(n),roof:!!n.roof_member,
    position:point(n.matrix_world.slice(12,15)),sourcePosition:n.matrix_world.slice(12,15),...n.light,
    ...(n.light.target_id?{target:point(nodes.get(n.light.target_id).matrix_world.slice(12,15))}:{})}));
  return{schema_version:1,source_sha256:manifest.source_sha256,frame:'gltf_meters_east_up_south',units:manifest.units,
    assets:{model:{url:'house-mobile.glb',bytes:delivery.model.bytes,sha256:delivery.model.sha256},
      environment:{url:'daylight.hdr',bytes:delivery.environment.bytes,sha256:delivery.environment.sha256}},
    styles:manifest.styles.map(({id,index,name,caption})=>({id,index,name,label:name,caption})),rooms,meshStates,materialFlags,
    navigation:{frame:'html_feet',camera:manifest.runtime.camera,bounds:[-60,100,-80,90],colliders,rooms},
    lighting:{recipe:lighting,sourceLights:lights,environmentRotationY:Math.PI/2,
      modernCalibration:{legacyIrradianceMultiplier:Math.PI,pointReferenceDistanceMeters:1.5,
        note:'Three r187 direct/hemi/ambient irradiance uses legacy multiplier pi; source point fixtures use inverse-square falloff calibrated at 1.5m. Native Blender watt units are not reused.'}},
    background_srgb:manifest.runtime.scene_background,fanIds:manifest.runtime.fans,
    ...(botanical?{botanicalOverrides:botanical.overrides,botanical:{version:1,blend_sha256:botanical.blend_sha256,saved_report_sha256:botanical.saved_report_sha256,modified_source_ids:Object.keys(botanical.overrides).sort()}}:{}),
    expected:{sourceMeshes:meshStates.length,triangles,originalTriangles:manifest.statistics.triangle_count,botanicalMeshes:botanical?96:0,doorClips:9,rooms:15,colliders:62,active},
    provenance:'Source scene and navigation authority: preserved original HTML. GLB and HDR copied unchanged from the verified Blender export. Room views reuse fixed verification cameras.'};
}

export async function prepareWebAssets({stage='detail'}={}){
  if(!['detail','botanical'].includes(stage))throw new Error('Asset stage must be detail or botanical.');
  const readJson=async p=>JSON.parse(await readFile(path.join(root,p),'utf8'));
  const savedBytes=await readFile(path.join(root,`build/verify/${stage}-saved-report.json`)),saved=JSON.parse(savedBytes);
  const [manifest,delivery,lighting]=await Promise.all([readJson('build/extract/manifest.json'),readJson(`build/${stage}/delivery-report.json`),readJson('config/refined-lighting.json')]);
  if(!saved.passed||!delivery.blend_sha256||saved.blend_sha256!==delivery.blend_sha256)throw new Error('Detailed assets must match the reopened, verified Blender candidate.');
  if(delivery.delivery_optimization!=='exact_bin_payload_deduplication')throw new Error('Exact delivery optimization receipt missing.');
  for(const tier of delivery.exports){
    const receipt=tier.optimization_report;
    if(!receipt)throw new Error('Missing per-tier optimization receipt.');
    const raw=await readFile(path.join(root,receipt.path));
    if(sha(raw)!==receipt.sha256||raw.length!==receipt.bytes)throw new Error('Optimization receipt changed.');
    const proof=JSON.parse(raw);
    if(!proof.validation?.passed||proof.input_sha256!==tier.unoptimized?.sha256||proof.output_sha256!==tier.sha256||
      proof.input_bytes!==tier.unoptimized?.bytes||proof.output_bytes!==tier.bytes||
      ['index_remapping','quantization','topology_changes','image_reencoding'].some(key=>proof[key]!==false))throw new Error('Delivery lossless verification failed.');
  }
  const model=delivery.exports.find(e=>e.tier==='mobile');if(!model)throw new Error('Verified mobile delivery missing.');
  const sourceModel=path.join(root,model.path),sourceHDR=path.join(root,'build/verify/daylight-environment.hdr');
  const [modelBytes,hdrBytes]=await Promise.all([readFile(sourceModel),readFile(sourceHDR)]);
  if(sha(modelBytes)!==model.sha256||modelBytes.length!==model.bytes||sha(hdrBytes)!==delivery.environment.web_sha256)throw new Error('Verified asset hash mismatch; re-export/check before staging.');
  if(JSON.stringify(delivery.lighting)!==JSON.stringify(lighting)){
    const{isDeepStrictEqual}=await import('node:util');if(!isDeepStrictEqual(delivery.lighting,lighting))throw new Error('Lighting config differs from verified export.');
  }
  const botanical=stage==='botanical'?{overrides:createBotanicalOverrides(manifest,parseGlb(modelBytes),saved),blend_sha256:delivery.blend_sha256,saved_report_sha256:sha(savedBytes)}:null;
  const metadata=createRuntimeMetadata(manifest,inspectGlb(modelBytes),lighting,{model,environment:{bytes:hdrBytes.length,sha256:sha(hdrBytes)}},botanical);
  const out=path.join(root,'web/public/assets');await mkdir(out,{recursive:true});
  await Promise.all([copyFile(sourceModel,path.join(out,'house-mobile.glb')),copyFile(sourceHDR,path.join(out,'daylight.hdr'))]);
  await writeFile(path.join(out,'scene-meta.json'),JSON.stringify(metadata)+'\n');
  console.log(JSON.stringify({output:'web/public/assets',assets:metadata.assets,expected:metadata.expected,metadata_bytes:(await readFile(path.join(out,'scene-meta.json'))).length},null,2));
  return metadata;
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  const args=process.argv.slice(2);assert.ok(args.length===0||args.length===2&&args[0]==='--stage','Use --stage detail|botanical.');
  await prepareWebAssets({stage:args[1]||'detail'});
}
