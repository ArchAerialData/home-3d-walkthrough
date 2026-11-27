"""Build and verify the first material pass from an organized Blender source.

Use --input build/organize/house-organized.blend after prepare_scene.py for a full
reproduction. Default input is the current production source. --update-source
copies the verified candidate into production and retains a backup in build/.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from rebuild_baseline import find_blender
from prepare_scene import expected_server

REPO = Path(__file__).resolve().parents[2]


def source_digest(path):
    """None also records that a production file did not exist at run start."""
    if not path.exists():
        return None
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require_unchanged_source(path, expected_digest):
    if source_digest(path) != expected_digest:
        raise RuntimeError("Production source changed while materials were building; candidate retained, source not replaced")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender")
    parser.add_argument("--input", default="source/blender/house.blend")
    parser.add_argument("--update-source", action="store_true")
    parser.add_argument("--export-only", action="store_true", help="Export/check the supplied already-upgraded source; never save over it")
    args = parser.parse_args()
    blender = str(find_blender(args.blender))
    node = shutil.which("node")
    if not node:
        raise FileNotFoundError("Node.js is required; npm ci first")
    if args.export_only and args.update_source:
        raise ValueError("--export-only never replaces source files")
    input_path = (REPO / args.input).resolve()
    target = REPO / "source/blender/house.blend"
    original_production_digest = source_digest(target) if args.update_source else None
    def run(command):
        subprocess.run(command, cwd=REPO, check=True)
    command = [blender, "--background", str(input_path), "--python-exit-code", "1",
               "--python", "scripts/blender/upgrade_materials.py"]
    if args.export_only:
        command += ["--", "--export-only"]
    run(command)
    candidate = input_path if args.export_only else REPO / "build/materials/house-materials.blend"
    run([blender, "--background", str(candidate), "--python-exit-code", "1",
         "--python", "scripts/blender/check_material_scene.py"])
    server = None
    try:
        if not expected_server():
            server = subprocess.Popen([node, "scripts/build/serve_verification.mjs", "--port", "4174"], cwd=REPO,
                                      creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            deadline = time.monotonic()+15
            while not expected_server():
                if server.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError("Could not start local verification server")
                time.sleep(.1)
        run([node, "scripts/build/verify_materials.mjs"])
        run([node, "scripts/build/verify_interactions.mjs", "--url", "http://127.0.0.1:4174/?asset=mobile"])
    finally:
        if server:
            server.terminate()
            server.wait(timeout=10)
    report = json.loads((REPO / "build/verify/material-review.json").read_text(encoding="utf-8"))
    if not report["summary"]["contract_pass"] or not report["summary"]["mobile_texture_target_met"]:
        raise RuntimeError("Material/geometry or provisional mobile texture target failed; candidate preserved")
    if args.update_source:
        require_unchanged_source(target, original_production_digest)
        # A unique sibling keeps atomic replacement on the same filesystem and
        # avoids clobbering another run's staging file.
        with tempfile.NamedTemporaryFile(dir=target.parent, prefix="house.", suffix=".blend.pending", delete=False) as stream:
            staged = Path(stream.name)
        try:
            shutil.copy2(candidate, staged)
            require_unchanged_source(target, original_production_digest)
            if target.exists():
                shutil.copy2(target, REPO / "build/materials/previous-house.blend")
            require_unchanged_source(target, original_production_digest)
            os.replace(staged, target)
        finally:
            if staged.exists():
                staged.unlink()
        print(f"Verified material source saved: {target}")
    else:
        print(f"Verified material candidate: {candidate}")


if __name__ == "__main__":
    main()
