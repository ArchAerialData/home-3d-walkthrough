# Claude handoff

Read `AGENTS.md` first, then `docs/HANDOFF.md` and `docs/conventions.md`.
These are the shared instructions; do not infer missing decisions from chat history.

Current checkpoint: Sites v31, Bailey v3/night default, four selectable presentations.
The production Lexus is the imported 2012 model, not the superseded approximation.
Blender is the geometry/material source; never hand-edit delivery GLBs.

For quick viewer work, `npm ci --prefix web`, then `npm run web:dev`.
For full staging after cloning, `npm run handoff:restore`, then `npm run web:build`.
Use Git LFS. Avoid heavy rendering/stress testing. No automatic live-site deployment
or rebuilding of historical pipeline stages is needed merely to open this project.

Ask the owners what they want changed next. Preserve their current layout choices,
source IDs, coordinate conventions, and licensing notices.
