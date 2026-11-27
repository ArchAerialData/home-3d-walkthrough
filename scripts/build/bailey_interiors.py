from pathlib import Path
import subprocess
from rebuild_baseline import find_blender
ROOT=Path(__file__).resolve().parents[2]
subprocess.run(['node','scripts/build/prepare_bailey_inventory.mjs'],cwd=ROOT,check=True)
exe=find_blender()
assert subprocess.check_output([str(exe),'--version'],text=True).startswith('Blender 5.3.')
subprocess.run([str(exe),'--background','--factory-startup','--threads','2','--python-exit-code','1','--python',str(ROOT/'scripts/blender/bailey_interiors.py')],cwd=ROOT,check=True)
