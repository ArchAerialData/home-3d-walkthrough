"""Finite geometry exceptions must not weaken the untouched scene contract."""
from copy import deepcopy
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

SPEC = importlib.util.spec_from_file_location('botanical_checker', Path(__file__).resolve().parents[1] / 'scripts/blender/check_botanical_scene.py')
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)


def manifest_fixture():
    nodes=[];counter=0
    for count in [5]+[9]*9:
        nodes.append({'source_id':f'source.mesh.{counter:06}','type':'Mesh','material_ids':[checker.BARK_MATERIAL]});counter+=1
        for _ in range(count):
            nodes.append({'source_id':f'source.mesh.{counter:06}','type':'Mesh','material_ids':[checker.LEAF_MATERIAL]});counter+=1
        nodes.append({'source_id':f'source.mesh.{counter:06}','type':'Mesh','material_ids':['other']});counter+=1
    return {'nodes':nodes}


def test_scope_is_derived_from_original_foliage_runs_and_preceding_bark():
    manifest=manifest_fixture();groups=checker.source_plant_groups(manifest)
    assert len(groups)==10 and sum(len(g['foliage_ids']) for g in groups)==86
    manifest['nodes'][0]['material_ids']=['wrong']
    with pytest.raises(ValueError,match='bark trunk'):
        checker.source_plant_groups(manifest)


def test_cannot_expand_authorized_scope_by_adding_foliage_to_manifest():
    manifest=manifest_fixture();manifest['nodes'].append({'type':'Mesh','source_id':'added','material_ids':[checker.LEAF_MATERIAL]})
    with pytest.raises(ValueError):checker.source_plant_groups(manifest)


@pytest.mark.parametrize('replacement,passed', [
    ({'min':[0,0,0],'max':[1,1,1]},True),
    ({'min':[.02,.02,.02],'max':[.98,.98,.98]},True),
    ({'min':[.04,0,0],'max':[.96,1,1]},False),
    ({'min':[-.001,0,0],'max':[1,1,1]},False),
])
def test_foliage_coverage_and_expansion_limits(replacement,passed):
    assert checker.envelope_metrics({'min':[0,0,0],'max':[1,1,1]},replacement)['passed'] is passed


def test_trunk_branches_need_containment_but_not_individual_canopy_coverage():
    source={'min':[0,0,0],'max':[10,10,10]};branch={'min':[4,0,4],'max':[6,8,6]}
    assert checker.envelope_metrics(source,branch,require_coverage=False)['passed']
    assert not checker.envelope_metrics(source,branch)['passed']


@pytest.mark.parametrize('value',[float('nan'),float('inf')])
def test_nonfinite_envelopes_fail(value):
    with pytest.raises(ValueError):checker.envelope_metrics({'min':[0,0,0],'max':[1,1,1]},{'min':[value,0,0],'max':[1,1,1]})


def test_canonical_world_ignores_stale_hidden_variant_cache():
    parent_matrix=np.eye(4);parent_matrix[0,3]=7
    parent=SimpleNamespace(name='parent',parent=None,matrix_basis=parent_matrix,matrix_world=np.eye(4))
    inverse=np.eye(4);inverse[1,3]=-2
    basis=np.eye(4);basis[2,3]=3
    obj=SimpleNamespace(name='hidden',parent=parent,matrix_parent_inverse=inverse,matrix_basis=basis,matrix_world=np.zeros((4,4)))
    assert np.array_equal(checker.canonical_matrix(obj),parent_matrix@inverse@basis)


