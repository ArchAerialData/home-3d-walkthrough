/** Prove the original wall-opening trim shares visible reveal planes with walls.
 * --write-plan records the explicit source-ID plan; default mode only verifies it.
 */
import assert from 'node:assert/strict';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {Matrix4,Vector3} from 'three';

const manifest=JSON.parse(await readFile('build/extract/manifest.json'));
const sha=b=>createHash('sha256').update(b).digest('hex');
const sourceSha=sha(await readFile('reference/original-walkthrough/index.html'));
assert.equal(sourceSha,manifest.source_sha256);
const epsilon=1e-5;
function triangles(node){
  const g=node.geometry,indices=g.indices?.length?g.indices:Array.from({length:g.positions.length/3},(_,i)=>i),matrix=new Matrix4().fromArray(node.matrix_world),result=[];
  for(let q=0;q<indices.length;q+=3){
    const points=indices.slice(q,q+3).map(index=>new Vector3().fromArray(g.positions,index*3).applyMatrix4(matrix));
    const normal=new Vector3().subVectors(points[1],points[0]).cross(new Vector3().subVectors(points[2],points[0])).normalize();
    for(let axis=0;axis<3;axis++){
      const coordinates=points.map(p=>p.getComponent(axis));
      if(Math.max(...coordinates)-Math.min(...coordinates)>epsilon)continue;
      const plane=coordinates.reduce((a,b)=>a+b)/3;
      if(axis===1&&plane<.01)continue; // Floor contact is not a doorway reveal.
      result.push({index:q/3,axis,plane,normal,points:points.map(p=>p.toArray().filter((_,i)=>i!==axis))});break;
    }
  }return result;
}
const cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
function intersectionArea(subject,clip){
  let output=subject.map(p=>[...p]);const sign=Math.sign(cross(...clip));
  for(let i=0;i<3&&output.length;i++){
    const a=clip[i],b=clip[(i+1)%3],input=output;output=[];
    let previous=input.at(-1),previousDistance=sign*cross(a,b,previous);
    for(const current of input){
      const distance=sign*cross(a,b,current),inside=distance>=0,previousInside=previousDistance>=0;
      if(inside!==previousInside){const ratio=previousDistance/(previousDistance-distance);output.push(previous.map((v,j)=>v+(current[j]-v)*ratio));}
      if(inside)output.push(current);previous=current;previousDistance=distance;
    }
  }
  return Math.abs(output.reduce((sum,p,i)=>sum+p[0]*output[(i+1)%output.length][1]-p[1]*output[(i+1)%output.length][0],0))/2;
}
const walls=manifest.nodes.filter(n=>n.geometry&&n.material_ids.includes('mat.source.000037')).map(node=>({node,triangles:triangles(node)}));
const records=[];
for(const node of manifest.nodes.filter(n=>n.geometry&&n.material_ids.includes('mat.source.000038'))){
  const contacts=[];
  for(const trim of triangles(node))for(const wall of walls)for(const face of wall.triangles){
    if(trim.axis!==face.axis||Math.abs(trim.plane-face.plane)>epsilon||trim.normal.dot(face.normal)<.99999)continue;
    const area=intersectionArea(trim.points,face.points);if(area<1e-5)continue;
    contacts.push({wall_id:wall.node.source_id,trim_triangle:trim.index,wall_triangle:face.index,axis:trim.axis,
      plane_html_ft:trim.plane,plane_error_ft:Math.abs(trim.plane-face.plane),overlap_area_ft2:area});
  }
  if(contacts.length)records.push({id:node.source_id,wallIds:[...new Set(contacts.map(c=>c.wall_id))].sort(),contacts});
}
assert.ok(records.some(r=>r.id==='source.mesh.000137'&&r.wallIds.includes('source.mesh.000135')));
const plan={schema_version:1,source_sha256:sourceSha,materialId:'mat.source.000038',
  polygonOffsetFactor:-1,polygonOffsetUnits:-2,
  scope:'Only original wood opening trim with proven same-facing coplanar wall reveal triangles. No geometry, UV, texture, transform, layout or collision changes.',
  sourceIds:records.map(r=>r.id)};
const planPath='web/src/render-depth-plan.json';
if(process.argv.includes('--write-plan'))await writeFile(planPath,JSON.stringify(plan,null,2)+'\n');
else assert.deepEqual(JSON.parse(await readFile(planPath)),plan,'Depth priority plan must match proven original source surfaces.');
const report={passed:true,plan_path:planPath,plan,records,trimCount:records.length,
  wallIds:[...new Set(records.flatMap(r=>r.wallIds))].sort(),
  maximum_plane_error_m:Math.max(...records.flatMap(r=>r.contacts.map(c=>c.plane_error_ft*.3048))),
  scope:plan.scope,source_reference:'reference/original-walkthrough/index.html: wall() opening construction'};
await mkdir('build/verify',{recursive:true});await writeFile('build/verify/depth-separation.json',JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify({passed:true,trimCount:report.trimCount,wallIds:report.wallIds,sourceIds:plan.sourceIds,maximum_plane_error_m:report.maximum_plane_error_m}));
