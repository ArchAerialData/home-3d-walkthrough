/** Exact protected GLB contract plus the explicitly authorized plant geometry. */
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {Matrix4,Quaternion,Vector3} from 'three';
import {parseGlb,accessorComponentBytes} from './optimize_detail_delivery.mjs';

const REPO=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const BEFORE_SHA={mobile:'edbe483d2c1c47d0258ed64cc89acf041b57cf50de28de838b601c992cd9c8d2',desktop:'0c222e5a3c715ffdb8437aa83c8dc7c9822a168a511922e5a67478403b9319d4'};
const BEFORE_BLEND='4fb2c4cf65f62db9c126fbaa763ecddc9a1f162f432d4bf7a7e56c49e3b2df11';
const LEAF='mat.source.000030',BARK='mat.source.000029',BOTANICAL='mat.botanical.shared';
const NEW_EXTRAS=['botanical_version','botanical_kind','botanical_triangles','botanical_bounds_gltf_json'];
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const id=node=>node.extras?.source_id||`helper:${node.name}`;
const materialId=(doc,index)=>index===undefined?null:doc.json.materials[index]?.extras?.source_id;

export function sourcePlantGroups(manifest){
  const groups=[];let active=null;
  for(let i=0;i<manifest.nodes.length;i++){
    const n=manifest.nodes[i];
    if(n.type==='Mesh'&&JSON.stringify(n.material_ids)==='["mat.source.000030"]'){
      if(!active){assert.deepEqual(manifest.nodes[i-1]?.material_ids,[BARK],'Foliage run must follow original bark trunk');active={trunk_id:manifest.nodes[i-1].source_id,foliage_ids:[]};groups.push(active);}
      active.foliage_ids.push(n.source_id);
    }else active=null;
  }
  assert.deepEqual(groups.map(g=>g.foliage_ids.length).sort((a,b)=>a-b),[5,...Array(9).fill(9)],'Source plant inventory differs');
  return groups;
}

function nodeMap(doc){
  const result=new Map(doc.json.nodes.map((n,i)=>[id(n),{node:n,index:i}]));
  assert.equal(result.size,doc.json.nodes.length,'Duplicate source/helper identities');
  assert.ok(!result.has('helper:undefined'),'Unnamed helper identity');return result;
}

function accessor(doc,index){
  const a=doc.json.accessors[index];assert.ok(a,'Missing accessor');
  return{type:a.type,componentType:a.componentType,count:a.count,normalized:a.normalized||false,bytes:accessorComponentBytes(doc,index)};
}

function equalAccessor(b,bi,a,ai,label){
  const old=accessor(b,bi),next=accessor(a,ai),{bytes:ob,...om}=old,{bytes:nb,...nm}=next;
  assert.deepEqual(nm,om,`${label}: accessor shape changed`);assert.ok(nb.equals(ob),`${label}: protected component bytes changed`);
}

function indices(doc,primitive){
  if(primitive.indices===undefined)return Array.from({length:doc.json.accessors[primitive.attributes.POSITION].count},(_,i)=>i);
  const a=accessor(doc,primitive.indices);assert.equal(a.type,'SCALAR');assert.equal(a.normalized,false);
  const sizes={5121:1,5123:2,5125:4},size=sizes[a.componentType];assert.ok(size,'Triangle indices must use unsigned integers');
  return Array.from({length:a.count},(_,i)=>a.bytes.readUIntLE(i*size,size));
}

function worldMatrices(doc){
  const parents=new Map();doc.json.nodes.forEach((n,i)=>(n.children||[]).forEach(child=>{assert.ok(!parents.has(child),'Multiple node parents');parents.set(child,i);}));
  const result=new Map(),visiting=new Set();
  const matrix=index=>{
    if(result.has(index))return result.get(index);assert.ok(!visiting.has(index),'Node hierarchy cycle');visiting.add(index);
    const n=doc.json.nodes[index];assert.ok(n,'Invalid node index');
    const local=n.matrix?new Matrix4().fromArray(n.matrix):new Matrix4().compose(new Vector3().fromArray(n.translation||[0,0,0]),new Quaternion().fromArray(n.rotation||[0,0,0,1]),new Vector3().fromArray(n.scale||[1,1,1]));
    const world=parents.has(index)?new Matrix4().multiplyMatrices(matrix(parents.get(index)),local):local;
    visiting.delete(index);result.set(index,world);return world;
  };
  doc.json.nodes.forEach((_,i)=>matrix(i));return result;
}

