"""Build/reopen-check the isolated wood-and-glass exterior-door supplement."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import subprocess
from rebuild_baseline import find_blender
from caillou_bottles import digest

REPO=Path(__file__).resolve().parents[2]


def build_and_verify(executable, *, verify_existing=False, repo=REPO):
    version=subprocess.check_output([str(executable),'--version'],text=True).splitlines()[0]
    if not version.startswith('Blender 5.3.'):raise RuntimeError('Pinned Blender 5.3 required')
    house=repo/'source/blender/house.blend';before=digest(house)
    command=[str(executable),'--background','--factory-startup','--python-exit-code','1','--python',str(repo/'scripts/blender/caillou_exterior_doors.py'),'--']
    try:
        if not verify_existing:subprocess.run(command,cwd=repo,check=True)
        subprocess.run(command+['--verify'],cwd=repo,check=True)
    finally:
        if digest(house)!=before:raise RuntimeError('Protected house changed')
    report=json.loads((repo/'build/caillou/exterior-doors.json').read_text())
    saved=json.loads((repo/'build/caillou/exterior-doors-saved-report.json').read_text())
    if not report.get('passed') or report.get('errors') or not saved.get('passed') or saved.get('errors'):raise RuntimeError('Door supplement validation failed')
    if report['blend']['sha256']!=saved['blend_sha256'] or report['asset']!=saved['asset']:raise RuntimeError('Reopened supplement differs')
    for kind in ('blend','asset'):
        row=report[kind];path=repo/row['path']
        if digest(path)!=row['sha256'] or path.stat().st_size!=row['bytes']:raise RuntimeError('Supplement bytes differ')
    from verify_exterior_doors import verify
    delivery=verify(report,repo)
    (repo/'build/caillou/exterior-doors-glb-report.json').write_text(json.dumps(delivery,indent=2)+'\n')
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--blender');parser.add_argument('--verify-existing',action='store_true')
    args=parser.parse_args();report=build_and_verify(find_blender(args.blender),verify_existing=args.verify_existing)
    print(json.dumps({'passed':True,'blend':report['blend'],'asset':report['asset'],'triangles':report['triangles']},indent=2))


if __name__=='__main__':main()
