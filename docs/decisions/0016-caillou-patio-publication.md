# 0016 — Publish the photo patio in Caillou's Plan

2026-11-26: the user explicitly requests integration and publication, with no
heavy rendering or stress tests. Decision 0015's estimated photo reconstruction
is now authorized as a Caillou-only overlay. Original three layouts and the
production house source/base GLB remain unchanged.

Derive delivery from the saved patio Blender file: split material groups without
changing geometry, preserve all 45 asset groups / 75,688 triangles, resize images
in memory to 256px (512px tabletop), and deduplicate exact GLB buffer payloads.
The original native source retains its full maps. Native export produces 124
single-material meshes, compatible with the existing strict overlay loader.

Hide the eight replaced source components only in Caillou. The prior Caillou
wooden patio overlay is hidden, while both French entry overlays stay enabled.
Bind the new orange/glass patio door to the existing dining hinge. Canopy parts
follow walk/dollhouse visibility. Add 39 geometry-derived furniture/site/post
collision footprints only to this presentation. Original collider lists return
when selecting an original layout after clearing the single-display flag.

Use native export, independent decoded geometry checks, renderer-free Three.js
parsing/rig tests, pure unit tests, Vite build and sequential anonymous HTTP/hash
verification. Texture resource decoding is stubbed in the Node loader test;
it establishes hierarchy/material binding, not pixel correctness or rendering.
Do not claim hosted controls or real-phone acceptance from these checks.
Keep the existing public Sites audience and URL. Publication is authorized.
