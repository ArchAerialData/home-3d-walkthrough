"""Build and reopen-check the isolated Caillou bottle supplement in Blender 5.3."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from rebuild_baseline import find_blender

REPO=Path(__file__).resolve().parents[2]


def digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def build_and_verify(executable, *, verify_existing=False, repo=REPO):
    version=subprocess.check_output([str(executable),'--version'],text=True).splitlines()[0]
    if not version.startswith('Blender 5.3.'):raise RuntimeError('Pinned Blender 5.3 required')
    protected=[repo/'source/blender/house.blend',repo/'source/blender/caillou-tv.blend',repo/'build/caillou/caillou-tv.glb']
    before={path:digest(path) for path in protected}
    command=[str(executable),'--background','--factory-startup','--python-exit-code','1','--python',str(repo/'scripts/blender/caillou_bottles.py'),'--']
    try:
        if not verify_existing:subprocess.run(command,cwd=repo,check=True)
        subprocess.run(command+['--verify'],cwd=repo,check=True)
    finally:
        if any(digest(path)!=value for path,value in before.items()):raise RuntimeError('Protected house/TV artifact changed')
    report=json.loads((repo/'build/caillou/bottles.json').read_text())
    saved=json.loads((repo/'build/caillou/bottles-saved-report.json').read_text())
    if not report.get('passed') or report.get('errors') or not saved.get('passed') or saved.get('errors'):
        raise RuntimeError('Bottle validation failed')
    if report['blend']['sha256']!=saved['blend_sha256'] or report['asset']!=saved['asset']:
        raise RuntimeError('Saved source/export identity differs')
    for kind in ('blend','asset'):
        row=report[kind]; path=repo/row['path']
        if digest(path)!=row['sha256'] or path.stat().st_size!=row['bytes']:raise RuntimeError('Bottle bytes differ: '+kind)
    if report['house_sha256']!=before[protected[0]]:raise RuntimeError('House provenance differs')
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--blender');parser.add_argument('--verify-existing',action='store_true')
    args=parser.parse_args();report=build_and_verify(find_blender(args.blender),verify_existing=args.verify_existing)
    print(json.dumps({'passed':True,'blend':report['blend'],'asset':report['asset'],'bottle_count':report['bottle_count'],'triangles':report['triangles']},indent=2))


if __name__=='__main__':main()
