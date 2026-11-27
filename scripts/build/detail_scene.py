"""Build/check natural surface detail and losslessly optimize its delivery GLBs.

Build and --export-only never change production. After external browser checks,
--promote-verified requires a candidate/asset-bound passing browser report before
atomically replacing production with the already verified candidate.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from rebuild_baseline import find_blender
from upgrade_materials import source_digest, require_unchanged_source
from refine_scene import promote_candidate

REPO = Path(__file__).resolve().parents[2]
OUT = Path('build/detail')
TIERS = ('mobile', 'desktop')


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write_json(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=path.name+'.', suffix='.pending',
                                     mode='w', encoding='utf-8', delete=False) as stream:
        temporary = Path(stream.name)
        json.dump(record, stream, indent=2)
        stream.write('\n')
    try:
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def artifact(path, repo=REPO):
    path = path.resolve()
    digest = source_digest(path)
    if digest is None:
        raise FileNotFoundError(path)
    try:
        name = path.relative_to(repo.resolve()).as_posix()
    except ValueError:
        name = str(path)
    return {'path': name, 'bytes': path.stat().st_size, 'sha256': digest}


def generated_path(name, repo=REPO):
    path = (repo / name).resolve()
    if not path.is_relative_to((repo / 'build').resolve()):
        raise ValueError(f'Generated artifact must remain within build/: {name}')
    return path


def require_artifact(record, repo=REPO, role='Artifact'):
    path = (repo / record['path']).resolve()
    digest = source_digest(path)
    if digest is None or digest != record['sha256'] or path.stat().st_size != record['bytes']:
        raise RuntimeError(f'{role} changed or is missing: {path}')
    return path


def require_digest(path, expected, role):
    if expected is None or source_digest(path) != expected:
        raise RuntimeError(f'{role} changed during detail verification: {path}')


def validate_saved_report(saved, candidate_sha):
    if saved.get('passed') is not True or saved.get('blend_sha256') != candidate_sha or saved.get('errors', []):
        raise RuntimeError('Reopened detail check is not a passing report for these candidate bytes')


def optimize_delivery(delivery, candidate_sha, run, node, repo=REPO, prefix='detail'):
    """Keep original delivery records; replace only export path/size/hash fields."""
    if delivery.get('blend_sha256') != candidate_sha:
        raise RuntimeError('Delivery report is not bound to the checked Blender candidate')
    exports = delivery.get('exports', [])
    if len(exports) != 2 or {entry.get('tier') for entry in exports} != set(TIERS):
        raise RuntimeError('Exactly one mobile and one desktop export are required')
    result = deepcopy(delivery)
    optimization_reports = []
    for entry in result['exports']:
        tier = entry['tier']
        if 'unoptimized' in entry:
            raise RuntimeError('Expected fresh unoptimized Blender delivery; re-export before optimizing')
        source = generated_path(entry['path'], repo)
        raw = {key: entry[key] for key in ('path', 'bytes', 'sha256')}
        require_artifact(raw, repo, f'{tier} unoptimized export')
        if prefix not in {'detail', 'botanical'}:
            raise ValueError('Unknown verified delivery stage')
        output = generated_path(f'build/verify/{prefix}-{tier}-optimized.glb', repo)
        report_path = generated_path(f'build/verify/{prefix}-{tier}-optimization.json', repo)
        run([node, 'scripts/build/optimize_detail_delivery.mjs', '--input', str(source),
             '--output', str(output), '--report', str(report_path)])
        report = read_json(report_path)
        optimized = artifact(output, repo)
        if (report.get('validation', {}).get('passed') is not True
                or report.get('input_sha256') != raw['sha256']
                or report.get('input_bytes') != raw['bytes']
                or report.get('output_sha256') != optimized['sha256']
                or report.get('output_bytes') != optimized['bytes']
                or report.get('index_remapping') is not False
                or report.get('quantization') is not False
                or report.get('topology_changes') is not False
                or report.get('image_reencoding') is not False):
            raise RuntimeError(f'{tier} optimization report is not an exact passing binding')
        require_artifact(raw, repo, f'{tier} unoptimized export')
        entry['unoptimized'] = raw
        entry.update(optimized)
        entry['optimization_report'] = artifact(report_path, repo)
        optimization_reports.append(entry['optimization_report'])
    result['delivery_optimization'] = 'exact_bin_payload_deduplication'
    return result, optimization_reports


def validate_browser_report(browser, candidate_sha, delivery):
    """Require the public phone asset in-browser; check any other declared tier."""
    if (browser.get('passed') is not True or browser.get('blend_sha256') != candidate_sha
            or browser.get('browser_errors', []) or browser.get('errors', [])):
        raise RuntimeError('Browser report is not passing for this Blender candidate')
    exports = browser.get('exports', [])
    covered = [entry.get('tier') for entry in exports]
    if 'mobile' not in covered or len(set(covered)) != len(covered) or not set(covered).issubset(TIERS):
        raise RuntimeError('Browser report must cover the mobile public asset with unique recognized tiers')
    expected = {entry['tier']: entry['sha256'] for entry in delivery['exports']}
    for entry in exports:
        if entry.get('passed') is not True or entry.get('sha256') != expected[entry['tier']]:
            raise RuntimeError(f"Browser report does not match optimized {entry['tier']} bytes")


def validate_palette_report(path, candidate_sha, detail_report_path, repo=REPO):
    palette = read_json(path)
    if (palette.get('passed') is not True or palette.get('errors', [])
            or palette.get('blend_sha256') != candidate_sha
            or palette.get('detail_report_sha256') != source_digest(detail_report_path)
            or not palette.get('masters')):
        raise RuntimeError('Natural palette report is not passing for this candidate/detail recipe')
    for master in palette['masters']:
        require_digest((repo / master['path']).resolve(), master['sha256'], 'Palette master')
    return artifact(path, repo)


def validate_geometry_report(path, candidate_sha, delivery, repo=REPO):
    geometry = read_json(path)
    if geometry.get('passed') is not True or geometry.get('errors', []) or geometry.get('blend_sha256') != candidate_sha:
        raise RuntimeError('Exported geometry proof is not passing for this candidate')
    exports = geometry.get('exports', [])
    if len(exports) != 2 or {entry.get('tier') for entry in exports} != set(TIERS):
        raise RuntimeError('Exported geometry proof must cover both delivery tiers')
    for entry in exports:
        expected = next(item for item in delivery['exports'] if item['tier'] == entry['tier'])
        # A source-array proof of the raw export transfers to its optimized file
        # through the independently checked exact BIN deduplication report.
        if entry.get('passed') is not True or entry.get('sha256') not in {expected['sha256'], expected['unoptimized']['sha256']}:
            raise RuntimeError('Exported geometry proof is not bound to these raw/optimized assets')
        require_digest(generated_path(entry['path'], repo), entry['sha256'], 'Geometry-checked export')
    return artifact(path, repo)


def promote_verified(repo=REPO, browser_path=None):
    """No rebuilding during promotion: recheck all proof/artifact bindings."""
    build_path = repo / OUT / 'build-report.json'
    build_record = artifact(build_path, repo)
    receipt = read_json(build_path)
    if receipt.get('local_checks_passed') is not True:
        raise RuntimeError('No passing local detail build receipt exists')
    candidate = require_artifact(receipt['candidate'], repo, 'Candidate')
    candidate_sha = receipt['candidate']['sha256']
    target = repo / 'source/blender/house.blend'
    if candidate.resolve() == target.resolve():
        raise RuntimeError('The checked candidate is already production; promotion is unnecessary')
    if not candidate.is_relative_to((repo / 'build').resolve()):
        raise RuntimeError('Only a generated candidate under build/ may be promoted')
    require_artifact(receipt['input'], repo, 'Original input')
    for record in receipt['evidence']:
        require_artifact(record, repo, 'Build evidence')
    saved = read_json(require_artifact(receipt['saved_report'], repo, 'Saved check'))
    validate_saved_report(saved, candidate_sha)
    delivery = read_json(require_artifact(receipt['delivery_report'], repo, 'Delivery report'))
    if delivery.get('blend_sha256') != candidate_sha:
        raise RuntimeError('Delivery is no longer bound to candidate bytes')
    for entry in delivery['exports']:
        require_artifact(entry, repo, f"{entry['tier']} optimized export")
        require_artifact(entry['unoptimized'], repo, f"{entry['tier']} raw export")
        require_artifact(entry['optimization_report'], repo, 'Exact optimization proof')
    browser_path = (repo / (browser_path or 'build/verify/detail-browser-report.json')).resolve()
    browser_record = artifact(browser_path, repo)
    browser = read_json(browser_path)
    validate_browser_report(browser, candidate_sha, delivery)
    palette_record = validate_palette_report(repo / 'build/verify/detail-palette-report.json', candidate_sha,
                                             repo / OUT / 'detail-report.json', repo)
    geometry_record = validate_geometry_report(repo / 'build/verify/detail-geometry-report.json', candidate_sha, delivery, repo)
    original_sha = receipt['production_before_sha256']
    if receipt.get('predecessor_blend_sha256') != original_sha:
        raise RuntimeError('Candidate was derived from different production bytes; authoring source not replaced')
    require_unchanged_source(target, original_sha)
    backup = repo / OUT / f"previous-house.{original_sha or 'absent'}.blend"
    target.parent.mkdir(parents=True, exist_ok=True)
    # Recheck evidence immediately before the guarded staged copy/replacement.
    require_artifact(build_record, repo, 'Build receipt')
    require_artifact(browser_record, repo, 'Browser proof')
    require_artifact(palette_record, repo, 'Palette proof')
    require_artifact(geometry_record, repo, 'Geometry proof')
    for record in receipt['evidence']:
        require_artifact(record, repo, 'Build evidence')
    promote_candidate(candidate, target, backup, candidate_sha, original_sha)
    require_digest(target, candidate_sha, 'Promoted production')
    result = {'schema_version': 1, 'passed': True, 'promoted_at': datetime.now(timezone.utc).isoformat(),
              'candidate': receipt['candidate'], 'production': artifact(target, repo),
              'previous_production_sha256': original_sha, 'backup': artifact(backup, repo) if original_sha else None,
              'build_receipt': build_record, 'browser_report': browser_record,
              'palette_report': palette_record,
              'geometry_report': geometry_record,
              'delivery_report': receipt['delivery_report'], 'saved_report': receipt['saved_report']}
    write_json(repo / OUT / 'promotion-receipt.json', result)
    return result


def build_detail(args, repo=REPO):
    verify_existing = getattr(args, 'verify_existing', False)
    default_input = 'build/detail/house-detail.blend' if verify_existing else 'source/blender/house.blend'
    source = (repo / (args.input or default_input)).resolve()
    input_record = artifact(source, repo)
    target = repo / 'source/blender/house.blend'
    original_sha = source_digest(target)
    candidate = source if args.export_only or verify_existing else repo / OUT / 'house-detail.blend'
    if not args.export_only and not verify_existing and source == candidate.resolve():
        raise ValueError('Build cannot overwrite its input; use --export-only for an existing detailed candidate')
    blender = str(find_blender(args.blender))
    version = subprocess.check_output([blender, '--version'], text=True).splitlines()[0]
    if not version.startswith('Blender 5.3.'):
        raise RuntimeError(f'Pinned Blender 5.3 required: {version}')
    node = shutil.which('node')
    if not node:
        raise FileNotFoundError('Node.js is required; install the pinned repository dependencies')
    def run(command):
        subprocess.run(command, cwd=repo, check=True)
    command = [blender, '--background', str(source), '--python-exit-code', '1', '--python', 'scripts/blender/detail_scene.py']
    if args.export_only:
        command += ['--', '--export-only']
    if not verify_existing:
        run(command)
    require_artifact(input_record, repo, 'Input source')
    candidate_record = artifact(candidate, repo)
    detail_path = repo / OUT / 'detail-report.json'
    saved_path = repo / 'build/verify/detail-saved-report.json'
    check_command = [blender, '--background', str(candidate), '--python-exit-code', '1', '--python',
                     'scripts/blender/check_detail_scene.py', '--', '--detail-report', str(detail_path)]
    predecessor_record = None
    if getattr(args, 'reuse_predecessor_report', None):
        if not verify_existing:
            raise ValueError('Predecessor proof reuse is only available with --verify-existing')
        proof_path = generated_path(args.reuse_predecessor_report, repo)
        if proof_path == saved_path.resolve():
            raise ValueError('Preserve the predecessor report separately from the new saved check')
        predecessor_record = artifact(proof_path, repo)
        check_command += ['--reuse-predecessor-report', str(proof_path)]
    run(check_command)
    saved = read_json(saved_path)
    validate_saved_report(saved, candidate_record['sha256'])
    if predecessor_record:
        require_artifact(predecessor_record, repo, 'Reused predecessor evidence')
        bound = saved.get('predecessor_evidence', {})
        if (saved.get('reused_predecessor_contract') is not True
                or bound.get('sha256') != predecessor_record['sha256']
                or bound.get('blend_sha256') != candidate_record['sha256']):
            raise RuntimeError('Fresh saved check does not bind the reused predecessor evidence')
    detail_report = read_json(detail_path)
    run([sys.executable, 'scripts/build/check_detail_palette.py', '--candidate', str(candidate), '--detail-report', str(detail_path)])
    palette_record = validate_palette_report(repo / 'build/verify/detail-palette-report.json', candidate_record['sha256'], detail_path, repo)
    require_artifact(candidate_record, repo, 'Candidate')
    delivery_path = repo / OUT / 'delivery-report.json'
    raw_delivery = read_json(delivery_path)
    if verify_existing and raw_delivery.get('delivery_optimization') == 'exact_bin_payload_deduplication':
        if raw_delivery.get('blend_sha256') != candidate_record['sha256']:
            raise RuntimeError('Existing optimized delivery belongs to different candidate bytes')
        raw_delivery = read_json(repo / OUT / 'unoptimized-delivery-report.json')
    optimized, reports = optimize_delivery(raw_delivery, candidate_record['sha256'], run, node, repo)
    raw_path = repo / OUT / 'unoptimized-delivery-report.json'
    write_json(raw_path, raw_delivery)
    write_json(delivery_path, optimized)
    run([node, 'scripts/build/check_detail_geometry.mjs'])
    geometry_record = validate_geometry_report(repo / 'build/verify/detail-geometry-report.json', candidate_record['sha256'], optimized, repo)
    require_artifact(input_record, repo, 'Input source')
    require_artifact(candidate_record, repo, 'Candidate')
    require_unchanged_source(target, original_sha)
    saved_record, delivery_record = artifact(saved_path, repo), artifact(delivery_path, repo)
    evidence = [saved_record, palette_record, geometry_record, delivery_record, artifact(raw_path, repo), artifact(detail_path, repo),
                artifact(repo / 'build/extract/manifest.json', repo), *reports]
    if predecessor_record:
        evidence.append(predecessor_record)
    for entry in optimized['exports']:
        evidence.extend([entry['unoptimized'], {key: entry[key] for key in ('path', 'bytes', 'sha256')}])
    result = {'schema_version': 1, 'local_checks_passed': True, 'status': 'awaiting_browser_verification',
              'created_at': datetime.now(timezone.utc).isoformat(), 'export_only': args.export_only,
              'verify_existing': verify_existing, 'predecessor_blend_sha256': detail_report.get('predecessor_blend_sha256'),
              'reused_predecessor_report': predecessor_record,
              'input': input_record, 'production_before_sha256': original_sha, 'candidate': candidate_record,
              'saved_report': saved_record, 'palette_report': palette_record, 'geometry_report': geometry_record,
              'delivery_report': delivery_record, 'evidence': evidence,
              'browser_report_contract': {'passed': True, 'blend_sha256': candidate_record['sha256'],
                  'exports': [{'tier': entry['tier'], 'sha256': entry['sha256'], 'passed': True} for entry in optimized['exports'] if entry['tier'] == 'mobile'],
                  'browser_errors': []},
              'browser_scope': 'Public viewer uses the mobile asset on desktop and phone; desktop delivery receives exact export validation and optional browser coverage.',
              'production_changed': False}
    write_json(repo / OUT / 'build-report.json', result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', help='Existing input source; defaults to source/blender/house.blend')
    parser.add_argument('--blender')
    parser.add_argument('--export-only', action='store_true')
    parser.add_argument('--verify-existing', action='store_true', help='Reopen/check candidate and optimize existing candidate-bound exports without re-exporting')
    parser.add_argument('--reuse-predecessor-report', help='Preserved exact-candidate predecessor proof for --verify-existing; fresh detailed-state/projection/restoration checks still run')
    parser.add_argument('--promote-verified', action='store_true', help='Promote the existing checked candidate; no rebuild')
    parser.add_argument('--browser-report', help='Passing candidate/optimized-assets-bound browser report for promotion')
    args = parser.parse_args(argv)
    if args.export_only and args.verify_existing:
        parser.error('--export-only and --verify-existing are separate workflows')
    if args.reuse_predecessor_report and not args.verify_existing:
        parser.error('--reuse-predecessor-report requires --verify-existing')
    if args.promote_verified and (args.export_only or args.verify_existing or args.input or args.blender):
        parser.error('--promote-verified uses the saved build receipt, not build/export arguments')
    if args.browser_report and not args.promote_verified:
        parser.error('--browser-report is used only with --promote-verified')
    result = promote_verified(browser_path=args.browser_report) if args.promote_verified else build_detail(args)
    print(json.dumps(result, indent=2))
    if not args.promote_verified:
        print('Local detail checks passed. Browser verification is pending; production was not replaced.')


if __name__ == '__main__':
    main()
