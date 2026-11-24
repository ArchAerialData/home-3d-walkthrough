# 0001: Blender is the source of truth; glTF is the delivery format

- Status: accepted
- Date: 2026-11-24

## Context

The original walkthrough is a single HTML file with procedural geometry and low-resolution canvas textures. The goal is much higher detail, animated doors, and richer interactivity, while still being hostable as an interactive website.

## Decision

- Author in Blender 5.3 (`source/blender/*.blend`).
- Deliver to the web as glTF 2.0 binary (`.glb`), optimized with KTX2 textures and meshopt/Draco geometry, rendered by a three.js viewer in `web/`.
- Procedural Blender materials are baked to image maps before export, because glTF can't represent shader node trees.
- Interactive elements are identified by object name and custom properties (see `conventions.md`), not by position.

## Consequences

- A bake step is required in the pipeline.
- The web viewer is decoupled from the geometry: the house can be remodeled without changing viewer code, as long as naming conventions hold.
- Generated files (`build/`) are never edited by hand.
