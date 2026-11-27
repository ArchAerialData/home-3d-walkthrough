"""Read-only, candidate-bound check of natural color masters against source colors.

The saved Blender checker separately binds these exact master bytes and the
immutable predecessor state into the candidate. This command avoids reopening
Blender when only the independent decoded color/alpha proof is needed.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('detail_checker', REPO / 'scripts/blender/check_detail_scene.py')
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def rgba(path):
    with Image.open(path) as image:
        return np.asarray(image.convert('RGBA'), dtype=np.float64) / 255


def check(candidate, detail_path, manifest_path):
    stage = json.loads(detail_path.read_text())
    manifest = json.loads(manifest_path.read_text())
    errors, masters = [], []
    source_path = REPO / 'reference/original-walkthrough/index.html'
    if stage['source_sha256'] != manifest['source_sha256'] or digest(source_path) != manifest['source_sha256']:
        errors.append('Original HTML identity differs between source, extraction and detail stage')
    materials = {m['source_id']: m for m in manifest['materials']}
    textures = {t['source_id']: t for t in manifest['textures']}
    images = {i['source_id']: i for i in manifest['images']}
    files = {(f['role'], f['channel']): f for f in stage['files']}
    for record in stage['plan']['materials']:
        if record['kind'] != 'natural':
            continue
        identity, role = record['source_id'], record['role']
        file = files[(role, 'color')]
        path = (REPO / file['path']).resolve()
        if not path.is_relative_to((REPO / 'assets/textures/baked/natural_detail').resolve()):
            raise ValueError('Natural master path must remain under its asset folder')
        actual_sha = digest(path)
        if actual_sha != file['sha256']:
            errors.append(f'{role}: master differs from saved detail report')
        graph = stage['before']['material_graphs'][identity]
        shader = next(n for n in graph['nodes'] if n['type'] == 'ShaderNodeBsdfPrincipled')
        original_rgba, original_sha = None, None
        texture_id = materials[identity].get('maps', {}).get('map')
        if texture_id:
            image = images[textures[texture_id]['image_id']]
            original_path = manifest_path.parent / image['path']
            original_sha = digest(original_path)
            if original_sha != image['sha256']:
                errors.append(f'{role}: retained original PNG differs from source extraction')
            original_rgba = rgba(original_path)
        metrics = checker.natural_palette_metrics(rgba(path), original_rgba, shader['inputs']['Base Color'][:3])
        masters.append({'source_id': identity, 'role': role, 'path': file['path'],
                        'sha256': actual_sha, 'source_image_sha256': original_sha, **metrics})
        if not metrics['passed']:
            errors.append(f'{role}: natural color palette or opacity differs from source')
    if {item['role'] for item in masters} != {'grass', 'bark', 'foliage'}:
        errors.append('Expected exactly the three original natural material palettes')
    return {'schema_version': 1, 'passed': not errors, 'errors': errors,
            'blend_sha256': digest(candidate), 'source_sha256': manifest['source_sha256'],
            'detail_report_sha256': digest(detail_path), 'masters': masters,
            'scope': 'Decoded color-master opaque alpha and mean linear RGB, with original source PNG or immutable predecessor color factor. Candidate map bindings are covered by detail-saved-report.json.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', default='build/detail/house-detail.blend')
    parser.add_argument('--detail-report', default='build/detail/detail-report.json')
    parser.add_argument('--manifest', default='build/extract/manifest.json')
    parser.add_argument('--output', default='build/verify/detail-palette-report.json')
    args = parser.parse_args()
    candidate = (REPO / args.candidate).resolve()
    before = digest(candidate)
    report = check(candidate, REPO / args.detail_report, REPO / args.manifest)
    if report['blend_sha256'] != before or digest(candidate) != before:
        report['passed'] = False; report['errors'].append('Candidate bytes changed during palette verification')
    output = (REPO / args.output).resolve()
    if not output.is_relative_to((REPO / 'build').resolve()):
        raise ValueError('Palette report output must remain under build/')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'passed': report['passed'], 'errors': report['errors'], 'report': str(output)}))
    if not report['passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
