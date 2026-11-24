"""Report which pipeline tools are available on this machine. Safe to run anywhere.

    python scripts/build/check_env.py

Exit code 0 if the minimum for core work (Python + walkthrough package) is present, else 1.
Missing optional tools are reported, not treated as failures.
"""
from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

REQUIRED_BLENDER = "5.3"
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "core"))


def _run(cmd: list[str]) -> str | None:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return (out.stdout or out.stderr).strip().splitlines()[0] if (out.stdout or out.stderr) else ""
    except Exception:
        return None


def main() -> int:
    ok = True
    print(f"python      {sys.version.split()[0]}  ({sys.executable})")
    if sys.version_info < (3, 11):
        print("  ! Python 3.11+ required for core/")
        ok = False

    try:
        import walkthrough
        print(f"walkthrough {walkthrough.__version__}")
    except Exception as e:  # pragma: no cover
        print(f"walkthrough MISSING ({e})")
        ok = False

    if importlib.util.find_spec("bpy"):
        import bpy  # type: ignore
        v = bpy.app.version_string
        flag = "" if v.startswith(REQUIRED_BLENDER) else f"  ! expected {REQUIRED_BLENDER}.x"
        print(f"bpy         {v}{flag}")
    else:
        print("bpy         not installed (optional: pip install -r requirements-blender.txt)")

    blender = shutil.which("blender")
    print(f"blender     {_run([blender, '--version']) if blender else 'not on PATH (optional)'}")
    for tool, args in (("node", ["--version"]), ("git", ["--version"]), ("git-lfs", ["version"])):
        exe = shutil.which(tool)
        print(f"{tool:<11} {_run([exe, *args]) if exe else 'not found'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
