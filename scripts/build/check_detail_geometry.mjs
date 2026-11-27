/** Independently compare detail delivery geometry with the verified predecessor. */
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {parseGlb,accessorComponentBytes} from './optimize_detail_delivery.mjs';

const REPO=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
export const VERIFIED_REFINED_MOBILE_SHA256='890cca4878daf2b6547e59e7673e3354d738a2283a424893f99b858c057f9f4a';
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const nodeIdentity=node=>node.extras?.source_id||`helper:${node.name}`;
const materialIdentity=(doc,index)=>index===undefined?null:doc.json.materials[index]?.extras?.source_id;

function nodesByIdentity(doc){
  const entries=doc.json.nodes.map((node,index)=>[nodeIdentity(node),{node,index}]);
  const result=new Map(entries);
  assert.equal(result.size,entries.length,'Node IDs/names must be unique');
  assert.ok(!result.has('helper:undefined'),'Every helper must have an explicit identity');
  return result;
}

function accessorRecord(doc,index){
  const a=doc.json.accessors[index];
  return{componentType:a.componentType,type:a.type,count:a.count,normalized:a.normalized||false,
    bytes:accessorComponentBytes(doc,index)};
}

function sameAccessor(before,bi,after,ai,label){
  assert.notEqual(ai,undefined,`${label}: accessor removed`);
  const b=accessorRecord(before,bi),a=accessorRecord(after,ai);
  assert.equal(a.componentType,b.componentType,`${label}: component storage changed`);
  assert.equal(a.type,b.type,`${label}: accessor shape changed`);
  assert.equal(a.count,b.count,`${label}: accessor count changed`);
  assert.equal(a.normalized,b.normalized,`${label}: normalization changed`);
  assert.ok(a.bytes.equals(b.bytes),`${label}: decoded component bytes changed`);
}

function normalizedNode(doc,node){
  const n=structuredClone(node);
  if(n.mesh!==undefined)n.mesh=true;
  if(n.children)n.children=n.children.map(index=>nodeIdentity(doc.json.nodes[index])).sort();
  if(n.camera!==undefined)n.camera=doc.json.cameras[n.camera];
  assert.equal(n.skin,undefined,'Skinned source meshes require an explicit comparison contract');
  return n;
}

/** Index/layout remapping is allowed; every existing decoded component remains
 * bit-identical. New UV1 is independently checked against the authored affine
 * transform, accounting for glTF's V=1-v conversion. */
