"""Detail stage promotion binds the candidate, delivery and external browser proof."""
import importlib.util
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.fixture
def detail_build(monkeypatch):
    directory = Path(__file__).resolve().parents[1] / 'scripts/build'
    monkeypatch.syspath_prepend(str(directory))
    spec = importlib.util.spec_from_file_location('detail_build_cli', directory / 'detail_scene.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding='utf8')


def fixture(module, repo):
    target = repo / 'source/blender/house.blend'
    target.parent.mkdir(parents=True)
    target.write_bytes(b'previous production')
    candidate = repo / 'build/detail/house-detail.blend'
    candidate.parent.mkdir(parents=True)
    candidate.write_bytes(b'checked candidate')
    candidate_record = module.artifact(candidate, repo)
    exports, evidence = [], []
    for tier in module.TIERS:
        raw = repo / f'build/verify/detail-{tier}.glb'
        raw.parent.mkdir(exist_ok=True)
        raw.write_bytes(('raw '+tier).encode())
        optimized = repo / f'build/verify/detail-{tier}-optimized.glb'
        optimized.write_bytes(('optimized '+tier).encode())
        proof = repo / f'build/verify/detail-{tier}-optimization.json'
        save(proof, {'validation': {'passed': True}})
        entry = {'tier': tier, **module.artifact(optimized, repo),
                 'unoptimized': module.artifact(raw, repo), 'optimization_report': module.artifact(proof, repo)}
        exports.append(entry)
        evidence.extend([module.artifact(raw, repo), module.artifact(optimized, repo), module.artifact(proof, repo)])
    delivery = {'blend_sha256': candidate_record['sha256'], 'exports': exports}
    save(repo / 'build/verify/detail-geometry-report.json', {'passed': True, 'blend_sha256': candidate_record['sha256'], 'errors': [],
        'exports': [{'tier': entry['tier'], **entry['unoptimized'], 'passed': True} for entry in exports]})
    delivery_path = repo / 'build/detail/delivery-report.json'
    saved_path = repo / 'build/verify/detail-saved-report.json'
    detail_path = repo / 'build/detail/detail-report.json'
    save(detail_path, {'unchanged': 'detail recipe'})
    master = repo / 'assets/textures/baked/detail/color.png'
    master.parent.mkdir(parents=True)
    master.write_bytes(b'palette checked color master')
    save(repo / 'build/verify/detail-palette-report.json', {'passed': True, 'blend_sha256': candidate_record['sha256'],
        'detail_report_sha256': module.source_digest(detail_path), 'errors': [],
        'masters': [{'path': str(master.relative_to(repo)), 'sha256': module.source_digest(master)}]})
    save(delivery_path, delivery)
    save(saved_path, {'passed': True, 'blend_sha256': candidate_record['sha256'], 'errors': []})
    receipt = {'local_checks_passed': True, 'candidate': candidate_record,
               'input': module.artifact(target, repo), 'production_before_sha256': module.source_digest(target),
               'predecessor_blend_sha256': module.source_digest(target),
               'saved_report': module.artifact(saved_path, repo), 'delivery_report': module.artifact(delivery_path, repo),
               'evidence': [module.artifact(saved_path, repo), module.artifact(delivery_path, repo), *evidence]}
    save(repo / 'build/detail/build-report.json', receipt)
    browser = {'passed': True, 'blend_sha256': candidate_record['sha256'], 'browser_errors': [],
               'exports': [{'tier': 'mobile', 'sha256': exports[0]['sha256'], 'passed': True}]}
    save(repo / 'build/verify/detail-browser-report.json', browser)
    return target, candidate, receipt, browser, delivery


def test_separate_promotion_uses_exact_candidate_and_retains_hashed_backup(detail_build, tmp_path):
    target, candidate, receipt, _, _ = fixture(detail_build, tmp_path)
    result = detail_build.promote_verified(tmp_path)
    assert target.read_bytes() == candidate.read_bytes() == b'checked candidate'
    assert (tmp_path / result['backup']['path']).read_bytes() == b'previous production'
    assert result['production']['sha256'] == receipt['candidate']['sha256']
    assert result['browser_report']['sha256']
    assert not list(tmp_path.rglob('*.pending'))


@pytest.mark.parametrize('change', ['candidate', 'production', 'optimized', 'raw', 'saved', 'proof'])
def test_changed_candidate_source_or_evidence_blocks_promotion(detail_build, tmp_path, change):
    target, candidate, _, _, delivery = fixture(detail_build, tmp_path)
    paths = {'candidate': candidate, 'production': target,
             'optimized': tmp_path / delivery['exports'][0]['path'],
             'raw': tmp_path / delivery['exports'][0]['unoptimized']['path'],
             'saved': tmp_path / 'build/verify/detail-saved-report.json',
             'proof': tmp_path / delivery['exports'][0]['optimization_report']['path']}
    paths[change].write_bytes(b'changed after verification')
    before = target.read_bytes()
    with pytest.raises(RuntimeError, match='changed|missing'):
        detail_build.promote_verified(tmp_path)
    assert target.read_bytes() == before
    assert not list((tmp_path / 'build/detail').glob('previous-house.*.blend'))


@pytest.mark.parametrize('change', ['candidate_hash', 'asset_hash', 'failed', 'browser_error', 'missing_mobile', 'duplicate_tier'])
def test_browser_proof_must_pass_for_exact_public_asset(detail_build, tmp_path, change):
    target, _, _, browser, _ = fixture(detail_build, tmp_path)
    if change == 'candidate_hash':
        browser['blend_sha256'] = 'wrong'
    elif change == 'asset_hash':
        browser['exports'][0]['sha256'] = 'wrong'
    elif change == 'failed':
        browser['passed'] = False
    elif change == 'browser_error':
        browser['browser_errors'] = ['Shader failed']
    elif change == 'missing_mobile':
        browser['exports'] = []
    else:
        browser['exports'].append(browser['exports'][0])
    save(tmp_path / 'build/verify/detail-browser-report.json', browser)
    with pytest.raises(RuntimeError, match='Browser'):
        detail_build.promote_verified(tmp_path)
    assert target.read_bytes() == b'previous production'


def test_concurrent_production_edit_during_staging_is_retained(detail_build, tmp_path, monkeypatch):
    target, _, _, _, _ = fixture(detail_build, tmp_path)
    real_copy = detail_build.shutil.copy2
    def concurrent_copy(source, destination, *args, **kwargs):
        result = real_copy(source, destination, *args, **kwargs)
        if str(destination).endswith('.pending'):
            target.write_bytes(b'new authoring edit')
        return result
    monkeypatch.setattr(detail_build.shutil, 'copy2', concurrent_copy)
    with pytest.raises(RuntimeError, match='Production source changed'):
        detail_build.promote_verified(tmp_path)
    assert target.read_bytes() == b'new authoring edit'
    assert not list(tmp_path.rglob('*.pending'))


def test_older_candidate_cannot_overwrite_source_changed_before_receipt(detail_build, tmp_path):
    target, _, receipt, _, _ = fixture(detail_build, tmp_path)
    receipt['predecessor_blend_sha256'] = 'older authoring revision'
    save(tmp_path / 'build/detail/build-report.json', receipt)
    with pytest.raises(RuntimeError, match='derived from different production'):
        detail_build.promote_verified(tmp_path)
    assert target.read_bytes() == b'previous production'


def test_changed_palette_master_blocks_promotion(detail_build, tmp_path):
    target, _, _, _, _ = fixture(detail_build, tmp_path)
    (tmp_path / 'assets/textures/baked/detail/color.png').write_bytes(b'changed color master')
    with pytest.raises(RuntimeError, match='Palette master changed'):
        detail_build.promote_verified(tmp_path)
    assert target.read_bytes() == b'previous production'


def test_geometry_proof_must_identify_the_raw_or_optimized_exports(detail_build, tmp_path):
    target, _, _, _, _ = fixture(detail_build, tmp_path)
    path = tmp_path / 'build/verify/detail-geometry-report.json'
    proof = detail_build.read_json(path)
    proof['exports'][0]['sha256'] = 'different exported geometry'
    save(path, proof)
    with pytest.raises(RuntimeError, match='geometry proof is not bound'):
        detail_build.promote_verified(tmp_path)
    assert target.read_bytes() == b'previous production'


def test_export_only_detects_input_mutation_before_accepting_outputs(detail_build, tmp_path, monkeypatch):
    source = tmp_path / 'source/blender/house.blend'
    source.parent.mkdir(parents=True)
    source.write_bytes(b'authoring source')
    monkeypatch.setattr(detail_build, 'find_blender', lambda _: Path('blender'))
    monkeypatch.setattr(detail_build.subprocess, 'check_output', lambda *a, **k: 'Blender 5.3.0\n')
    monkeypatch.setattr(detail_build.shutil, 'which', lambda _: 'node')
    monkeypatch.setattr(detail_build.subprocess, 'run', lambda *a, **k: source.write_bytes(b'unexpected mutation'))
    with pytest.raises(RuntimeError, match='Input source changed'):
        detail_build.build_detail(SimpleNamespace(input=None, blender=None, export_only=True), tmp_path)
    assert not (tmp_path / 'build/detail/build-report.json').exists()


def test_optimization_requires_candidate_binding_and_both_tiers(detail_build):
    with pytest.raises(RuntimeError, match='bound'):
        detail_build.optimize_delivery({'blend_sha256': 'wrong'}, 'expected', None, None)
    with pytest.raises(RuntimeError, match='mobile and one desktop'):
        detail_build.optimize_delivery({'blend_sha256': 'expected', 'exports': []}, 'expected', None, None)


@pytest.mark.parametrize('bad_proof', [False, True])
def test_delivery_rewrite_preserves_texture_metadata_and_requires_exact_proof(detail_build, tmp_path, bad_proof):
    exports = []
    for tier in detail_build.TIERS:
        raw = tmp_path / f'build/verify/detail-{tier}.glb'
        raw.parent.mkdir(parents=True, exist_ok=True)
        raw.write_bytes(('raw '+tier).encode())
        exports.append({'tier': tier, **detail_build.artifact(raw, tmp_path),
                        'textures': [{'profile': 'foliage', 'channel': 'normal', 'sha256': 'protected-texture'}]})
    delivery = {'blend_sha256': 'candidate', 'exports': exports, 'environment': {'sha256': 'protected-hdr'}}
    unchanged = deepcopy(delivery)
    def run(command):
        source = Path(command[command.index('--input')+1])
        output = Path(command[command.index('--output')+1])
        report = Path(command[command.index('--report')+1])
        output.write_bytes(b'optimized')
        save(report, {'validation': {'passed': True}, 'input_sha256': detail_build.source_digest(source),
                      'input_bytes': source.stat().st_size, 'output_sha256': 'wrong' if bad_proof else detail_build.source_digest(output),
                      'output_bytes': output.stat().st_size, 'index_remapping': False, 'quantization': False,
                      'topology_changes': False, 'image_reencoding': False})
    if bad_proof:
        with pytest.raises(RuntimeError, match='exact passing binding'):
            detail_build.optimize_delivery(delivery, 'candidate', run, 'node', tmp_path)
    else:
        result, proofs = detail_build.optimize_delivery(delivery, 'candidate', run, 'node', tmp_path)
        assert len(proofs) == 2
        assert result['environment'] == unchanged['environment']
        for old, new in zip(unchanged['exports'], result['exports']):
            assert new['textures'] == old['textures']
            assert new['unoptimized'] == {key: old[key] for key in ('path', 'bytes', 'sha256')}
            assert new['path'].endswith('-optimized.glb')
    assert delivery == unchanged


def test_promotion_cannot_be_combined_with_build_or_export_arguments(detail_build):
    with pytest.raises(SystemExit):
        detail_build.main(['--promote-verified', '--export-only'])


@pytest.mark.parametrize('change', ['wrong_proof_hash', 'not_reused', 'changed_proof'])
def test_reused_predecessor_must_remain_immutable_and_be_bound_by_fresh_check(detail_build, tmp_path, monkeypatch, change):
    candidate = tmp_path / 'build/detail/house-detail.blend'
    candidate.parent.mkdir(parents=True)
    candidate.write_bytes(b'checked candidate')
    proof = tmp_path / 'build/verify/previous-check.json'
    save(proof, {'previous_refinement_contract': {'passed': True}})
    initial_sha = detail_build.source_digest(proof)
    monkeypatch.setattr(detail_build, 'find_blender', lambda _: Path('blender'))
    monkeypatch.setattr(detail_build.subprocess, 'check_output', lambda *a, **k: 'Blender 5.3.0\n')
    monkeypatch.setattr(detail_build.shutil, 'which', lambda _: 'node')
    def run(command, **kwargs):
        assert command[-2:] == ['--reuse-predecessor-report', str(proof.resolve())]
        save(tmp_path / 'build/verify/detail-saved-report.json', {
            'passed': True, 'errors': [], 'blend_sha256': detail_build.source_digest(candidate),
            'reused_predecessor_contract': change != 'not_reused',
            'predecessor_evidence': {'sha256': 'wrong' if change == 'wrong_proof_hash' else initial_sha,
                                     'blend_sha256': detail_build.source_digest(candidate)}})
        if change == 'changed_proof':
            proof.write_bytes(b'changed during check')
    monkeypatch.setattr(detail_build.subprocess, 'run', run)
    args = SimpleNamespace(input=str(candidate), blender=None, export_only=False,
                           verify_existing=True, reuse_predecessor_report=str(proof))
    with pytest.raises(RuntimeError, match='Reused predecessor evidence changed|does not bind'):
        detail_build.build_detail(args, tmp_path)
    assert not (tmp_path / 'build/detail/build-report.json').exists()


def test_predecessor_reuse_is_explicit_existing_candidate_workflow(detail_build):
    with pytest.raises(SystemExit):
        detail_build.main(['--reuse-predecessor-report', 'old-check.json'])
