# 0009 — Natural surface detail without changing the scene

Status: implemented, browser-verified, promoted to production and published as
Site version 3, 2026-11-24. The anonymous hosted smoke check passed.

The user requested a visibly more realistic scene, explicitly including trees,
plants and grass. Those materials were deliberately excluded from both earlier
surface passes. This stage adds licensed, opaque leaf, bark and grass textures
and registered relief for existing oak, block masonry and decking.

The current refined Blender file is the input. Keep the original HTML and all
earlier embedded contracts immutable. No object, vertex position, topology,
silhouette, material assignment, light, camera, door rig, collision or style
membership changes. Existing UV0 stays byte-for-byte intact. Append an explicit
`detail.surface` UV layer to the 86 original leaf meshes and 114 bark meshes;
derive its scale from original bounds so the large tree and small plants do not
share an implausible leaf/bark size. Retain UV0 as active/render-active.

Natural color detail uses source-palette luminance modulation. It introduces no
alpha holes, new branch gaps, foliage cards, litter or extra landscaping. The
original simplified outline remains a constraint; surface detail cannot turn it
into a differently shaped botanical model. Source/license/channel records live
beside the downloaded textures. Masters are packed in Blender; phone delivery
uses 512 px color/normal and 256 px roughness maps. Native source resolution is
recorded honestly, including the 1K foliage source.

For oak, block and deck, derive shading relief from the actual registered color
image. Keep the original color, grain, board edges and joints in place. This
replaces generic surface normals/roughness only on the listed materials; it does
not invent seams or bake light/shadows into colors.

`scene.detail.json` records predecessor hash, exact before/after state, added
nodes/UVs, retained inputs, files and delivery sizes. Reopened verification checks
the detailed state, projects only the declared modifications back in memory,
and reruns the unchanged predecessor validator. This projection is never saved.

Delivery optimization deduplicates exact binary payloads while preserving every
glTF node/accessor/mesh/material/image/animation identity. Decoded source data,
encoded image bytes and non-storage JSON must compare exactly before/after.
No quantization, geometry simplification or texture re-encoding is involved.

The accepted local delivery is 11,600,180 bytes for phones and 40,217,000 bytes
for the desktop texture tier. The phone file is 3,066,928 bytes (20.91%) smaller
than the previous public 14,667,108-byte model. Both raw and optimized files
remain recorded with their hashes and exact comparison reports. The public
viewer uses the phone asset on both screen sizes; desktop-tier validation
does not imply that browsers load the larger file.

The saved candidate, palette, exported-data and browser proofs pass. They retain 1,786
source meshes and 114,533 source triangles, with all original attribute/index
arrays and nine animation clips unchanged. Only the eight declared materials
and 200 added UV layers differ from the predecessor. Acceptance and completed
production promotion are bound to SHA256
`4fb2c4cf65f62db9c126fbaa763ecddc9a1f162f432d4bf7a7e56c49e3b2df11`.
The 13 browser checks passed with 16 comparison screenshots and no browser
errors. Imported material textures are estimated at 90.416 MiB across 113
upload allocations; this excludes environment, geometry, render targets and
driver overhead. All eight matched original/detail pairs were also reviewed
visually in the in-app browser, confirming visible surface detail with the
source layouts retained. The update is published at the existing
[public walkthrough](https://home-walkthrough-dg-2026.mellybih.chatgpt.site).
See [the verification record](../detail-verification.md) for measured errors,
artifact hashes, the successful deployment receipt and passing anonymous check.

Physical iPhone Safari/Android Chrome performance remains a separate release
qualification. Desktop touch emulation does not establish real-device FPS.
