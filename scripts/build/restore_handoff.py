"""Restore the verified release's generated staging inputs after a fresh clone."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Check the snapshot without copying files')
    args = parser.parse_args()
    manifest = json.loads((ROOT / 'handoff/pipeline-manifest.json').read_text())
    pending = []
    for record in manifest['files']:
        source = (ROOT / record['source']).resolve()
        target = (ROOT / record['destination']).resolve()
        if not source.is_relative_to(ROOT / 'handoff/pipeline-cache') or not target.is_relative_to(ROOT / 'build'):
            raise ValueError('Manifest path escapes its designated folder')
        data = source.read_bytes()
        if len(data) != record['bytes'] or hashlib.sha256(data).hexdigest() != record['sha256']:
            raise ValueError(f'{record["source"]}: incomplete snapshot. Run git lfs pull.')
        if not args.check:
            if target.exists():
                if hashlib.sha256(target.read_bytes()).hexdigest() != record['sha256']:
                    raise ValueError(f'{target}: newer/different local build exists; not overwriting it. Use a fresh clone for baseline restoration.')
            else:
                pending.append((source, target))
    for source, target in pending:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    print(f'Verified {len(manifest["files"])} snapshot files; restored {len(pending)} missing inputs.')

if __name__ == '__main__':
    main()
