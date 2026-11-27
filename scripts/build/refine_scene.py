"""Build/check the registered albedo and daylight stage, or re-export its source."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from rebuild_baseline import find_blender
from prepare_scene import expected_server
from upgrade_materials import source_digest, require_unchanged_source

REPO = Path(__file__).resolve().parents[2]


def require_artifact_digest(path, expected, role):
    if expected is None or source_digest(path) != expected:
        raise RuntimeError(f'{role} file changed during refinement verification; source not replaced')


def promote_candidate(candidate, target, backup, candidate_digest, original_digest):
    """Promote exactly the verified candidate while preserving concurrent edits."""
    require_artifact_digest(candidate, candidate_digest, 'Candidate')
    require_unchanged_source(target, original_digest)
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix='house.', suffix='.blend.pending', delete=False) as stream:
        staged = Path(stream.name)
    try:
        shutil.copy2(candidate, staged)
        require_artifact_digest(staged, candidate_digest, 'Staged candidate')
        require_artifact_digest(candidate, candidate_digest, 'Candidate')
        require_unchanged_source(target, original_digest)
        if target.exists():
            shutil.copy2(target, backup)
        require_unchanged_source(target, original_digest)
        require_artifact_digest(candidate, candidate_digest, 'Candidate')
        require_artifact_digest(staged, candidate_digest, 'Staged candidate')
        os.replace(staged, target)
    finally:
        if staged.exists():
            staged.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', default='source/blender/house.blend')
    parser.add_argument('--blender')
    parser.add_argument('--export-only', action='store_true')
    parser.add_argument('--update-source', action='store_true')
    args = parser.parse_args()
    if args.export_only and args.update_source:
        raise ValueError('Export-only never replaces source')
    blender = str(find_blender(args.blender))
    node = shutil.which('node')
    if not node: raise FileNotFoundError('Node.js required; install pinned dependencies first')
    source = (REPO/args.input).resolve()
    input_digest = source_digest(source)
    if input_digest is None:
        raise FileNotFoundError(f'Refinement input does not exist: {source}')
    target = REPO/'source/blender/house.blend'
    original_digest = source_digest(target) if args.update_source else None
    def run(command): subprocess.run(command, cwd=REPO, check=True)
    command = [blender, '--background', str(source), '--python-exit-code', '1', '--python', 'scripts/blender/refine_scene.py']
    if args.export_only: command += ['--', '--export-only']
    run(command)
    require_artifact_digest(source, input_digest, 'Input source')
    candidate = source if args.export_only else REPO/'build/refinement/house-refined.blend'
    candidate_digest = source_digest(candidate)
    require_artifact_digest(candidate, candidate_digest, 'Candidate')
    run([blender, '--background', str(candidate), '--python-exit-code', '1', '--python', 'scripts/blender/check_refined_scene.py',
         '--', '--refinement-report', 'build/refinement/refinement-report.json'])
    saved = json.loads((REPO/'build/verify/refined-saved-report.json').read_text())
    if not saved['passed'] or saved.get('blend_sha256') != candidate_digest:
        raise RuntimeError('Saved validation report does not match the candidate bytes')
    require_artifact_digest(candidate, candidate_digest, 'Candidate')
    server = None
    try:
        if not expected_server():
            server = subprocess.Popen([node, 'scripts/build/serve_verification.mjs', '--port', '4174'], cwd=REPO,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            deadline = time.monotonic()+15
            while not expected_server():
                if server.poll() is not None or time.monotonic()>deadline:
                    raise RuntimeError('Could not start comparison server')
                time.sleep(.1)
        for asset in ('refined_mobile', 'refined_desktop'):
            run([node, 'scripts/build/verify_refinement.mjs', '--asset', asset])
        run([node, 'scripts/build/verify_interactions.mjs', '--url', 'http://127.0.0.1:4174/?asset=refined_mobile&lighting=daylight'])
    finally:
        if server:
            server.terminate(); server.wait(timeout=10)
    mobile = json.loads((REPO/'build/verify/refinement-review-refined_mobile.json').read_text())
    desktop = json.loads((REPO/'build/verify/refinement-review-refined_desktop.json').read_text())
    if not mobile['summary']['pass'] or not desktop['summary']['pass']:
        raise RuntimeError('Refinement verification failed; candidate retained')
    if mobile['loaded_material_texture_estimate_bytes'] > 128*1024**2:
        raise RuntimeError('Phone imported texture estimate exceeds provisional 128MiB ceiling')
    require_artifact_digest(source, input_digest, 'Input source')
    require_artifact_digest(candidate, candidate_digest, 'Candidate')
    if args.update_source:
        promote_candidate(candidate, target, REPO/'build/refinement/previous-house.blend', candidate_digest, original_digest)
        print(f'Verified refined source saved: {target}')
    else:
        print(f'Verified refined candidate: {candidate}')


if __name__ == '__main__':
    main()
