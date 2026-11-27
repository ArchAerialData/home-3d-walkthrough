"""Botanical promotion rejects stale or incomplete proofs before touching source."""
from functools import partial
import importlib.util
import json
from pathlib import Path

import pytest


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding='utf8')


@pytest.fixture
def pipeline(tmp_path, monkeypatch):
    directory = Path(__file__).resolve().parents[1] / 'scripts/build'
    monkeypatch.syspath_prepend(str(directory))
    spec = importlib.util.spec_from_file_location('botanical_build_test', directory / 'botanical_scene.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, 'REPO', tmp_path)
    monkeypatch.setattr(module, 'OUT', tmp_path / 'build/botanical')
    # Imported helper defaults belong to the real checkout; isolate every path.
    for name in ('artifact', 'require_artifact', 'validate_geometry_report', 'optimize_delivery'):
        monkeypatch.setattr(module, name, partial(getattr(module, name), repo=tmp_path))
    target = tmp_path / 'source/blender/house.blend'
    target.parent.mkdir(parents=True)
    target.write_bytes(b'current authoring source')
    candidate = tmp_path / 'build/botanical/house-botanical.blend'
    candidate.parent.mkdir(parents=True)
    candidate.write_bytes(b'verified botanical candidate')
    candidate_sha = module.source_digest(candidate)
    exports, evidence = [], []
    for tier in ('mobile', 'desktop'):
        entries = []
        for suffix, content in (('.glb', b'raw'), ('-optimized.glb', b'optimized'), ('-optimization.json', b'exact proof')):
            path = tmp_path / f'build/verify/botanical-{tier}{suffix}'
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(content + tier.encode())
            entries.append(module.artifact(path))
        raw, optimized, proof = entries
        exports.append({'tier': tier, **optimized, 'unoptimized': raw, 'optimization_report': proof})
        evidence.extend(entries)
    delivery = {'blend_sha256': candidate_sha, 'exports': exports}
    delivery_path = tmp_path / 'build/botanical/delivery-report.json'
    saved_path = tmp_path / 'build/verify/botanical-saved-report.json'
    geometry_path = tmp_path / 'build/verify/botanical-geometry-report.json'
    save(delivery_path, delivery)
    save(saved_path, {'passed': True, 'blend_sha256': candidate_sha, 'errors': []})
    save(geometry_path, {'passed': True, 'blend_sha256': candidate_sha, 'errors': [],
        'exports': [{'tier': e['tier'], **e['unoptimized'], 'passed': True} for e in exports]})
    evidence.extend(module.artifact(p) for p in (delivery_path, saved_path, geometry_path))
    receipt = {'local_checks_passed': True, 'candidate': module.artifact(candidate),
        'predecessor_blend_sha256': module.source_digest(target),
        'production_before_sha256': module.source_digest(target),
        'saved_report': module.artifact(saved_path), 'delivery_report': module.artifact(delivery_path),
        'geometry_report': module.artifact(geometry_path), 'evidence': evidence}
    receipt_path = tmp_path / 'build/botanical/build-report.json'
    save(receipt_path, receipt)
    browser_path = tmp_path / 'build/verify/botanical-browser-report.json'
    browser = {'passed': True, 'errors': [], 'browser_errors': [], 'blend_sha256': candidate_sha,
               'exports': [{'tier': 'mobile', 'sha256': exports[0]['sha256'], 'passed': True}]}
    save(browser_path, browser)
    return module, target, candidate, receipt_path, receipt, browser_path, browser, delivery


def test_verified_promotion_is_exact_and_keeps_hashed_previous_source(pipeline):
    module, target, candidate, _, receipt, browser_path, _, _ = pipeline
    old = target.read_bytes()
    module.promote(browser_path)
    assert target.read_bytes() == candidate.read_bytes()
    result = module.read_json(module.OUT / 'promotion-receipt.json')
    backup = module.REPO / result['backup']['path']
    assert receipt['predecessor_blend_sha256'] in backup.name
    assert backup.read_bytes() == old
    assert not list(module.REPO.rglob('*.pending'))


@pytest.mark.parametrize('failure', ['missing_receipt', 'failed_receipt', 'changed_candidate'])
def test_incomplete_or_changed_local_acceptance_never_mutates_production(pipeline, failure):
    module, target, candidate, receipt_path, receipt, browser_path, _, _ = pipeline
    if failure == 'missing_receipt':
        receipt_path.unlink()
    elif failure == 'failed_receipt':
        receipt['local_checks_passed'] = False
        save(receipt_path, receipt)
    else:
        candidate.write_bytes(b'edited after acceptance')
    before = target.read_bytes()
    with pytest.raises((RuntimeError, FileNotFoundError)):
        module.promote(browser_path)
    assert target.read_bytes() == before
    assert not list(module.OUT.glob('previous-house.*.blend'))
    assert not (module.OUT / 'promotion-receipt.json').exists()


@pytest.mark.parametrize('failure', ['browser_asset', 'predecessor'])
def test_browser_asset_or_predecessor_mismatch_prevents_source_replacement(pipeline, failure):
    module, target, _, receipt_path, receipt, browser_path, browser, _ = pipeline
    if failure == 'browser_asset':
        browser['exports'][0]['sha256'] = 'different browser asset'
        save(browser_path, browser)
    else:
        receipt['predecessor_blend_sha256'] = 'different authoring source'
        save(receipt_path, receipt)
    before = target.read_bytes()
    with pytest.raises(RuntimeError):
        module.promote(browser_path)
    assert target.read_bytes() == before
    assert not list(module.OUT.glob('previous-house.*.blend'))


def test_botanical_optimizer_prefix_is_isolated_and_unknown_prefix_is_rejected(pipeline):
    module, _, _, _, _, _, _, delivery = pipeline
    raw_delivery = {'blend_sha256': delivery['blend_sha256'], 'environment': {'unchanged': True},
                    'exports': [{'tier': e['tier'], **e['unoptimized']} for e in delivery['exports']]}
    commands = []
    def run(command):
        commands.append(command)
        source = Path(command[command.index('--input')+1])
        output = Path(command[command.index('--output')+1])
        proof = Path(command[command.index('--report')+1])
        assert output.name.startswith('botanical-') and proof.name.startswith('botanical-')
        output.write_bytes(source.read_bytes())
        save(proof, {'validation': {'passed': True}, 'input_sha256': module.source_digest(source),
            'input_bytes': source.stat().st_size, 'output_sha256': module.source_digest(output),
            'output_bytes': output.stat().st_size, 'index_remapping': False, 'quantization': False,
            'topology_changes': False, 'image_reencoding': False})
    optimized, proofs = module.optimize_delivery(raw_delivery, delivery['blend_sha256'], run, 'node', prefix='botanical')
    assert len(commands) == len(proofs) == 2
    assert optimized['environment'] == raw_delivery['environment']
    assert all('unoptimized' not in e for e in raw_delivery['exports'])
    for invalid in ('other', '../outside', 'botanical/mobile'):
        with pytest.raises(ValueError):
            module.optimize_delivery(raw_delivery, delivery['blend_sha256'], run, 'node', prefix=invalid)
    assert len(commands) == 2