function union(values){return{min:[0,1,2].map(i=>Math.min(...values.map(b=>b.min[i]))),max:[0,1,2].map(i=>Math.max(...values.map(b=>b.max[i])))};}
function boundsError(a,b){return Math.max(...['min','max'].flatMap(k=>[0,1,2].map(i=>Math.abs(a[k][i]-b[k][i]))));}
const toGltfBounds=b=>({min:[b.min[0],b.min[2],-b.max[1]],max:[b.max[0],b.max[2],-b.min[1]]});

export function envelopeMetrics(before,after,requireCoverage=true){
  assert.ok(['min','max'].every(k=>before[k]?.length===3&&after[k]?.length===3&&[...before[k],...after[k]].every(Number.isFinite)),'Bounds must be finite3D');
  assert.ok([0,1,2].every(i=>before.min[i]<=before.max[i]&&after.min[i]<=after.max[i]),'Inverted bounds');
  const expansion=Math.max(0,...[0,1,2].flatMap(i=>[before.min[i]-after.min[i],after.max[i]-before.max[i]]));
  const ratios=[0,1,2].map(i=>(after.max[i]-after.min[i])/(before.max[i]-before.min[i]||1));
  const coverage=[0,1,2].every(i=>after.max[i]-after.min[i]+1e-4>=(before.max[i]-before.min[i])*.95);
  return{passed:expansion<=1e-4&&(!requireCoverage||coverage),max_expansion_m:expansion,extent_ratios:ratios};
}

function meshInfo(doc,node,world){
  const mesh=doc.json.meshes[node.mesh];assert.ok(mesh,'Mesh missing');let triangles=0;const bounds=[];
  for(const p of mesh.primitives){
    assert.equal(p.mode??4,4,'Botanical/protected scene requires triangles');
    const a=accessor(doc,p.attributes.POSITION);assert.equal(a.type,'VEC3');assert.equal(a.componentType,5126);assert.equal(a.normalized,false);
    const order=indices(doc,p);assert.equal(order.length%3,0,'Incomplete triangle');triangles+=order.length/3;
    assert.ok(order.every(i=>i>=0&&i<a.count),'Triangle index outside vertex array');
    const b={min:[Infinity,Infinity,Infinity],max:[-Infinity,-Infinity,-Infinity]};
    for(let v=0;v<a.count;v++){
      const point=new Vector3(a.bytes.readFloatLE(v*12),a.bytes.readFloatLE(v*12+4),a.bytes.readFloatLE(v*12+8)).applyMatrix4(world);
      assert.ok(point.toArray().every(Number.isFinite),'Nonfinite geometry');
      point.toArray().forEach((value,i)=>{b.min[i]=Math.min(b.min[i],value);b.max[i]=Math.max(b.max[i],value);});
    }
    bounds.push(b);
  }
  return{triangles,bounds:union(bounds)};
}

function triangleTokens(doc,primitive,names){
  const attrs=names.map(name=>{const index=primitive.attributes[name];assert.notEqual(index,undefined,`Missing retained trunk ${name}`);return accessor(doc,index);});
  const order=indices(doc,primitive),tokens=new Map();
  for(let at=0;at<order.length;at+=3){
    const corners=order.slice(at,at+3).map(index=>attrs.map(a=>{const width=a.bytes.length/a.count;return a.bytes.subarray(index*width,(index+1)*width).toString('hex');}).join(':'));
    const key=[corners,corners.slice(1).concat(corners[0]),corners.slice(2).concat(corners.slice(0,2))].map(c=>c.join('|')).sort()[0];
    tokens.set(key,(tokens.get(key)||0)+1);
  }
  return tokens;
}

function retainedTrunk(before,old,after,next,label){
  assert.equal(old.primitives.length,1);assert.equal(next.primitives.length,1);
  const b=old.primitives[0],a=next.primitives[0];assert.equal(materialId(before,b.material),BARK);assert.equal(materialId(after,a.material),BARK);
  const names=Object.keys(b.attributes).sort();
  for(const name of names){const x=accessor(before,b.attributes[name]),y=accessor(after,a.attributes[name]);assert.equal(x.type,y.type);assert.equal(x.componentType,y.componentType);assert.equal(x.normalized,y.normalized);}
  const original=triangleTokens(before,b,names),candidate=triangleTokens(after,a,names);
  for(const [token,count]of original)assert.ok((candidate.get(token)||0)>=count,`${label}: original oriented trunk face/normal/UV data was changed or removed`);
  return indices(before,b).length/3;
}

