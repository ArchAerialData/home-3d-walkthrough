# AGENTS.md

Read this file first. It is the complete handoff for any agent (Claude, Codex, Copilot, Cursor, etc.) working on this repo on any machine. Do not assume you have any chat history: if something is not written in this repo, it has not been decided.

## 1. What this project is

A residential home 3D walkthrough, being rebuilt from a single procedural three.js HTML page into a proper asset pipeline:

```
Blender (.blend, source of truth)  ->  bake textures  ->  glTF 2.0 (.glb)  ->  optimize  ->  three.js web viewer (static hosting)
```

Goals, in priority order:

1. Keep the result hostable as an interactive website (static files, no server code required).
2. Higher visual quality than the original: high-resolution PBR materials, finer object detail, better lighting.
3. Interactivity: animated doors (open/close), walk mode, dollhouse/orbit mode, room labels, staging-style switching, and future features.
4. A reproducible, scripted pipeline so any change made in Blender can be re-exported to the web build with one command.

The original page is preserved read-only at `reference/original-walkthrough/index.html`. It is the current "spec" for geometry, room layout, finishes, and viewer behavior until a Blender source file replaces it. See `docs/source-scene-notes.md`.

## 2. Repo map

| Path | Purpose | Tracked in git |
|---|---|---|
| `AGENTS.md` | This handoff file. Keep it current. | yes |
| `README.md` | Human-facing overview and quick start. | yes |
| `docs/architecture.md` | Pipeline stages, file formats, and why. | yes |
| `docs/conventions.md` | Units, axes, naming, collections, materials, animation rules. **Binding.** | yes |
| `docs/source-scene-notes.md` | Facts extracted from the original HTML (rooms, doors, styles, controls). | yes |
| `docs/roadmap.md` | Phased plan with status. Update when you finish or start a phase. | yes |
| `docs/decisions/` | Architecture decision records (ADRs). Add one for any non-trivial decision. | yes |
| `reference/original-walkthrough/` | Untouched copy of the original HTML. **Never edit.** | yes |
| `core/walkthrough/` | Shared Python package: units, axis transforms, naming rules. Pure Python, no `bpy`, so it is unit-testable. | yes |
| `scripts/blender/` | Scripts that run inside Blender (`bpy`). | yes |
| `scripts/build/` | Scripts that run outside Blender (export, optimize, validate). | yes |
| `source/blender/` | `.blend` source files. | yes, via Git LFS |
| `assets/textures/source/` | Hand-authored or downloaded texture sources (with license info). | yes, via Git LFS |
| `assets/textures/baked/` | Baked texture maps produced by the pipeline. | yes, via Git LFS |
| `assets/hdri/` | Environment HDRIs (with license info). | yes, via Git LFS |
| `web/` | three.js viewer app (not started yet). | yes |
| `build/` | All generated output (intermediate and final `.glb`, logs). Reproducible, so ignored. | **no** |
| `tests/` | pytest tests for `core/` and build scripts. | yes |

## 3. Toolchain (pinned)

| Tool | Version | Notes |
|---|---|---|
| Blender | **5.3** | The user's desktop install. `.blend` files must be saved with 5.3. Do not save with a newer Blender without updating this table and `requirements.txt`. |
| Python | 3.11+ for `core/` and tests; **3.13 exactly** if you also install `bpy` (the 5.3.0 wheel requires `==3.13.*`). Use 3.13 everywhere to keep one venv. | |
| `bpy` (pip) | **5.3.0** | Headless Blender, used by cloud/CI agents that cannot run the desktop app. Must match the Blender version. |
| Node.js | 20+ LTS | For `web/` and glTF optimization tools (planned: `@gltf-transform/cli`). |
| Git LFS | any | Required. Binary assets must not go into plain git. |

## 4. Rules for agents

- **Binding conventions are in `docs/conventions.md`.** Units, axes, and object naming are load-bearing for the web viewer. Do not deviate silently.
- **Never edit `reference/`.** It is the provenance record.
- **Blender is the source of truth** for geometry, materials, and animation. Do not hand-edit `.glb` files; change the `.blend` or the scripts and re-export.
- **Everything in `build/` must be reproducible** from tracked files plus the commands in `README.md`.
- **Web compatibility is a hard constraint.** Anything that does not survive glTF export (procedural shader nodes, modifiers that are not applied, drivers, constraints, Geometry Nodes that are not realized) must be baked, applied, or replaced before export. See `docs/architecture.md` section "What survives export".
- **Keep pure logic in `core/`** (no `bpy` import) so it can be tested without Blender. Blender-specific glue goes in `scripts/blender/`.
- **Small, verifiable changes.** Run `python -m pytest` before committing. If you add a pipeline stage, add a test or a validation check for its output.
- **Record decisions.** Any choice that a later agent might otherwise reverse goes in `docs/decisions/NNNN-title.md`.
- **Update `docs/roadmap.md`** status when you start or finish a phase, and update this file if the repo map or toolchain changes.
- **Paths:** the user's working copy is on Windows (`A:\_VS-Code Repos\home-3d-walkthrough`). Cloud agents run on Linux. Use `pathlib` and repo-relative paths, never hard-coded absolute paths.
- **Licensing:** any third-party texture, HDRI, or model must have its license recorded next to it (a `LICENSE.txt` or `SOURCE.md` in the same folder). Prefer CC0 sources.

## 5. Current state

See `docs/roadmap.md` for the live status. As of repo creation:

- Repo skeleton, docs, and conventions: done.
- `core/walkthrough` units/axes/naming helpers with tests: done.
- No `.blend` file, extraction script, or web viewer exists yet.

## 6. Open questions (need the user)

Tracked in `docs/roadmap.md` under "Open questions". Do not resolve these by assumption; ask the user.