@pytest.fixture
def transition():
    groups=[{'trunk_id':'trunk','foliage_ids':['leaf']}]
    objects={name:{'source_id':name,'matrix':[1,0,0,1]} for name in ['trunk','leaf','fixed']}
    detail={'fixed_state':{'objects':objects,'materials':{'old':{'shader':'old'}}},
        'mesh_guards':{key:{'geometry':'old'} for key in objects},
        'data_fingerprints':{'meshes':{key:'old' for key in objects},'materials':{'old':'old'}},
        'material_graphs':{'old':{'nodes':[]}},'images':{'original':{'packed_sha256':'old'}},
        'lighting_state':{'sun':2},'animations':{'doors':'old'},'layer_state':{'style':'old'},'predecessor_text_hashes':{'old':'old'}}
    before={'detail_state':detail,'helper_meshes':{'room':'old'},'detail_text_sha256':'old',
        'mesh_bindings':{key:key+'.old' for key in objects},
        'object_properties':{key:{'source_id':key,'source_style':1} for key in objects},'scene_properties':{'detail_version':1}}
    after=deepcopy(before);changes=[]
    for identity in ['trunk','leaf']:
        after['detail_state']['mesh_guards'][identity]={'geometry':'new'}
        after['detail_state']['data_fingerprints']['meshes'][identity]='new'
        after['mesh_bindings'][identity]=identity+'.new'
        after['object_properties'][identity].update(botanical_version=1,botanical_kind=identity,botanical_triangles=7,botanical_bounds_gltf_json='{}')
        changes.append({'source_id':identity,'original_mesh_name':identity+'.old','replacement_mesh_name':identity+'.new'})
    for records in [after['detail_state']['fixed_state']['materials'],after['detail_state']['material_graphs'],after['detail_state']['data_fingerprints']['materials']]:records[checker.BOTANICAL_MATERIAL]='new'
    images=['botanical.color','botanical.normal','botanical.orm']
    for name in images:after['detail_state']['images'][name]={'packed_sha256':'new'}
    after['scene_properties']['botanical_version']=1
    return before,after,changes,groups,[checker.BOTANICAL_MATERIAL],images


def test_only_declared_plant_mesh_data_and_additions_pass(transition):
    assert checker.validate_transition(*transition)==[]


@pytest.mark.parametrize('key',['lighting_state','animations','layer_state','predecessor_text_hashes'])
def test_plant_authorization_cannot_change_lights_rigs_styles_or_history(transition,key):
    transition[1]['detail_state'][key]['unauthorized']=True
    assert checker.validate_transition(*transition)


def test_plant_transforms_and_original_style_metadata_remain_exact(transition):
    transition[1]['detail_state']['fixed_state']['objects']['leaf']['matrix'][1]=.001
    assert checker.validate_transition(*transition)
    transition[1]['detail_state']['fixed_state']=deepcopy(transition[0]['detail_state']['fixed_state'])
    transition[1]['object_properties']['leaf']['source_style']=4
    assert any('metadata changed' in e for e in checker.validate_transition(*transition))


def test_untouched_mesh_uv_and_slot_changes_fail(transition):
    transition[1]['detail_state']['mesh_guards']['fixed']['uv0']='changed'
    transition[1]['detail_state']['data_fingerprints']['meshes']['fixed']='changed'
    errors=checker.validate_transition(*transition)
    assert any('protected mesh/UV' in e for e in errors) and any('material assignment' in e for e in errors)


def test_helper_geometry_and_original_material_images_remain_protected(transition):
    transition[1]['helper_meshes']['room']='changed'
    transition[1]['detail_state']['material_graphs']['old']['nodes']=['changed']
    transition[1]['detail_state']['images']['original']['packed_sha256']='changed'
    errors=checker.validate_transition(*transition)
    assert any('helper geometry' in e for e in errors)
    assert any('material_graphs' in e for e in errors) and any('images' in e for e in errors)


def test_unknown_or_duplicate_replacement_ids_fail(transition):
    transition[2].append(deepcopy(transition[2][0]))
    assert any('authorized source IDs' in e for e in checker.validate_transition(*transition))


def test_added_image_cannot_impersonate_source_capture(transition):
    transition[1]['detail_state']['images']['botanical.color']['source_image_id']='source'
    assert any('impersonates' in e for e in checker.validate_transition(*transition))