function imageSignature(doc,index){
  const image=doc.json.images[index];assert.ok(image?.bufferView!==undefined,'Only embedded images supported');
  const view=doc.json.bufferViews[image.bufferView];return{mimeType:image.mimeType,sha256:sha(doc.bin.subarray(view.byteOffset||0,(view.byteOffset||0)+view.byteLength))};
}
function materialSignature(doc,material){
  const normalize=(value,key='')=>{
    if(!value||typeof value!=='object')return value;if(Array.isArray(value))return value.map(v=>normalize(v));
    const result=Object.fromEntries(Object.entries(value).map(([k,v])=>[k,normalize(v,k)]));
    if(key.endsWith('Texture')&&Number.isInteger(value.index)){
      const texture=doc.json.textures[value.index];assert.ok(texture?.source!==undefined,'Texture source missing');
      result.index={image:imageSignature(doc,texture.source),sampler:doc.json.samplers?.[texture.sampler]||{},extensions:texture.extensions};
    }
    return result;
  };return normalize(material);
}

function normalizedNode(doc,node,authorized){
  const result=structuredClone(node);if(result.mesh!==undefined)result.mesh=true;
  if(result.children)result.children=result.children.map(i=>id(doc.json.nodes[i])).sort();
  if(result.camera!==undefined)result.camera=doc.json.cameras[result.camera];
  assert.equal(result.skin,undefined,'Skinning is outside botanical scope');
  if(authorized)for(const key of NEW_EXTRAS)delete result.extras?.[key];return result;
}