export function compareDetailGeometry(beforeBytes,afterBytes,addedUV=[]){
  const before=parseGlb(beforeBytes),after=parseGlb(afterBytes);
  const oldNodes=nodesByIdentity(before),newNodes=nodesByIdentity(after);
  assert.deepEqual([...newNodes.keys()].sort(),[...oldNodes.keys()].sort(),'Node inventory changed');
  const allowedUV=new Map(addedUV.map(item=>[item.source_id,item]));
  assert.equal(allowedUV.size,addedUV.length,'Duplicate declared UV1 source ID');
  const actualUV=new Set();let sourceMeshes=0,meshes=0,primitives=0,attributes=0,indices=0,triangles=0,sourceTriangles=0,maxUVError=0;
  for(const [identity,{node:old}]of oldNodes){
    const node=newNodes.get(identity).node;
    assert.deepEqual(normalizedNode(after,node),normalizedNode(before,old),`${identity}: transform/hierarchy/helper metadata changed`);
    if(old.mesh===undefined)continue;
    meshes++;if(old.extras?.source_id)sourceMeshes++;
    const om=before.json.meshes[old.mesh],nm=after.json.meshes[node.mesh];
    const {primitives:op,...oldMeta}=om,{primitives:np,...newMeta}=nm;
    assert.deepEqual(newMeta,oldMeta,`${identity}: mesh metadata/weights changed`);
    assert.equal(np.length,op.length,`${identity}: primitive/slot count changed`);
    for(let p=0;p<op.length;p++){
      primitives++;const a=np[p],b=op[p],label=`${identity}/primitive${p}`;
      assert.equal(a.mode??4,b.mode??4,`${label}: primitive mode changed`);
      assert.equal(materialIdentity(after,a.material),materialIdentity(before,b.material),`${label}: material slot identity changed`);
      assert.deepEqual(a.targets,b.targets,`${label}: morph targets changed`);
      assert.deepEqual(a.extensions,b.extensions,`${label}: primitive extension changed`);
      assert.deepEqual(a.extras,b.extras,`${label}: primitive metadata changed`);
      for(const [name,index]of Object.entries(b.attributes)){
        sameAccessor(before,index,after,a.attributes[name],`${label}/${name}`);attributes++;
      }
      const additions=Object.keys(a.attributes).filter(name=>!(name in b.attributes));
      assert.ok(additions.every(name=>name==='TEXCOORD_1'&&allowedUV.has(identity)),`${label}: undeclared attribute added`);
      if(additions.includes('TEXCOORD_1')){
        actualUV.add(identity);
        const uv0=accessorRecord(after,a.attributes.TEXCOORD_0),uv1=accessorRecord(after,a.attributes.TEXCOORD_1),rule=allowedUV.get(identity);
        assert.equal(uv1.type,'VEC2');assert.equal(uv1.componentType,5126);assert.equal(uv1.normalized,false);assert.equal(uv1.count,uv0.count);
        assert.equal(uv0.type,'VEC2');assert.equal(uv0.componentType,5126);
        assert.ok(rule.scale?.length===2&&rule.offset?.length===2,'Declared UV1 affine map required');
        for(let v=0;v<uv0.count;v++)for(let axis=0;axis<2;axis++){
          const base=uv0.bytes.readFloatLE(v*8+axis*4),actual=uv1.bytes.readFloatLE(v*8+axis*4);
          const expected=axis===0?base*rule.scale[0]+rule.offset[0]:1-((1-base)*rule.scale[1]+rule.offset[1]);
          assert.ok(Number.isFinite(actual)&&Number.isFinite(expected),`${label}: nonfinite UV1`);
          maxUVError=Math.max(maxUVError,Math.abs(actual-expected));
          assert.ok(Math.abs(actual-expected)<=2e-5,`${label}: UV1 differs from declared affine map`);
        }
      }
      assert.equal(a.indices===undefined,b.indices===undefined,`${label}: indexed topology changed`);
      if(b.indices!==undefined){sameAccessor(before,b.indices,after,a.indices,`${label}/indices`);indices++;}
      if((b.mode??4)===4){const count=(b.indices===undefined?before.json.accessors[b.attributes.POSITION].count:before.json.accessors[b.indices].count)/3;triangles+=count;if(old.extras?.source_id)sourceTriangles+=count;}
    }
  }
  assert.deepEqual([...actualUV].sort(),[...allowedUV.keys()].sort(),'UV1 addition inventory differs');
  const normalizeScenes=doc=>doc.json.scenes.map(scene=>{
    const value=structuredClone(scene);if(value.extras)delete value.extras.detail_version;
    value.nodes=value.nodes.map(index=>nodeIdentity(doc.json.nodes[index])).sort();return value;
  });
  assert.deepEqual(normalizeScenes(after),normalizeScenes(before),'Scene roots/protected metadata changed');
  assert.equal(after.json.scene,before.json.scene,'Default scene changed');
  assert.deepEqual(after.json.extensions?.KHR_lights_punctual,before.json.extensions?.KHR_lights_punctual,'Lights changed');
  const oldClips=new Map((before.json.animations||[]).map(clip=>[clip.name,clip]));
  const newClips=new Map((after.json.animations||[]).map(clip=>[clip.name,clip]));
  assert.equal(oldClips.size,before.json.animations?.length||0,'Duplicate previous clip names');
  assert.equal(newClips.size,after.json.animations?.length||0,'Duplicate detail clip names');
  assert.deepEqual([...newClips.keys()].sort(),[...oldClips.keys()].sort(),'Animation clip inventory changed');
  let animationTracks=0;
  for(const [name,old]of oldClips){
    const next=newClips.get(name),tracks=doc=>clip=>clip.channels.map(channel=>{
      const sampler=clip.samplers[channel.sampler];
      return{node:nodeIdentity(doc.json.nodes[channel.target.node]),path:channel.target.path,
        interpolation:sampler.interpolation||'LINEAR',input:sampler.input,output:sampler.output};
    }).sort((a,b)=>`${a.node}/${a.path}`.localeCompare(`${b.node}/${b.path}`));
    const ot=tracks(before)(old),nt=tracks(after)(next);
    assert.equal(nt.length,ot.length,`${name}: animation track count changed`);
    for(let i=0;i<ot.length;i++){
      const {input:oi,output:oo,...om}=ot[i],{input:ni,output:no,...nm}=nt[i];
      assert.deepEqual(nm,om,`${name}: animation target/interpolation changed`);
      sameAccessor(before,oi,after,ni,`${name}/times`);sameAccessor(before,oo,after,no,`${name}/values`);animationTracks++;
    }
  }
  return{passed:true,nodes_checked:oldNodes.size,source_meshes_checked:sourceMeshes,all_meshes_checked:meshes,
    primitives_checked:primitives,original_attributes_checked:attributes,index_arrays_checked:indices,
    all_mesh_triangles:triangles,source_mesh_triangles:sourceTriangles,added_uv1_meshes:actualUV.size,max_uv1_affine_error:maxUVError,
    existing_geometry_max_error:0,animation_clips_checked:oldClips.size,animation_tracks_checked:animationTracks};
}

