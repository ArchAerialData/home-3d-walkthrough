"""Build and independently reopen the saved Caillou chair placement."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from rebuild_baseline import find_blender

REPO = Path(__file__).resolve().parents[2]

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--blender')
    parser.add_argument('--verify-existing', action='store_true')
    args = parser.parse_args()
    executable = find_blender(args.blender)
    version = subprocess.check_output([str(executable), '--version'], text=True).splitlines()[0]
    if not version.startswith('Blender 5.3.'):
        raise RuntimeError('Blender 5.3 is required')
    protected = [REPO / p for p in ('source/blender/house.blend', 'source/blender/caillou-tv.blend', 'build/caillou/caillou-tv.glb')]
    before = {p: sha(p) for p in protected}
    command = [str(executable), '--background', '--factory-startup', '--python-exit-code', '1',
               '--python', str(REPO / 'scripts/blender/caillou_placement.py'), '--']
    try:
        if not args.verify_existing:
            subprocess.run(command, cwd=REPO, check=True)
        subprocess.run(command + ['--verify'], cwd=REPO, check=True)
    finally:
        if any(sha(p) != digest for p, digest in before.items()):
            raise RuntimeError('Protected house/TV artifacts changed')
    proof = json.loads((REPO / 'build/caillou/placement.json').read_text())
    saved = json.loads((REPO / 'build/caillou/placement-saved-report.json').read_text())
    if not proof.get('passed') or not saved.get('passed') or proof.get('errors') or saved.get('errors'):
        raise RuntimeError('Placement proof failed')
    if sha(REPO / proof['blend']['path']) != proof['blend']['sha256'] or saved['blend_sha256'] != proof['blend']['sha256']:
        raise RuntimeError('Placement proof does not bind the saved source')
    print(json.dumps({'passed': True, 'blend': proof['blend'], 'placementOverrides': proof['placementOverrides']}, indent=2))

if __name__ == '__main__':
    main()
