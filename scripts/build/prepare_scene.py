"""Reproduce and verify the organized source scene, helpers, and existing door rigs.

Default output is a candidate under build/. --update-source publishes it to
source/blender/house.blend only after every verification stage passes, preserving
the previous production file in build/organize/previous-house.blend.
Never use this source-reconstruction command after manual detailing edits.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
import urllib.error
import urllib.request

from rebuild_baseline import find_blender

REPO = Path(__file__).resolve().parents[2]


def expected_server():
    try:
        with urllib.request.urlopen("http://127.0.0.1:4174/", timeout=2) as response:
            if b"Original / Blender extraction comparison" not in response.read():
                raise RuntimeError("Port 4174 is serving another application")
        return True
    except (urllib.error.URLError, TimeoutError):
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender")
    parser.add_argument("--skip-extract", action="store_true")
    parser.add_argument("--update-source", action="store_true")
    args = parser.parse_args()
    blender = str(find_blender(args.blender))
    node = shutil.which("node")
    if not node:
        raise FileNotFoundError("Node.js required; run npm ci first")
    version = subprocess.check_output([blender, "--version"], text=True).splitlines()[0]
    if not version.startswith("Blender 5.3."):
        raise RuntimeError(f"Blender 5.3 required: {version}")
    out = REPO / "build/organize"
    out.mkdir(parents=True, exist_ok=True)
    def run(command):
        subprocess.run(command, cwd=REPO, check=True)
    if not args.skip_extract:
        run([node, "scripts/build/extract_original.mjs"])
    run([node, "scripts/build/capture_semantics.mjs"])
    run([blender, "--background", "--factory-startup", "--python-exit-code", "1",
         "--python", "scripts/blender/import_original.py", "--", "--overwrite",
         "--output", "build/organize/baseline.blend", "--report", "build/organize/baseline-report.json",
         "--roundtrip", "build/organize/baseline.glb"])
    run([blender, "--background", "build/organize/baseline.blend", "--python-exit-code", "1",
         "--python", "scripts/blender/prepare_scene.py"])
    run([blender, "--background", "build/organize/house-organized.blend", "--python-exit-code", "1",
         "--python", "scripts/blender/check_prepared_scene.py"])
    server = None
    try:
        if not expected_server():
            flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            server = subprocess.Popen([node, "scripts/build/serve_verification.mjs", "--port", "4174"],
                                      cwd=REPO, creationflags=flags, stdout=subprocess.DEVNULL,
                                      stderr=subprocess.DEVNULL)
            deadline = time.monotonic() + 15
            while not expected_server():
                if server.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError("Could not start local comparison server")
                time.sleep(.1)
        run([node, "scripts/build/verify_roundtrip.mjs", "--url", "http://127.0.0.1:4174/"])
        run([node, "scripts/build/verify_interactions.mjs"])
    finally:
        if server:
            server.terminate()
            server.wait(timeout=10)
    visual = json.loads((REPO / "build/verify/visual-report.json").read_text(encoding="utf-8"))
    if visual["summary"]["comparisons_flagged_for_investigation"]:
        raise RuntimeError("Visual differences need review; candidate retained but source not replaced")
    candidate = out / "house-organized.blend"
    if args.update_source:
        target = REPO / "source/blender/house.blend"
        if target.exists():
            shutil.copy2(target, out / "previous-house.blend")
        staged = target.with_suffix(".blend.pending")
        shutil.copy2(candidate, staged)
        os.replace(staged, target)
        print(f"Verified production source updated: {target}")
    else:
        print(f"Verified candidate ready: {candidate}")


if __name__ == "__main__":
    main()
