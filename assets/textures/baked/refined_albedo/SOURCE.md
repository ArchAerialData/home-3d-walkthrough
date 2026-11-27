# Registered surface color refinement

Project-authored, deterministic technical refinement of the original procedural
scene's existing color maps. No third-party texture assets are used. See
`scripts/blender/refined_maps.py`, `core/walkthrough/refinement.py` and decision
0007 for bounded neutral microdetail, protected edges, registered block means and
alpha preservation. Original images remain packed in the Blender source.

These 2K masters are derived from the actual source-bound image orientation.
Their per-image provenance, input/output hashes, material bindings and delivery
sizes are recorded in `scene.refinement.json` inside the Blender source and in
`build/refinement/refinement-report.json`. Smaller derived maps live in `build/`.
