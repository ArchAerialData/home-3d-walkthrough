"""Reproduce the original-to-Blender baseline; writes build/ and source/blender/.

Dependencies: npm ci, npx playwright install chromium, Blender 5.3.
Refuses to overwrite source/blender/house.blend unless explicitly requested.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def find_blender(explicit=None):
    candidate = explicit or os.environ.get("BLENDER_EXECUTABLE") or shutil.which("blender")
    if candidate:
        path = Path(candidate).expanduser()
        if path.is_file():
            return path.resolve()
        raise FileNotFoundError(f"Blender executable not found: {candidate}")
    # Discover the pinned installation without putting machine-specific paths in the repo.
    program_files = os.environ.get("ProgramFiles")
    if program_files:
        path = Path(program_files) / "Blender Foundation" / "Blender 5.3" / "blender.exe"
        if path.is_file():
            return path
    raise FileNotFoundError("Blender 5.3 not found; pass --blender or set BLENDER_EXECUTABLE.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", help="Local executable path; optional if discoverable.")
    parser.add_argument("--skip-extract", action="store_true", help="Use an already generated extraction.")
    parser.add_argument("--overwrite-baseline", action="store_true", help="Replace generated house.blend; never use after authoring edits.")
    args = parser.parse_args()
    executable = find_blender(args.blender)
    version = subprocess.check_output([str(executable), "--version"], text=True).splitlines()[0]
    if not version.startswith("Blender 5.3."):
        raise RuntimeError(f"Pinned Blender 5.3 required, found {version}")
    output = REPO / "source" / "blender" / "house.blend"
    if output.exists() and not args.overwrite_baseline:
        raise FileExistsError("house.blend exists; preserve authored work. To rebuild a generated baseline use --overwrite-baseline.")
    if not args.skip_extract:
        node = shutil.which("node")
        if not node:
            raise FileNotFoundError("Node.js 20+ required; run npm ci first.")
        subprocess.run([node, "scripts/build/extract_original.mjs"], cwd=REPO, check=True)
    cmd = [str(executable), "--background", "--factory-startup", "--python-exit-code", "1",
           "--python", str(REPO / "scripts" / "blender" / "import_original.py"), "--"]
    if args.overwrite_baseline:
        cmd.append("--overwrite")
    subprocess.run(cmd, cwd=REPO, check=True)
    subprocess.run([str(executable), "--background", str(output), "--python-exit-code", "1",
                    "--python", str(REPO / "scripts" / "blender" / "check_saved_baseline.py")],
                   cwd=REPO, check=True)


if __name__ == "__main__":
    main()
