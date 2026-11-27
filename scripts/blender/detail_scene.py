"""Add surface detail to the verified production source, preserving scene content."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy
import numpy as np

REPO=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(REPO/'core'),str(Path(__file__).parent)]
from walkthrough.detail import build_detail_plan,vegetation_uv_scale
from prepare_scene import configure_layers,embed,write_json
from upgrade_materials import principled,find_image
from refined_maps import pixels
from detail_maps import natural_maps,registered_maps
from refine_scene import export_refined

def material_change(mat):
    return {'source_id':mat['source_id'],'added_node_names':[],
        'original_links':[[l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier] for l in mat.node_tree.links],
        'original_defaults':[],'original_images':[]}

def remember_default(change,node,socket):
    value=node.inputs[socket].default_value
    change['original_defaults'].append({'node_name':node.name,'socket_identifier':node.inputs[socket].identifier,
        'value':float(value) if isinstance(value,(int,float)) else list(value)})

def attach(mat,record,maps,change):
    tree=mat.node_tree;shader=principled(mat)
    def new(kind,name):
        node=tree.nodes.new(kind);node.name='detail.'+name
        change['added_node_names'].append(node.name);return node
    base=find_image(shader.inputs['Base Color'])
    if record['uv_layer']:
        uv=new('ShaderNodeUVMap','surface_uv');uv.uv_map=record['uv_layer'];vector=uv.outputs['UV']
    elif base and base.inputs['Vector'].is_linked:
        vector=base.inputs['Vector'].links[0].from_socket
    else:
        uv=new('ShaderNodeTexCoord','source_uv0');vector=uv.outputs['UV']
    for socket in ('Normal','Roughness'):
        for link in list(shader.inputs[socket].links):tree.links.remove(link)
    normal_tex=new('ShaderNodeTexImage','normal');normal_tex.image=maps['normal'];tree.links.new(vector,normal_tex.inputs['Vector'])
    normal=new('ShaderNodeNormalMap','tangent_normal');normal.uv_map=record['uv_layer'] or ''
    normal.inputs['Strength'].default_value=record['normal_strength']
    tree.links.new(normal_tex.outputs['Color'],normal.inputs['Color']);tree.links.new(normal.outputs['Normal'],shader.inputs['Normal'])
    orm=new('ShaderNodeTexImage','orm');orm.image=maps['orm'];tree.links.new(vector,orm.inputs['Vector'])
    split=new('ShaderNodeSeparateColor','orm_channels');split.mode='RGB';tree.links.new(orm.outputs['Color'],split.inputs['Color'])
    remember_default(change,shader,'Roughness');shader.inputs['Roughness'].default_value=record['roughness_factor']
    tree.links.new(split.outputs['Green'],shader.inputs['Roughness'])
    if record['kind']=='natural':
        if base:
            change['original_images'].append({'node_name':base.name,'image_name':base.image.name})
            base.image.use_fake_user=True;base.image=maps['color']
        else:
            tex=new('ShaderNodeTexImage','color');tex.image=maps['color'];tree.links.new(vector,tex.inputs['Vector'])
            remember_default(change,shader,'Base Color');shader.inputs['Base Color'].default_value=(1,1,1,1)
            tree.links.new(tex.outputs['Color'],shader.inputs['Base Color'])

def add_uv_layers(plan,manifest):
    source={n['source_id']:n for n in manifest['nodes']}
    objects={o.get('source_id'):o for o in bpy.data.objects if o.get('source_id')}
    records=[]
    for record in plan['materials']:
        if not record['uv_layer']:continue
        for identity in record['source_node_ids']:
            mesh=objects[identity].data
            if len(mesh.uv_layers)!=1:raise ValueError(f'Expected only original UV0: {identity}')
            active=mesh.uv_layers.active_index; render=[l.active_render for l in mesh.uv_layers];clone=[l.active_clone for l in mesh.uv_layers]
            scale=vegetation_uv_scale(record['role'],source[identity]['bounds_world'],plan['sources'][record['role']]['tile_m'])
            original=np.empty(len(mesh.loops)*2,dtype=np.float32);mesh.uv_layers[0].data.foreach_get('uv',original)
            derived=original.reshape(-1,2)*np.asarray(scale)
            layer=mesh.uv_layers.new(name=record['uv_layer']);layer.data.foreach_set('uv',derived.astype(np.float32).ravel())
            mesh.uv_layers.active_index=active
            for i,value in enumerate(render):mesh.uv_layers[i].active_render=value
            for i,value in enumerate(clone):mesh.uv_layers[i].active_clone=value
            layer.active_render=False
            layer.active_clone=False
            records.append({'source_id':identity,'name':layer.name,'scale':scale,'offset':[0,0]})
    return records

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--export-only',action='store_true');parser.add_argument('--skip-export',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if bpy.app.version[:2]!=(5,3):raise ValueError('Pinned Blender5.3 required')
    manifest=json.loads((REPO/'build/extract/manifest.json').read_text())
    if args.export_only:
        report=json.loads(bpy.data.texts['scene.detail.json'].as_string())
    else:
        if bpy.data.texts.get('scene.detail.json'):raise ValueError('Already detailed; use --export-only')
        from check_refined_scene import check as check_previous
        from check_detail_scene import capture_detail_state
        source_hash=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
        prior_path=REPO/'build/verify/refined-saved-report.json'
        prior=json.loads(prior_path.read_text()) if prior_path.exists() else {}
        if not(prior.get('passed') and prior.get('blend_sha256')==source_hash):
            previous=check_previous(manifest)
            if not previous['passed']:raise RuntimeError(previous['errors'])
        else:
            print('Reusing passed predecessor proof for identical source SHA256',flush=True)
        configure_layers(manifest)
        before=capture_detail_state()
        sources=json.loads((REPO/'config/natural-detail-sources.json').read_text())
        plan=build_detail_plan(manifest,json.loads(bpy.data.texts['scene.material-upgrade.json'].as_string())['plan'],sources)
        materials={m.get('source_id'):m for m in bpy.data.materials if m.get('source_id')}
        changes=[];files=[];cache={}
        for record in plan['materials']:
            mat=materials[record['source_id']];shader=principled(mat);base=find_image(shader.inputs['Base Color'])
            key=record['role']
            print('Detailing '+mat.name,flush=True)
            if key not in cache:
                if record['kind']=='natural':
                    maps,created=natural_maps(REPO,key,sources[key],base_color=shader.inputs['Base Color'].default_value,
                        reference=pixels(base.image) if base else None)
                else:
                    if base is None:raise ValueError('Registered relief requires original image')
                    maps,created=registered_maps(REPO,key,base.image)
                cache[key]=maps;files.extend(created)
            change=material_change(mat);attach(mat,record,cache[key],change);changes.append(change)
        uv_layers=add_uv_layers(plan,manifest)
        configure_layers(manifest)
        report={'schema_version':1,'source_sha256':manifest['source_sha256'],'predecessor_blend_sha256':source_hash,
            'plan':plan,'before':before,'expected':capture_detail_state(),'changes':changes,'added_uv_layers':uv_layers,'files':files}
        embed('scene.detail.json',report);bpy.context.scene['detail_version']=1
        output=REPO/'build/detail/house-detail.blend';output.parent.mkdir(parents=True,exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)
    write_json(REPO/'build/detail/detail-report.json',report)
    if not args.skip_export:
        export_refined(json.loads(bpy.data.texts['scene.refinement.json'].as_string()),'build/detail','detail')
        delivery_path=REPO/'build/detail/delivery-report.json'
        delivery=json.loads(delivery_path.read_text())
        delivery['blend_sha256']=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
        delivery['detail_version']=1
        write_json(delivery_path,delivery)
    print(json.dumps({'materials':len(report['changes']),'new_uv_layers':len(report['added_uv_layers']),'maps':len(report['files'])}),flush=True)

if __name__=='__main__':main()
