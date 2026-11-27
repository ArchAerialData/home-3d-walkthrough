# Botanical atlas

The leaf color, vein normal and roughness maps are authored procedurally for this
project by `scripts/blender/botanical_maps.py`. They depict individual leaf
surfaces; the leaf outlines are real opaque geometry, not transparency cards.
Three leaf color variants and one bark strip share one material and texture set.

The bark strip is derived from the existing CC0 Poly Haven `bark_willow_02`
source. Its original attribution, license, download URLs and file hashes remain
in `assets/textures/source/natural_detail/bark_willow_02/SOURCE.md` and
`provenance.json`. No third-party model geometry is used.

Masters are 1024 square. Phone delivery uses 512 color/normal and 256 ORM;
desktop delivery uses 1024. Alpha is opaque everywhere.