export function compareBotanicalGeometry(beforeBytes,afterBytes,groups,records=[]){
  const before=parseGlb(beforeBytes),after=parseGlb(afterBytes),bn=nodeMap(before),an=nodeMap(after);
  assert.deepEqual([...an.keys()].sort(),[...bn.keys()].sort(),'Source/helper object inventory changed');
  const foliage=new Set(groups.flatMap(g=>g.foliage_ids)),trunks=new Set(groups.map(g=>g.trunk_id)),allowed=new Set([...foliage,...trunks]);
  assert.equal(allowed.size,foliage.size+trunks.size,'Duplicate/overlapping plant identities');
  const recordMap=new Map(records.map(r=>[r.source_id,r]));
  if(records.length)assert.deepEqual([...recordMap.keys()].sort(),[...allowed].sort(),'Saved botanical object inventory differs');
  const bw=worldMatrices(before),aw=worldMatrices(after),oldBounds=new Map(),newBounds=new Map();
  let protectedMeshes=0,sourceMeshes=0,sourceTriangles=0,allTriangles=0,protectedAttributes=0,retainedTrunkTriangles=0;
  const changed=[];
  for(const [identity,{node:old,index:bi}]of bn){
    const {node:node,index:ai}=an.get(identity),authorized=allowed.has(identity);
    assert.deepEqual(normalizedNode(after,node,authorized),normalizedNode(before,old,false),`${identity}: protected transform/hierarchy/object metadata changed`);
    if(old.mesh===undefined)continue;
    const oldMesh=before.json.meshes[old.mesh],newMesh=after.json.meshes[node.mesh],info=meshInfo(after,node,aw.get(ai));
    allTriangles+=info.triangles;if(old.extras?.source_id){sourceMeshes++;sourceTriangles+=info.triangles;}
    if(!authorized){
      protectedMeshes++;const {primitives:op,...om}=oldMesh,{primitives:np,...nm}=newMesh;
      assert.deepEqual(nm,om,`${identity}: protected mesh metadata changed`);assert.equal(np.length,op.length,`${identity}: protected primitive count changed`);
      op.forEach((p,i)=>{const q=np[i];assert.equal(materialId(after,q.material),materialId(before,p.material),`${identity}: protected material slot changed`);
        assert.deepEqual(Object.keys(q.attributes).sort(),Object.keys(p.attributes).sort(),`${identity}: protected attribute inventory changed`);
        for(const [name,index]of Object.entries(p.attributes)){equalAccessor(before,index,after,q.attributes[name],`${identity}/${name}`);protectedAttributes++;}
        assert.equal(q.indices===undefined,p.indices===undefined);if(p.indices!==undefined)equalAccessor(before,p.indices,after,q.indices,`${identity}/indices`);
        for(const key of ['targets','extensions','extras'])assert.deepEqual(q[key],p[key],`${identity}: protected primitive ${key} changed`);
      });continue;
    }
    assert.equal(newMesh.primitives.length,1,`${identity}: botanical object must remain one primitive`);
    const primitive=newMesh.primitives[0];assert.equal(materialId(after,primitive.material),trunks.has(identity)?BARK:BOTANICAL,`${identity}: unauthorized botanical material`);
    assert.ok(['POSITION','NORMAL','TEXCOORD_0'].every(name=>name in primitive.attributes),`${identity}: required plant attribute missing`);
    assert.ok(Object.keys(primitive.attributes).every(name=>['POSITION','NORMAL','TEXCOORD_0','TEXCOORD_1','COLOR_0'].includes(name)),`${identity}: unexpected plant attribute`);
    assert.equal(primitive.targets,undefined,'Botanical morph targets are not authorized');
    const previous=meshInfo(before,old,bw.get(bi));oldBounds.set(identity,previous.bounds);newBounds.set(identity,info.bounds);
    if(trunks.has(identity))retainedTrunkTriangles+=retainedTrunk(before,oldMesh,after,newMesh,identity);
    else assert.ok(envelopeMetrics(previous.bounds,info.bounds).passed,`${identity}: foliage envelope expansion/shrinkage exceeds limit`);
    assert.equal(node.extras?.botanical_version,1,`${identity}: botanical version metadata missing`);
    assert.equal(node.extras.botanical_triangles,info.triangles,`${identity}: triangle metadata differs`);
    assert.ok(boundsError(JSON.parse(node.extras.botanical_bounds_gltf_json),info.bounds)<=1e-4,`${identity}: runtime bounds metadata differs`);
    const record=recordMap.get(identity);
    if(record){assert.equal(info.triangles,record.triangles,`${identity}: saved triangle count differs`);assert.equal(node.extras.botanical_kind,record.kind);
      assert.ok(boundsError(toGltfBounds(record.original_bounds_world_m),previous.bounds)<=1e-4,`${identity}: saved original envelope differs`);
      assert.ok(boundsError(toGltfBounds(record.new_bounds_world_m),info.bounds)<=1e-4,`${identity}: saved new envelope differs`);}
    changed.push({source_id:identity,kind:node.extras.botanical_kind,triangles:info.triangles,original_bounds_gltf_m:previous.bounds,new_bounds_gltf_m:info.bounds});
  }
  assert.ok(allTriangles<220000,'All-scene botanical triangle budget exceeded');
  assert.equal(changed.length,allowed.size,'Authorized plant mesh missing');
  const plantRows=groups.map(group=>{
    const ids=[group.trunk_id,...group.foliage_ids],old=union(ids.map(i=>oldBounds.get(i))),next=union(ids.map(i=>newBounds.get(i))),metric=envelopeMetrics(old,next);
    assert.ok(metric.passed,`${group.trunk_id}: complete plant envelope expansion/shrinkage exceeds limit`);
    assert.ok(envelopeMetrics(old,newBounds.get(group.trunk_id),false).passed,`${group.trunk_id}: new branches exceed source plant envelope`);
    return{...group,...metric};
  });
  const oldMaterials=new Map(before.json.materials.map(m=>[m.extras?.source_id,m])),newMaterials=new Map(after.json.materials.map(m=>[m.extras?.source_id,m]));
  assert.equal(oldMaterials.size,before.json.materials.length);assert.equal(newMaterials.size,after.json.materials.length);assert.ok(!newMaterials.has(undefined));
  assert.deepEqual([...newMaterials.keys()].filter(key=>!oldMaterials.has(key)),[BOTANICAL],'Only one botanical material may be added');
  const missing=[...oldMaterials.keys()].filter(key=>!newMaterials.has(key));assert.ok(missing.every(key=>key===LEAF),'Protected material removed');
  let materialsChecked=0;
  for(const [identity,m]of oldMaterials)if(newMaterials.has(identity)){assert.deepEqual(materialSignature(after,newMaterials.get(identity)),materialSignature(before,m),`${identity}: original shader factors/texture bytes/bindings changed`);materialsChecked++;}
  const sceneSignature=doc=>doc.json.scenes.map(scene=>{const r=structuredClone(scene);if(r.extras)delete r.extras.botanical_version;r.nodes=r.nodes.map(i=>id(doc.json.nodes[i])).sort();return r;});
  assert.deepEqual(sceneSignature(after),sceneSignature(before),'Protected scene roots/metadata changed');assert.equal(after.json.scene,before.json.scene);
  assert.deepEqual(after.json.extensions?.KHR_lights_punctual,before.json.extensions?.KHR_lights_punctual,'Native lights changed');
  const clips=doc=>new Map((doc.json.animations||[]).map(c=>[c.name,c])),bc=clips(before),ac=clips(after);
  assert.equal(bc.size,before.json.animations?.length||0);assert.equal(ac.size,after.json.animations?.length||0);
  assert.deepEqual([...ac.keys()].sort(),[...bc.keys()].sort(),'Door animation inventory changed');let tracks=0;
  for(const [name,clip]of bc){
    const normalized=(doc,c)=>c.channels.map(ch=>({target:{...ch.target,node:id(doc.json.nodes[ch.target.node])},sampler:c.samplers[ch.sampler]})).sort((x,y)=>JSON.stringify(x.target).localeCompare(JSON.stringify(y.target)));
    const b=normalized(before,clip),a=normalized(after,ac.get(name));assert.equal(a.length,b.length);
    b.forEach((track,i)=>{assert.deepEqual(a[i].target,track.target,`${name}: animation target changed`);assert.equal(a[i].sampler.interpolation||'LINEAR',track.sampler.interpolation||'LINEAR');equalAccessor(before,track.sampler.input,after,a[i].sampler.input,`${name}/time`);equalAccessor(before,track.sampler.output,after,a[i].sampler.output,`${name}/keys`);tracks++;});
  }
  return{passed:true,nodes_checked:bn.size,source_meshes:sourceMeshes,protected_meshes:protectedMeshes,
    protected_original_attributes:protectedAttributes,modified_meshes:changed.length,foliage_meshes:foliage.size,trunk_meshes:trunks.size,
    retained_trunk_triangles:retainedTrunkTriangles,source_triangles:sourceTriangles,all_mesh_triangles:allTriangles,
    protected_materials_checked:materialsChecked,animation_clips_checked:bc.size,animation_tracks_checked:tracks,plant_groups:plantRows,objects:changed};
}

