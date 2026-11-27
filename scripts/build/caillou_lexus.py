"""Build the separate car source sequentially with no renderer."""
from pathlib import Path
import subprocess
from rebuild_baseline import find_blender
from patio_photo import digest
ROOT=Path(__file__).resolve().parents[2]
protected={p:digest(p) for p in (ROOT/'source/blender').glob('*.blend') if p.name!='caillou-lexus.blend'}
exe=find_blender()
assert subprocess.check_output([str(exe),'--version'],text=True).startswith('Blender 5.3.')
try:subprocess.run([str(exe),'--background','--factory-startup','--threads','2','--python-exit-code','1','--python',str(ROOT/'scripts/blender/caillou_lexus.py')],cwd=ROOT,check=True)
finally:assert all(digest(p)==h for p,h in protected.items()),'Protected source changed'
