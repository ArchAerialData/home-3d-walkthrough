"""Build photo patio sequentially without rendering; protect production assets."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
from rebuild_baseline import find_blender

ROOT=Path(__file__).resolve().parents[2]


def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--blender');parser.add_argument('--stage',choices=['all','build','verify','assemble','verify-assembly'],default='all')
    args=parser.parse_args();blender=find_blender(args.blender)
    version=subprocess.check_output([str(blender),'--version'],text=True).splitlines()[0]
    if not version.startswith('Blender 5.3.'):raise RuntimeError('Blender 5.3 required')
    protected=list((ROOT/'source/blender').glob('*.blend'))
    protected=[p for p in protected if p.name not in ('patio-photo-assets.blend','house-patio-candidate.blend')]
    protected+=list((ROOT/'reference/patio-reference-add-on').glob('*.HEIC'))
    hashes={p:digest(p) for p in protected}
    stages=['build','verify','assemble','verify-assembly'] if args.stage=='all' else [args.stage]
    try:
        for stage in stages:
            subprocess.run([str(blender),'--background','--factory-startup','--threads','2','--python-exit-code','1','--python',str(ROOT/'scripts/blender/patio_photo.py'),'--',stage],cwd=ROOT,check=True)
    finally:
        changed=[str(p.relative_to(ROOT)) for p,h in hashes.items() if digest(p)!=h]
        if changed:raise RuntimeError('Protected files changed: '+str(changed))
    out=ROOT/'build/patio';out.mkdir(parents=True,exist_ok=True)
    (out/'protected-files.json').write_text(json.dumps({'passed':True,'sha256':{p.relative_to(ROOT).as_posix():h for p,h in hashes.items()}},indent=2)+'\n')


if __name__=='__main__':main()