async function main(){
  const opts={baseline_mobile:'build/verify/detail-mobile-optimized.glb',baseline_desktop:'build/verify/detail-desktop-optimized.glb',candidate:'build/botanical/house-botanical.blend',
    manifest:'build/extract/manifest.json',saved:'build/verify/botanical-saved-report.json',stage:'build/botanical/botanical-report.json',
    delivery:'build/botanical/delivery-report.json',report:'build/verify/botanical-geometry-report.json'};
  for(let i=2;i<process.argv.length;i+=2){const key=process.argv[i].replace(/^--/,'');assert.ok(key in opts&&process.argv[i+1],`Unknown/missing option ${key}`);opts[key]=process.argv[i+1];}
  const read=filename=>readFile(path.resolve(REPO,filename));
  const baselines={mobile:await read(opts.baseline_mobile),desktop:await read(opts.baseline_desktop)},candidate=await read(opts.candidate),manifest=JSON.parse(await read(opts.manifest)),saved=JSON.parse(await read(opts.saved)),stage=JSON.parse(await read(opts.stage)),delivery=JSON.parse(await read(opts.delivery));
  for(const tier of ['mobile','desktop'])assert.equal(sha(baselines[tier]),BEFORE_SHA[tier],'Verified preceding tier GLB bytes differ');assert.equal(stage.predecessor_blend_sha256,BEFORE_BLEND);
  const hash=sha(candidate);assert.equal(saved.passed,true);assert.equal(saved.blend_sha256,hash);assert.equal(delivery.blend_sha256,hash);
  const groups=sourcePlantGroups(manifest),allowed=groups.flatMap(g=>[g.trunk_id,...g.foliage_ids]).sort();
  assert.deepEqual([...saved.botanical.modified_source_ids].sort(),allowed);assert.deepEqual([...stage.modified_source_ids].sort(),allowed);
  assert.deepEqual(delivery.exports.map(e=>e.tier).sort(),['desktop','mobile']);
  const report={schema_version:1,passed:true,errors:[],blend_sha256:hash,predecessor_blend_sha256:BEFORE_BLEND,baselines:['mobile','desktop'].map(tier=>({tier,path:opts['baseline_'+tier],sha256:BEFORE_SHA[tier]})),exports:[]};
  for(const entry of delivery.exports){
    const bytes=await read(entry.path),row={tier:entry.tier,path:entry.path,sha256:sha(bytes),passed:false};
    try{assert.equal(row.sha256,entry.sha256,'Delivery bytes differ from bound hash');Object.assign(row,compareBotanicalGeometry(baselines[entry.tier],bytes,groups,saved.botanical.objects));}
    catch(error){row.error=error.message;report.errors.push(`${entry.tier}: ${error.message}`);report.passed=false;}
    report.exports.push(row);
  }
  const output=path.resolve(REPO,opts.report);assert.ok(output.startsWith(path.join(REPO,'build')+path.sep));await mkdir(path.dirname(output),{recursive:true});await writeFile(output,JSON.stringify(report,null,2)+'\n');
  console.log(JSON.stringify({passed:report.passed,errors:report.errors,report:opts.report,exports:report.exports.map(e=>({tier:e.tier,passed:e.passed,source_triangles:e.source_triangles,modified_meshes:e.modified_meshes}))}));if(!report.passed)process.exitCode=1;
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url))await main();
