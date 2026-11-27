from pathlib import Path
import subprocess
from rebuild_baseline import find_blender
ROOT=Path(__file__).resolve().parents[2]
exe=find_blender()
assert subprocess.check_output([str(exe),'--version'],text=True).startswith('Blender 5.3.')
subprocess.run([str(exe),'--background','--threads','2','--python-exit-code','1','--python',str(ROOT/'scripts/blender/lexus_driving_rig.py')],cwd=ROOT,check=True)