async function main(){
  const opts={baseline:'build/verify/refined-mobile.glb',candidate:'build/detail/house-detail.blend',
    detail:'build/detail/detail-report.json',delivery:'build/detail/delivery-report.json',output:'build/verify/detail-geometry-report.json'};
  for(let i=2;i<process.argv.length;i+=2){const key=process.argv[i].replace(/^--/,'');assert.ok(key in opts&&process.argv[i+1],`Unknown/missing option: ${key}`);opts[key]=process.argv[i+1];}
  const read=filename=>readFile(path.resolve(REPO,filename));
  const baseline=await read(opts.baseline),candidate=await read(opts.candidate),stage=JSON.parse(await read(opts.detail)),delivery=JSON.parse(await read(opts.delivery));
  const report={schema_version:1,passed:true,errors:[],blend_sha256:sha(candidate),
    baseline:{path:opts.baseline,sha256:sha(baseline),required_sha256:VERIFIED_REFINED_MOBILE_SHA256},exports:[]};
  assert.equal(sha(baseline),VERIFIED_REFINED_MOBILE_SHA256,'Previous geometry reference hash differs from verified refined mobile');
  assert.equal(delivery.blend_sha256,report.blend_sha256,'Delivery belongs to a different candidate');
  assert.deepEqual(delivery.exports.map(e=>e.tier).sort(),['desktop','mobile'],'Both delivery tiers required');
  for(const entry of delivery.exports){
    const raw=entry.unoptimized||entry,bytes=await read(raw.path),result={tier:entry.tier,path:raw.path,sha256:sha(bytes),passed:false};
    try{assert.equal(result.sha256,raw.sha256,'Raw delivery bytes differ from bound hash');Object.assign(result,compareDetailGeometry(baseline,bytes,stage.added_uv_layers));}
    catch(error){result.error=error.message;report.errors.push(`${entry.tier}: ${error.message}`);report.passed=false;}
    report.exports.push(result);
  }
  const output=path.resolve(REPO,opts.output);assert.ok(output.startsWith(path.join(REPO,'build')+path.sep),'Report must remain under build/');
  await mkdir(path.dirname(output),{recursive:true});await writeFile(output,JSON.stringify(report,null,2)+'\n');
  console.log(JSON.stringify(report));if(!report.passed)process.exitCode=1;
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url))await main();
