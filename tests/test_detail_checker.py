"""Adversarial tests for the detail stage's material/UV-only allowlist."""
from copy import deepcopy
import importlib.util
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location('detail_checker', Path(__file__).resolve().parents[1] / 'scripts/blender/check_detail_scene.py')
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)


def node(name, kind, inputs=None):
    return {'name': name, 'type': kind, 'inputs': inputs or {}, 'outputs': {}, 'properties': {}, 'parent': None}


@pytest.fixture
def stage():
    graph = {'nodes': [node('Surface', 'ShaderNodeBsdfPrincipled', {'Base Color': [1, 1, 1, 1], 'Roughness': .6, 'Normal': [0, 0, 0], 'Alpha': 1}),
                       node('Output', 'ShaderNodeOutputMaterial')],
             'links': [['Surface', 'BSDF', 'Output', 'Surface']], 'has_animation': False}
    before = {'fixed_state': {'objects': {'mesh': {'matrix': [1, 0, 0, 1]}},
                             'materials': {'mat': {'name': 'mat', 'properties': {'alpha': 1}, 'node_tree_sha256': 'old'}}},
              'lighting_state': {'sun': 2}, 'animations': {'door': [0, 90]}, 'layer_state': {'A': True},
              'predecessor_text_hashes': {'scene.refinement.json': 'unchanged'}, 'data_fingerprints': {},
              'material_graphs': {'mat': graph}, 'images': {},
              'mesh_guards': {'mesh': {'geometry_without_uv_sha256': 'unchanged', 'active_uv_index': 0,
                                      'uv_layers': [{'name': 'UVMap', 'sha256': 'old', 'count': 3, 'active_render': True, 'active_clone': True}]}}}
    expected = deepcopy(before)
    expected['material_graphs']['mat']['nodes'].append(node('detail.normal', 'ShaderNodeNormalMap', {'Strength': .85}))
    expected['material_graphs']['mat']['links'].append(['detail.normal', 'Normal', 'Surface', 'Normal'])
    expected['material_graphs']['mat']['links'].sort()
    expected['fixed_state']['materials']['mat']['node_tree_sha256'] = 'new'
    expected['mesh_guards']['mesh']['uv_layers'].append({'name': 'detail.surface', 'sha256': 'new', 'count': 3, 'active_render': False, 'active_clone': False})
    changes = [{'source_id': 'mat', 'added_node_names': ['detail.normal'], 'original_links': deepcopy(graph['links'])}]
    uvs = [{'source_id': 'mesh', 'name': 'detail.surface'}]
    return before, expected, changes, uvs


def test_only_declared_graph_and_uv1_additions_pass(stage):
    assert checker.validate_transition(*stage) == []


@pytest.mark.parametrize('key', ['lighting_state', 'animations', 'layer_state', 'predecessor_text_hashes'])
def test_expected_snapshot_cannot_authorize_protected_change(stage, key):
    stage[1][key]['unapproved'] = True
    assert checker.validate_transition(*stage)


def test_mesh_motion_is_rejected(stage):
    stage[1]['fixed_state']['objects']['mesh']['matrix'][1] = .001
    assert any('fixed_state.objects' in e for e in checker.validate_transition(*stage))


@pytest.mark.parametrize('edit', ['normals', 'slot', 'uv0', 'render_uv', 'active_uv', 'uv_clone'])
def test_geometry_slots_and_original_uv_remain_protected(stage, edit):
    mesh = stage[1]['mesh_guards']['mesh']
    if edit in ('normals', 'slot'):
        mesh['geometry_without_uv_sha256'] = edit
    elif edit == 'uv0':
        mesh['uv_layers'][0]['sha256'] = 'different'
    elif edit == 'render_uv':
        mesh['uv_layers'][1]['active_render'] = True
    elif edit == 'active_uv':
        mesh['active_uv_index'] = 1
    else:
        mesh['uv_layers'][1]['active_clone'] = True
    assert checker.validate_transition(*stage)


def test_recorded_roughness_default_is_allowed(stage):
    stage[1]['material_graphs']['mat']['nodes'][0]['inputs']['Roughness'] = 1
    stage[2][0]['original_defaults'] = [{'node_name': 'Surface', 'socket_identifier': 'Roughness', 'value': .6}]
    assert checker.validate_transition(*stage) == []


@pytest.mark.parametrize('socket', ['Alpha', 'Displacement', 'Unknown'])
def test_recorded_defaults_cannot_authorize_protected_inputs(stage, socket):
    stage[2][0]['original_defaults'] = [{'node_name': 'Surface', 'socket_identifier': socket, 'value': 1}]
    assert checker.validate_transition(*stage)


def test_original_graph_record_cannot_rewrite_predecessor(stage):
    stage[2][0]['original_links'] = []
    assert any('frozen predecessor' in e for e in checker.validate_transition(*stage))


def test_detail_node_cannot_enter_alpha(stage):
    stage[1]['material_graphs']['mat']['links'].append(['detail.normal', 'Normal', 'Surface', 'Alpha'])
    assert any('protected predecessor branch' in e for e in checker.validate_transition(*stage))


