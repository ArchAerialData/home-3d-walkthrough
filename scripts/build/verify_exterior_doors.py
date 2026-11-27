"""Independently decode the door GLB and prove binding, envelopes and apertures."""
from __future__ import annotations
import json
from pathlib import Path
import struct
import sys

REPO=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(REPO/'core'))
from walkthrough.units import blender_to_gltf


def verify(report, repo=REPO):
    raw=(repo/report['asset']['path']).read_bytes()
    magic,version,length=struct.unpack_from('<4sII',raw)
    assert magic==b'glTF' and version==2 and length==len(raw)
    json_size,json_type=struct.unpack_from('<II',raw,12)
    assert json_type==0x4E4F534A
    doc=json.loads(raw[20:20+json_size]);bin_size,bin_type=struct.unpack_from('<II',raw,20+json_size)
    assert bin_type==0x004E4942
    binary=raw[28+json_size:28+json_size+bin_size]
    def accessor(index):
        item=doc['accessors'][index];view=doc['bufferViews'][item['bufferView']]
        fmt,width={5123:('H',2),5125:('I',4),5126:('f',4)}[item['componentType']]
        components={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[item['type']]
        offset=view.get('byteOffset',0)+item.get('byteOffset',0);stride=view.get('byteStride',width*components)
        return [struct.unpack_from('<'+fmt*components,binary,offset+i*stride) for i in range(item['count'])]
    nodes=doc['nodes'];meshes={};groups={};triangles=0
    assert len(nodes)==9 and len(doc['meshes'])==6 and len(doc['materials'])==2
    assert not doc.get('animations') and not doc.get('cameras') and not doc.get('skins')
    for node in nodes:
        assert not any(key in node for key in ('matrix','translation','rotation','scale')),'Authored world positions require identity node transforms'
        assert 'source_id' not in node.get('extras',{})
        if 'mesh' not in node:
            groups[node['extras']['overlay_group_id']]=node;continue
        sid=node['extras']['overlay_id'];mesh=doc['meshes'][node['mesh']]
        assert len(mesh['primitives'])==1
        primitive=mesh['primitives'][0];positions=accessor(primitive['attributes']['POSITION'])
        indices=[item[0] for item in accessor(primitive['indices'])]
        assert len(indices)%3==0
        material=doc['materials'][primitive['material']]
        meshes[sid]={'positions':positions,'triangles':[[positions[i] for i in indices[j:j+3]] for j in range(0,len(indices),3)],
                     'material':material,'node':node}
        triangles+=len(indices)//3
    assert set(meshes)==set(report['added_overlay_ids']) and triangles==report['triangles']
    bounds_error=0
    for row in report['objects']:
        mesh=meshes[row['overlay_id']];positions=mesh['positions']
        actual={'min':[min(p[i] for p in positions) for i in range(3)],'max':[max(p[i] for p in positions) for i in range(3)]}
        error=max(abs(actual[k][i]-row['bounds'][k][i]) for k in ('min','max') for i in range(3))
        assert error<1e-6;bounds_error=max(bounds_error,error)
        assert mesh['material']['extras']['overlay_material_id']==row['material_id']
        assert len(mesh['triangles'])==row['triangles']
    def contains_xy(point, triangle):
        a,b,c=triangle;x,y=point
        denominator=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(denominator)<1e-14:return False
        u=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/denominator
        v=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/denominator
        return u>=-1e-8 and v>=-1e-8 and u+v<=1+1e-8
    checks=[]
    for door,rig in zip(report['doors'],report['rigs']):
        group=groups[rig['groupId']];extra=group['extras']
        assert extra['door_id']==rig['doorId'] and extra['source_parent_id']==rig['parentSourceId']
        assert {nodes[i]['extras']['overlay_id'] for i in group['children']}==set(rig['meshIds'])
        wood=meshes[door['mesh_ids'][0]];glass=meshes[door['mesh_ids'][1]]
        gm=glass['material'];pbr=gm['pbrMetallicRoughness']
        assert gm.get('alphaMode')=='BLEND' and gm.get('doubleSided') is True
        assert abs(pbr['baseColorFactor'][3]-.16)<1e-6 and pbr['roughnessFactor']<.1
        assert 'KHR_materials_transmission' not in gm.get('extensions',{})
        assert gm['extras']['viewer_depth_write'] is False and glass['node']['extras']['overlay_cast_shadow'] is False
        aperture=door['aperture_blender_m'];a=blender_to_gltf(aperture['min']);b=blender_to_gltf(aperture['max'])
        for x_fraction in (.1,.5,.9):
            for y_fraction in (.1,.5,.9):
                point=(a[0]+(b[0]-a[0])*x_fraction,a[1]+(b[1]-a[1])*y_fraction)
                assert not any(contains_xy(point,t) for t in wood['triangles']),'Export contains opaque centre backing'
                assert any(contains_xy(point,t) for t in glass['triangles']),'Export has missing centre glass'
        checks.append({'door_id':door['door_id'],'projected_rays':9,'no_opaque_backing':True,'transparent_glass':True,'rig_binding':True})
    return {'passed':True,'errors':[],'mesh_count':6,'group_count':3,'materials':2,'triangles':triangles,
            'max_bounds_error_m':bounds_error,'aperture_checks':checks,'asset':report['asset']}


if __name__=='__main__':
    report=json.loads((REPO/'build/caillou/exterior-doors.json').read_text())
    result=verify(report);target=REPO/'build/caillou/exterior-doors-glb-report.json'
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
