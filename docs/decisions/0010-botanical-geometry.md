# 0010 — Replace plant blobs with botanical geometry

Status: implemented, locally/browser/visually verified and promoted to production,
November 24, 2026. Sites version 4 is public and fresh anonymous verification passes.

The user explicitly requested real tree and plant models instead of the original
solid foliage blobs. This authorizes topology changes to the existing vegetation
while preserving its positions, overall shapes and all three layouts. It
supersedes decision 0009's no-topology-change restriction for this stage only.

Replace the 86 existing foliage component meshes (five outdoor oak canopy
volumes and nine groups of nine indoor foliage components) with opaque curved
individual leaves and connected tapered twigs. Append connecting branches to
the ten corresponding existing trunks. Preserve every original object ID,
object transform, parent, style mask and pot. The original trunk surfaces remain
as exact geometry/UV/shading prefixes. Other 1,690 source meshes, helpers, rooms,
collisions, lights and door animation data remain unchanged.

The foliage components keep their original outer envelopes within 5% of each
dimension, with no expansion beyond numerical tolerance. New trunk branches
stay inside the original whole-plant envelope. Gaps between real leaves are an
intentional and necessary silhouette refinement; preserving a watertight blob
surface would contradict this request. No new plants or scene objects are added.

One opaque shared atlas covers three leaf colors and twig bark, avoiding alpha
blend overdraw and new material slots per canopy. The existing bark material
continues on trunks. Keep the complete exported scene, including helpers, below
220,000 triangles and
audit actual draw calls and texture allocations in the phone-tier viewer.
These engineering limits do not replace physical iPhone/Android testing.

Leaf atlas pixels use encoded sRGB colors, with three healthy green variants
and registered vein detail. A geometry-valid but visually near-black atlas was
rejected before promotion. Refreshing a packed atlas must remove its old packed
payload before saving/repacking; validate all three external color/normal/ORM
files against packed hashes/dimensions and require external/embedded recipe
equality. Passing geometry and behavior checks alone does not approve color.

The current locally accepted candidate SHA256 is
`3f6f8f43280ed83db627ab1504c4d1e6f838756828565292fb80560cdaa52be1`.
It contains 6,296 individual leaves, 218,217 source triangles and 218,993 triangles
including helpers. Native and independent GLB checks pass with no errors.
Exact storage optimization produces a 14,247,628-byte phone GLB and a
41,645,812-byte desktop GLB without changing decoded data. The corrected color
revision keeps the already-verified botanical geometry unchanged. Thirteen final
browser checks pass with 16 screenshots and zero errors; all eight matched pairs
and the live plant preview were accepted in the in-app browser. Production was
replaced through hash-guarded promotion, retaining the preceding source backup.
The public Site now serves botanical version 4. The successful deployment and
fresh anonymous check bind the final GLB/HDR/bundle hashes; hosted inventory and
touch/menu checks pass with zero browser errors. The actual public tree and plant
were inspected in-app. Version 3 remains historical surface-detail evidence.
Artifact hashes, rejected-candidate
history and test scope are recorded in
[botanical verification](../botanical-verification.md).

Blender 5.3 remains the production source. Retain original mesh datablocks for
reversible provenance, embed an explicit replacement contract, reopen and
validate it, then verify the exported geometry independently. The web viewer
uses explicit validated botanical bounds/triangle overrides; its strict source
contract remains in force for every untouched mesh. Publish only the candidate
that passes numeric, matched-view, interaction and anonymous hosted checks.
