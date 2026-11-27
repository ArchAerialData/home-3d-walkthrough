"""Source-anchored natural surface and registered relief planning (no bpy)."""
from __future__ import annotations
import math
from .units import FT_TO_M

NATURAL_MATERIALS = {'mat.source.000024': 'grass', 'mat.source.000029': 'bark', 'mat.source.000030': 'foliage'}
REGISTERED_TEXTURES = {'oak': 'wood', 'block': 'masonry', 'deck': 'wood'}

def vegetation_uv_scale(role, bounds, tile_m):
    """Scale the original sphere/cylinder UVs; retain their seam and orientation.

    Source bounds are HTML feet. Horizontal circumference and vertical span
    give a consistent surface scale for the large tree and small indoor plants.
    Whole horizontal repeats keep the original seam periodic.
    """
    if role not in ('foliage', 'bark') or not math.isfinite(tile_m) or tile_m <= 0:
        raise ValueError('A vegetation role and positive physical tile size are required')
    size = [(b-a)*FT_TO_M for a,b in zip(bounds['min'], bounds['max'])]
    if len(size) != 3 or any(not math.isfinite(v) or v < 0 for v in size):
        raise ValueError('Invalid source bounds')
    circumference = math.pi * (size[0]+size[2])*.5
    u = max(1, round(circumference/tile_m))
    # Sphere V spans a half-circumference; cylinder V spans its straight height.
    v = max(.025, size[1] * (math.pi*.5 if role == 'foliage' else 1) / tile_m)
    return [u, v]

def build_detail_plan(manifest, material_plan, natural_sources):
    records=[]
    for material in material_plan['materials']:
        identity=material['source_id']
        keys=material.get('source_texture_keys',{}).get('map',[])
        if identity in NATURAL_MATERIALS:
            role=NATURAL_MATERIALS[identity]
            if role not in natural_sources: raise ValueError(f'Missing licensed surface: {role}')
            records.append({'source_id':identity,'role':role,'kind':'natural',
                'uv_layer':'detail.surface' if role!='grass' else None,
                'source_node_ids':material['source_node_ids']})
        elif len(set(keys)&set(REGISTERED_TEXTURES)):
            key=next(k for k in keys if k in REGISTERED_TEXTURES)
            records.append({'source_id':identity,'role':key,'kind':'registered_relief',
                'uv_layer':None,'source_node_ids':material['source_node_ids']})
    if set(NATURAL_MATERIALS)-{r['source_id'] for r in records}:
        raise ValueError('Missing original natural material identities')
    for record in records:
        record['normal_strength']=.72 if record['role']=='foliage' else .85 if record['role']=='grass' else 1.0
        record['roughness_factor']=1.0
        record['metallic_factor']=0.0
    return {'version':1,'source_sha256':manifest['source_sha256'],'materials':records,
        'sources':natural_sources,'geometry_changes':False,'source_uv0_changes':False,
        'source_material_assignments_changed':False,
        'mobile':{'natural_color':512,'natural_normal':512,'natural_orm':256,
                  'registered_normal':512,'registered_orm':256,'texture_ceiling_mib':128}}