def test_original_image_used_by_alpha_cannot_be_replaced(stage):
    image_node = node('Color', 'ShaderNodeTexImage')
    image_node['image'] = {'name': 'original', 'sha256': 'old'}
    links = [['Color', 'Color', 'Surface', 'Base Color'], ['Color', 'Alpha', 'Surface', 'Alpha']]
    for state in stage[:2]:
        graph = state['material_graphs']['mat']
        graph['nodes'].append(deepcopy(image_node))
        graph['links'] = sorted(graph['links'] + links)
    stage[1]['material_graphs']['mat']['nodes'][-1]['image'] = {'name': 'detail.color', 'sha256': 'new'}
    stage[2][0]['original_links'] = deepcopy(stage[0]['material_graphs']['mat']['links'])
    stage[2][0]['original_images'] = [{'node_name': 'Color', 'image_name': 'original'}]
    assert any('opacity' in e for e in checker.validate_transition(*stage))


def test_old_image_content_must_remain_retained(stage):
    stage[0]['images']['old'] = {'packed_sha256': 'original'}
    stage[1]['images']['old'] = {'packed_sha256': 'changed'}
    assert any('retained predecessor image' in e for e in checker.validate_transition(*stage))


def test_new_image_cannot_impersonate_old_pbr_profile(stage):
    stage[1]['images']['detail.normal'] = {'packed_sha256': 'new', 'pbr_profile': 'wood'}
    assert any('impersonates' in e for e in checker.validate_transition(*stage))


def test_undeclared_second_material_change_is_rejected(stage):
    for state in stage[:2]:
        state['material_graphs']['untouched'] = deepcopy(state['material_graphs']['mat'])
        state['fixed_state']['materials']['untouched'] = deepcopy(state['fixed_state']['materials']['mat'])
    assert any('untouched: undeclared' in e for e in checker.validate_transition(*stage))


def test_unlisted_uv1_is_rejected(stage):
    assert any('UV layer inventory' in e for e in checker.validate_transition(*stage[:3], []))


def test_natural_palette_compares_in_linear_space():
    import numpy as np
    color = np.ones((2, 2, 4)); color[:, :, :3] = .5
    target = ((.5 + .055) / 1.055) ** 2.4
    assert checker.natural_palette_metrics(color, original_linear_color=[target] * 3)['passed']
    # Treating an sRGB code as linear is a material gamma error, not tolerance.
    assert not checker.natural_palette_metrics(color, original_linear_color=[.5] * 3)['passed']


def test_natural_palette_rejects_transparency_and_mean_shift():
    import numpy as np
    original = np.ones((2, 2, 4)); original[:, :, :3] = .5
    changed = original.copy(); changed[0, 0, 3] = .99
    assert not checker.natural_palette_metrics(changed, original)['passed']
    changed = original.copy(); changed[:, :, 1] += .02
    assert not checker.natural_palette_metrics(changed, original)['passed']


def test_natural_palette_allows_detail_with_preserved_linear_mean():
    import numpy as np
    linear = np.array([.1, .3]).reshape(1, 2, 1)
    image = np.ones((1, 2, 4))
    image[:, :, :3] = 1.055 * linear ** (1 / 2.4) - .055
    assert checker.natural_palette_metrics(image, original_linear_color=[.2] * 3)['passed']


def proof_fixture():
    return {'passed': False, 'errors': ['Validation failed to restore the detailed in-memory state'],
            'blend_sha256': 'candidate', 'source_sha256': 'source',
            'previous_refinement_contract': {'passed': True, 'errors': [], 'source_sha256': 'source',
                                             'previous_material_contract': {'passed': True}}}


def test_reuses_only_completed_predecessor_on_exact_candidate_and_source():
    proof = proof_fixture()
    assert checker.validate_predecessor_proof(proof, 'candidate', 'source') == proof['previous_refinement_contract']
    with pytest.raises(ValueError, match='exact candidate'):
        checker.validate_predecessor_proof(proof, 'different', 'source')
    with pytest.raises(ValueError, match='exact candidate'):
        checker.validate_predecessor_proof(proof, 'candidate', 'different')


@pytest.mark.parametrize('mutation', ['extra_error', 'incomplete_predecessor', 'failed_geometry', 'unknown_failure'])
def test_predecessor_reuse_never_bypasses_another_failure(mutation):
    proof = proof_fixture()
    if mutation == 'extra_error':
        proof['errors'].append('Geometry changed')
    elif mutation == 'incomplete_predecessor':
        proof['previous_refinement_contract']['passed'] = False
    elif mutation == 'failed_geometry':
        proof['previous_refinement_contract']['previous_material_contract']['passed'] = False
    else:
        proof['errors'] = ['Some other failure']
    with pytest.raises(ValueError):
        checker.validate_predecessor_proof(proof, 'candidate', 'source')


def test_diagnostics_name_exact_nested_difference_and_keep_a_bound():
    assert checker.state_differences({'nodes': [{'value': 1}]}, {'nodes': [{'value': 2}]}) == [
        {'path': '/nodes/0/value', 'expected': 1, 'actual': 2}]
    assert len(checker.state_differences([1, 2], [3, 4], limit=1)) == 1
