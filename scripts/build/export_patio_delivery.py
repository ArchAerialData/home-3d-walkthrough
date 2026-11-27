"""Sequential low-load patio delivery export; no rendering."""
from pathlib import Path
import subprocess
from rebuild_baseline import find_blender
ROOT=Path(__file__).resolve().parents[2]
executable=find_blender()
assert subprocess.check_output([str(executable),'--version'],text=True).startswith('Blender 5.3.')
subprocess.run([str(executable),'--background','--factory-startup','--threads','2','--python-exit-code','1','--python',str(ROOT/'scripts/blender/export_patio_delivery.py')],cwd=ROOT,check=True)
