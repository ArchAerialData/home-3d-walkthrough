"""Build the isolated TV supplement and verify it after reopening in Blender 5.3.

Uses the existing authoritative house and extraction manifest. This command never
exports or saves the house. --export-only requires the verified TV supplement and
its existing build/caillou/overlay.json receipt; it preserves the .blend bytes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from rebuild_baseline import find_blender

REPO = Path(__file__).resolve().parents[2]


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def build_and_verify(executable, *, export_only=False, repo=REPO):
    executable = str(executable)
    version = subprocess.check_output([executable, '--version'], text=True).splitlines()[0]
    if not version.startswith('Blender 5.3.'):
        raise RuntimeError(f'Pinned Blender 5.3 required, found {version}')
    house = repo / 'source/blender/house.blend'
    supplement = repo / 'source/blender/caillou-tv.blend'
    house_before = digest(house)
    supplement_before = digest(supplement) if export_only else None
    command = [executable, '--background', '--factory-startup', '--python-exit-code', '1',
               '--python', str(repo / 'scripts/blender/caillou_variant.py'), '--']
    try:
        subprocess.run(command + (['--export-only'] if export_only else []), cwd=repo, check=True)
        subprocess.run(command + ['--verify'], cwd=repo, check=True)
    finally:
        if digest(house) != house_before:
            raise RuntimeError('Protected house.blend changed during TV overlay build')
        if export_only and digest(supplement) != supplement_before:
            raise RuntimeError('TV authoring .blend changed during export-only operation')
    receipt = json.loads((repo / 'build/caillou/overlay.json').read_text(encoding='utf-8'))
    saved = json.loads((repo / 'build/caillou/saved-report.json').read_text(encoding='utf-8'))
    if receipt.get('passed') is not True or receipt.get('errors') != [] or saved.get('passed') is not True or saved.get('errors') != []:
        raise RuntimeError('TV overlay receipt or reopened validation failed')
    if receipt.get('house_sha256') != house_before or saved.get('house_sha256') != house_before:
        raise RuntimeError('TV overlay evidence does not bind the unchanged house')
    if receipt['blend']['sha256'] != digest(supplement) or saved.get('blend_sha256') != digest(supplement):
        raise RuntimeError('TV overlay evidence does not bind the saved supplement')
    asset = receipt['asset']; asset_path = (repo / asset['path']).resolve()
    if not asset_path.is_relative_to((repo / 'build/caillou').resolve()):
        raise RuntimeError('TV delivery path leaves its output directory')
    if saved.get('asset') != asset or digest(asset_path) != asset['sha256'] or asset_path.stat().st_size != asset['bytes']:
        raise RuntimeError('TV overlay evidence does not bind the exported GLB')
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--blender', help='Executable path; otherwise use BLENDER_EXECUTABLE or discover the pinned installation.')
    parser.add_argument('--export-only', action='store_true',
                        help='Re-export the verified saved TV supplement using its current receipt; retain the .blend bytes.')
    args = parser.parse_args()
    receipt = build_and_verify(find_blender(args.blender), export_only=args.export_only)
    print(json.dumps({'passed': True, 'blend': receipt['blend'], 'asset': receipt['asset'],
                      'house_sha256': receipt['house_sha256']}, indent=2))


if __name__ == '__main__':
    main()
