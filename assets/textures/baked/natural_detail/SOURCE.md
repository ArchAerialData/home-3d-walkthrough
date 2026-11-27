# Natural detail master provenance

Generated reproducibly by `scripts/blender/detail_maps.py` from the packed
production source and `config/natural-detail-sources.json`.

Grass, bark and foliage use CC0 source maps with their exact URLs, native sizes,
normal conventions and hashes recorded in the sibling source collection at
`assets/textures/source/natural_detail/`. Each derived surface has its own note.
Original scene colors are preserved in mean linear RGB. All color maps remain
opaque; no displacement, alpha cutouts or new geometry is baked.

Oak, block and deck normal/roughness maps are project-authored derivatives of
the original HTML's registered canvas textures. The source albedo images and
patterns are retained; no third-party wood or masonry image is substituted.

Masters are1K for native1K foliage and2K for other surfaces. Phone derivatives
are512px color/normal and256px roughness; desktop uses at most1K. Resampling is
a delivery operation and does not replace these packed authoring masters.
