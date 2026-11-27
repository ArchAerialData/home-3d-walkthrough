"""Replace authorized plant blobs with real leaf/branch geometry in Blender5.3."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector

REPO=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(REPO/'core'),str(Path(__file__).parent)]
from walkthrough.botany import generate_canopy,generate_branch
from prepare_scene import configure_layers,embed,write_json,source_objects
from botanical_maps import create_maps,create_material
from refine_scene import export_refined
from check_botanical_scene import capture_botanical_state


def bounds(points):
    a=np.asarray(points,dtype=np.float64)
    return {'min':a.min(axis=0).tolist(),'max':a.max(axis=0).tolist()}


def world_bounds(obj):
    matrix=canonical_world(obj)
    return bounds([list(matrix@v.co) for v in obj.data.vertices])


def canonical_world(obj):
    """Excluded staging layers may have stale dependency-graph world caches."""
    if obj.parent is None:return obj.matrix_basis.copy()
    return canonical_world(obj.parent)@obj.matrix_parent_inverse@obj.matrix_basis


def gltf_bounds(value):
    a,b=value['min'],value['max']
    return {'min':[a[0],a[2],-b[1]],'max':[b[0],b[2],-a[1]]}


def groups_from_manifest(manifest):
    leaves=sorted(n['source_id'] for n in manifest['nodes'] if n.get('material_ids')==['mat.source.000030'])
    runs=[]
    for identity in leaves:
        number=int(identity.rsplit('.',1)[1])
        if not runs or number!=int(runs[-1][-1].rsplit('.',1)[1])+1:runs.append([])
        runs[-1].append(identity)
    result=[]
    for ids in runs:
        result.append({'trunk_id':f'source.mesh.{int(ids[0].rsplit(".",1)[1])-1:06}', 'foliage_ids':ids})
    if sorted(map(len,runs))!=[5]+[9]*9:raise ValueError('Expected one tree and nine houseplants')
    return result


def fitted_canopy(obj,generated,original_bounds):
    matrix=canonical_world(obj)
    world=np.asarray([list(matrix@Vector(v)) for v in generated['vertices']],dtype=np.float64)
    lo,hi=world.min(axis=0),world.max(axis=0)
    target_lo=np.asarray(original_bounds['min']);target_hi=np.asarray(original_bounds['max'])
    center=(target_lo+target_hi)*.5;scale=(target_hi-target_lo)*.99/(hi-lo)
    fitted=center+(world-(hi+lo)*.5)*scale
    inverse=matrix.inverted()
    generated['vertices']=[list(inverse@Vector(v)) for v in fitted]
    origin=generated['metrics']['branch_origin']
    point=np.asarray(matrix@Vector(origin))
    attached=center+(point-(hi+lo)*.5)*scale
    generated['attachment_world_m']=attached.tolist()


def leaf_mesh(obj,generated,material):
    old=obj.data;old.use_fake_user=True
    mesh=bpy.data.meshes.new('mesh.botanical.'+obj['source_id'].rsplit('.',1)[1])
    mesh.from_pydata(generated['vertices'],[],generated['faces']);mesh.materials.append(material)
    mesh.update()
    uv=mesh.uv_layers.new(name='botanical.surface')
    # Each geometric blade uses a coherent leaf color variant; branches use bark.
    vertex_kinds={v:kind for face,kind in zip(generated['faces'],generated['material_indices']) for v in face}
    variants={}
    for index,leaf in enumerate(generated.get('leaf_ranges',[])):
        start=leaf['vertex_start'];count=leaf['vertex_count']
        variants.update({v:index%3 for v in range(start,start+count)})
    for loop in mesh.loops:
        u,v=generated['uvs'][loop.vertex_index]
        k=3 if vertex_kinds[loop.vertex_index] else variants.get(loop.vertex_index,1)
        uv.data[loop.index].uv=((k+.015+max(0,min(1,u))*.97)/4,.008+max(0,min(1,v))*.984)
    for p in mesh.polygons:p.use_smooth=True
    for key in old.keys():mesh[key]=old[key]
    obj.data=mesh
    return old


def append_branches(obj,group,attachments):
    old=obj.data;old.use_fake_user=True
    vertices=[list(v.co) for v in old.vertices]; faces=[list(p.vertices) for p in old.polygons]
    old_normals=[list(n.vector) for n in old.corner_normals]
    new_uv=[]
    old_world=world_bounds(obj);center=(Vector(old_world['min'])+Vector(old_world['max']))*.5
    lower=Vector((center.x,center.y,old_world['min'][2]))
    upper=Vector((center.x,center.y,old_world['max'][2]))
    height=upper.z-lower.z;tree=len(group['foliage_ids'])==5
    inverse=canonical_world(obj).inverted()
    # Branches meet the untouched original trunk below its original upper cap.
    for index,identity in enumerate(group['foliage_ids']):
        target=Vector(attachments[identity]); start=lower.lerp(upper,.64+.27*(index/max(1,len(group['foliage_ids'])-1)))
        elbow=start.lerp(target,.52);elbow.z+=height*(.10 if tree else .025)
        radius=(.10 if tree else .0085)*(1-.35*index/len(group['foliage_ids']))
        # Generate in world meters for realistic thickness, then retain object frame.
        addition=generate_branch([list(start),list(elbow),list(target)],[radius,radius*.57,radius*.20],sides=7 if tree else 5)
        offset=len(vertices);vertices.extend(list(inverse@Vector(v)) for v in addition['vertices'])
        faces.extend([v+offset for v in face] for face in addition['faces'])
        new_uv.extend(addition['uvs'][v] for face in addition['faces'] for v in face)
    mesh=bpy.data.meshes.new('mesh.botanical.'+obj['source_id'].rsplit('.',1)[1])
    mesh.from_pydata(vertices,[],faces)
    for mat in old.materials:mesh.materials.append(mat)
    mesh.update()
    for i,p in enumerate(mesh.polygons):
        p.use_smooth=old.polygons[i].use_smooth if i<len(old.polygons) else True
        p.material_index=old.polygons[i].material_index if i<len(old.polygons) else 0
    for previous in old.uv_layers:
        layer=mesh.uv_layers.new(name=previous.name)
        for i,datum in enumerate(previous.data):layer.data[i].uv=datum.uv
        for i,pair in enumerate(new_uv,start=len(old.loops)):layer.data[i].uv=pair
        layer.active_render=previous.active_render;layer.active_clone=previous.active_clone
    mesh.uv_layers.active_index=old.uv_layers.active_index
    mesh.update()
    normals=[list(n.vector) for n in mesh.corner_normals]
    normals[:len(old_normals)]=old_normals
    mesh.normals_split_custom_set(normals)
    # Preserve Blender's encoded corner normals as well as their decoded vectors.
    # Re-encoding decoded vectors can change the packed short representation.
    if old.attributes.get('custom_normal'):
        previous=old.attributes['custom_normal'];current=mesh.attributes['custom_normal']
        for i,datum in enumerate(previous.data):current.data[i].value=datum.value
        mesh.update()
    for key in old.keys():mesh[key]=old[key]
    obj.data=mesh
    return old


def record_change(obj,old,kind,original_bounds,metrics=None):
    obj.data.calc_loop_triangles();triangles=len(obj.data.loop_triangles);new_bounds=world_bounds(obj)
    obj['botanical_version']=1;obj['botanical_kind']=kind;obj['botanical_triangles']=triangles
    obj['botanical_bounds_gltf_json']=json.dumps(gltf_bounds(new_bounds),separators=(',',':'))
    return {'source_id':obj['source_id'],'kind':kind,'original_mesh_name':old.name,
        'replacement_mesh_name':obj.data.name,'original_bounds_world_m':original_bounds,
        'new_bounds_world_m':new_bounds,'material_ids':[m.get('source_id',m.name) for m in obj.data.materials],
        'triangles':triangles,'metrics':metrics or {}}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export-only',action='store_true');parser.add_argument('--skip-export',action='store_true')
    parser.add_argument('--refresh-atlas',action='store_true',help='Regenerate only the new botanical atlas on an existing candidate')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if bpy.app.version[:2]!=(5,3):raise ValueError('Blender5.3 required')
    manifest=json.loads((REPO/'build/extract/manifest.json').read_text())
    if args.export_only or args.refresh_atlas:
        report=json.loads(bpy.data.texts['scene.botanical.json'].as_string())
        if args.refresh_atlas:
            maps,files=create_maps(REPO,reuse=True)
            report['files']=files;report['atlas_revision']=2
            report['expected']=capture_botanical_state()
            embed('scene.botanical.json',report)
            bpy.ops.wm.save_as_mainfile(filepath=str(REPO/'build/botanical/house-botanical.blend'),compress=True)
    else:
        if bpy.data.texts.get('scene.botanical.json'):raise ValueError('Already botanical; use export-only')
        predecessor=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
        saved=json.loads((REPO/'build/verify/detail-saved-report.json').read_text())
        if not saved['passed'] or saved['blend_sha256']!=predecessor:raise ValueError('Input must match verified detailed source')
        configure_layers(manifest);bpy.context.scene.frame_set(30);bpy.context.view_layer.update()
        before=capture_botanical_state();objects=source_objects();groups=groups_from_manifest(manifest)
        original={identity:world_bounds(objects[identity]) for group in groups for identity in [group['trunk_id'],*group['foliage_ids']]}
        for group in groups:
            all_bounds=[original[i] for i in [group['trunk_id'],*group['foliage_ids']]]
            group['original_bounds_world_m']=bounds([b[s] for b in all_bounds for s in ('min','max')])
            trunk=objects[group['trunk_id']]
            if [m.get('source_id') for m in trunk.data.materials]!=['mat.source.000029']:raise ValueError('Unknown trunk identity')
        maps,files=create_maps(REPO);material=create_material(maps)
        changes=[];attachments={}
        for group in groups:
            kind='tree' if len(group['foliage_ids'])==5 else 'indoor'
            for identity in group['foliage_ids']:
                obj=objects[identity];local=bounds([list(v.co) for v in obj.data.vertices])
                generated=generate_canopy(local['min'],local['max'],kind,int(identity.rsplit('.',1)[1]))
                fitted_canopy(obj,generated,original[identity]);attachments[identity]=generated['attachment_world_m']
                old=leaf_mesh(obj,generated,material)
                changes.append(record_change(obj,old,kind,original[identity],generated['metrics']))
            identity=group['trunk_id'];obj=objects[identity]
            old=append_branches(obj,group,attachments)
            changes.append(record_change(obj,old,'trunk',original[identity]))
            print('Rebuilt plant '+identity,flush=True)
        bpy.context.scene['botanical_version']=1;configure_layers(manifest)
        report={'schema_version':1,'source_sha256':manifest['source_sha256'],'predecessor_blend_sha256':predecessor,
            'before':before,'expected':capture_botanical_state(),'changes':changes,'plant_groups':groups,
            'added_material_ids':['mat.botanical.shared'],'added_image_names':[m.name for m in maps.values()],
            'files':files,'modified_source_ids':sorted(c['source_id'] for c in changes)}
        embed('scene.botanical.json',report)
        target=REPO/'build/botanical/house-botanical.blend';target.parent.mkdir(parents=True,exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    write_json(REPO/'build/botanical/botanical-report.json',report)
    if not args.skip_export:
        export_refined(json.loads(bpy.data.texts['scene.refinement.json'].as_string()),'build/botanical','botanical')
        path=REPO/'build/botanical/delivery-report.json';delivery=json.loads(path.read_text())
        delivery['blend_sha256']=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest();delivery['botanical_version']=1
        write_json(path,delivery)
    print(json.dumps({'changed_source_meshes':len(report['changes']),'plants':len(report['plant_groups'])}),flush=True)


if __name__=='__main__':main()
