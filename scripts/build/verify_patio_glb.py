"""Independent, renderer-free patio GLB inventory/geometry/bounds checks."""
from pathlib import Path
import json
import math
import struct

ROOT=Path(__file__).resolve().parents[2]


def verify():
    data=(ROOT/'build/patio/patio-photo-assets.glb').read_bytes()
    magic,version,size=struct.unpack_from('<4sII',data)
    assert magic==b'glTF' and version==2 and size==len(data)
    length,kind=struct.unpack_from('<II',data,12);assert kind==0x4e4f534a
    doc=json.loads(data[20:20+length]);binary_start=20+length+8
    binary=data[binary_start:]
    report=json.loads((ROOT/'build/patio/report.json').read_text())
    expected={r['id']:r for r in report['objects']}
    actual={n['name']:n for n in doc['nodes'] if 'mesh' in n}
    assert set(actual)==set(expected),'Exported inventory differs'
    totals=0;max_error=0
    for name,node in actual.items():
        assert 'matrix' not in node and 'translation' not in node and 'rotation' not in node and 'scale' not in node
        points=[];triangles=0
        for prim in doc['meshes'][node['mesh']]['primitives']:
            assert prim.get('mode',4)==4
            accessor=doc['accessors'][prim['attributes']['POSITION']]
            assert accessor['componentType']==5126 and accessor['type']=='VEC3'
            bv=doc['bufferViews'][accessor['bufferView']]
            offset=bv.get('byteOffset',0)+accessor.get('byteOffset',0)
            stride=bv.get('byteStride',12)
            pp=[struct.unpack_from('<fff',binary,offset+i*stride) for i in range(accessor['count'])]
            assert all(math.isfinite(v) for p in pp for v in p)
            points+=pp
            indices=doc['accessors'][prim['indices']];ibv=doc['bufferViews'][indices['bufferView']]
            fmt={5121:'B',5123:'H',5125:'I'}[indices['componentType']]
            ii=struct.unpack_from('<'+fmt*indices['count'],binary,ibv.get('byteOffset',0)+indices.get('byteOffset',0))
            assert max(ii)<len(pp) and indices['count']%3==0
            triangles+=indices['count']//3
            assert 'TEXCOORD_0' in prim['attributes']
        row=expected[name];assert triangles==row['triangles'],name+' triangle count differs'
        lo,hi=row['bounds_m'];expected_bounds=[[lo[0],lo[2],-hi[1]],[hi[0],hi[2],-lo[1]]]
        measured=[[min(p[a] for p in points) for a in range(3)],[max(p[a] for p in points) for a in range(3)]]
        error=max(abs(a-b) for aa,bb in zip(expected_bounds,measured) for a,b in zip(aa,bb))
        assert error<.00001,(name,error);max_error=max(error,max_error);totals+=triangles
    assert totals==report['triangles']
    assert all('bufferView' in im and 'uri' not in im for im in doc['images'])
    result={'passed':True,'objects':len(actual),'triangles':totals,'max_bounds_error_m':max_error,'embedded_images':len(doc['images']),'bytes':len(data)}
    (ROOT/'build/patio/glb-verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':verify()
