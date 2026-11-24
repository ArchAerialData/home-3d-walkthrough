# Web viewer (not started)

Planned: three.js + Vite, static build output. Loads the optimized `.glb` from the pipeline and reproduces the original controls (see `docs/source-scene-notes.md`, "Viewer behavior to preserve"), plus door click-to-toggle.

The viewer depends on the naming contract in `docs/conventions.md` and `docs/architecture.md` ("Interactivity contract"). Do not hard-code geometry positions here.
