# Home 3D Walkthrough

An interactive 3D walkthrough of a single-story home, built as a Blender-to-web pipeline:

```
Blender 5.3 (.blend)  ->  baked PBR textures  ->  glTF 2.0 (.glb)  ->  optimized .glb  ->  three.js viewer (static site)
```

The original single-file web version is preserved in `reference/original-walkthrough/index.html`. Open it in a browser to see the starting point. It loads three.js from a CDN, so it needs an internet connection.

**Agents and new contributors: read [`AGENTS.md`](AGENTS.md) first.**

## Quick start

Requirements: Git with Git LFS, Python 3.13 (3.11+ works for core only), Blender 5.3. Node.js 20+ will be needed once the web viewer exists.

```powershell
git lfs install
git clone <repo-url> "A:\_VS-Code Repos\home-3d-walkthrough"
cd "A:\_VS-Code Repos\home-3d-walkthrough"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
python -m pytest
python scripts/build/check_env.py
```

`requirements-dev.txt` covers the pure-Python core and tests. `requirements-blender.txt` installs headless Blender (`bpy` 5.3) for machines without a Blender desktop install, such as cloud agents and CI.

## Layout

| Folder | Contents |
|---|---|
| `docs/` | Architecture, binding conventions, source-scene notes, roadmap, decision records |
| `reference/` | The original HTML walkthrough (read-only) |
| `core/` | Python package `walkthrough`: units, axis transforms, naming rules |
| `scripts/blender/` | Scripts that run inside Blender |
| `scripts/build/` | Export, optimize, and validate scripts that run outside Blender |
| `source/blender/` | `.blend` source files (Git LFS) |
| `assets/` | Texture sources, baked maps, HDRIs (Git LFS) |
| `web/` | three.js viewer (planned) |
| `build/` | Generated output, not tracked |
| `tests/` | pytest suite |

## Status

See [`docs/roadmap.md`](docs/roadmap.md).
