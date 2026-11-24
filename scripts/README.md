# Scripts

| Folder | Runs in | Purpose |
|---|---|---|
| `blender/` | Blender 5.3 (`blender --background --python <script>` or the `bpy` wheel) | Import, organize, rig doors, bake, export |
| `build/` | Plain Python 3.11+ or Node 20+ | Extract from the reference HTML, optimize `.glb`, validate, environment checks |

Rules:
- Scripts take repo-relative paths from `walkthrough.paths`, never absolute paths.
- Scripts write only to `build/`, `source/blender/`, or `assets/textures/baked/`, and say which in their docstring.
- Every script must be safe to re-run (idempotent).

## Existing

| Script | Status |
|---|---|
| `build/check_env.py` | working: reports Python, `bpy`, Blender, Node, Git, Git LFS |

Planned scripts are listed per phase in `docs/roadmap.md`.
