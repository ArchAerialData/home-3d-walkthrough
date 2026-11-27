# 0011 — Add Caillou's Plan with an oversized television

Status: TV asset, chair placement and temporary Caillou-only implementation
locally verified, November 24, 2026. Sites version 6 is published; fresh
anonymous verification and public in-app visual review pass.

The user authorized an additional presentation named **Caillou's Plan**, based
on original style 0, with a larger television showing GTA VI artwork. It is the
default presentation. Preserve the three original styles without edits or
renumbering their IDs, masks or collision membership. This is an explicit
geometry/content exception for the new presentation only, not permission to
redesign the original layouts.

The user's subsequent instruction temporarily makes the public viewer
**Caillou-only**. Set `metadata.presentations.singleDisplay=true`, hide the layout
selector, and route all selection paths, including old numeric deep links and
the viewer selection API, to Caillou. This is a reversible presentation flag:
the original three styles and their assets remain in the project. Clearing it
restores the original `0`/`1`/`2` mappings and layout choices. Do not delete or
rewrite the original layouts to implement the temporary restriction.

The user also explicitly authorized moving the green armchair back toward the
window and out of the walkway **only in Caillou's Plan**. Record this as a separate
Blender-authored placement override that reuses the original chair geometry;
preserve the base asset and all original-style transforms. The saved placement
source binds group `source.group.000503` and exactly its ten meshes
`source.mesh.000504`–`source.mesh.000513` to a three-foot backward local-axis
move, glTF-world delta `[-0.6993716955184937, 0, 0.5890727043151855]` meters.
Native/reopened clearance and unchanged geometry/material checks pass. The
media-console body `source.mesh.000520` already shares
the television's HTML `z=16.6 ft` center, so no console translation is needed.
The original has no chair collider; the new placement adds only
`caillou.armchair`, a Caillou-only footprint derived from its geometry.
Restore original transforms and omit that added footprint for original layouts.
No other furniture placement is authorized by these requests.

## Asset boundary

Author the replacement television in a separate Blender asset and export a
small overlay GLB. Only original frame `source.mesh.000531` and screen
`source.mesh.000532` are visually replaced while Caillou's Plan is active.
Restore both original objects when original style 0 is enabled again. Apart
from the separately authorized armchair placement, preserve all other source objects, transforms, materials,
colliders, doors and layout differences.
Stage the overlay and its variant configuration alongside the existing house
asset. A full house re-export or production house modification is unnecessary.

The immutable base for this change is:

- `source/blender/house.blend` SHA-256:
  `3f6f8f43280ed83db627ab1504c4d1e6f838756828565292fb80560cdaa52be1`.
- Botanical phone GLB SHA-256:
  `6358e2182d798f3d8f82dffbe7d15f84c0ec0f4a84a82b1261eb3edcf2daefc7`.

## Television placement and artwork

Scale width and height by **1.70**, about the original bottom at HTML `y=3 ft`
and horizontal center at HTML `z=16.6 ft`. Retain depth and move the replacement
forward into the room by `0.015 ft` for clearance. The resulting top is
approximately `8.899 ft`; the measured minimum beam gap is `14.61 mm`.
The considered 1.80 scale intersects a beam and is rejected. These limits apply
to the entire frame, not just the lit screen.

Use the official Rockstar **Jason and Lucia 01 (With Logos)** artwork without
cropping the composition. The prepared delivery image is
`assets/textures/source/caillou-tv/gta-vi-tv-1024.jpg`, 1024 × 576 pixels and
197,563 bytes, SHA-256
`3e744811be7e96e74b543335f9b918907da219f6d8f13bbf018d00fb823cccd4`.
Treat it as sRGB color/emissive imagery. Original artwork, official source URL,
copyright attribution and reproduction steps are retained in that folder's
`SOURCE.md`. It is copyrighted promotional artwork, not CC0.

## Acceptance

Verify the overlay's dimensions, anchor, depth and beam clearance numerically;
bind the exported overlay to its Blender source and artwork hashes. Confirm
unchanged house/GLB hashes and exact inventories for all original styles.
The replacement must hide only the declared television pair, retain original
style-0 collisions and leave existing door controls working. Verify that the
single-display flag covers UI, URL and API selection, and that clearing it
restores original-style visibility and removes the added chair footprint.
Include the overlay and image in phone transfer/memory
measurements.

Reconstruct the requested television view from the supplied screenshot and
known geometry, then compare it visually in the in-app browser. This camera is
a reconstruction, not an exact recovered live application state. Check desktop
and phone layouts, and verify the published update in a fresh anonymous session.
Local implementation or a screenshot alone does not establish publication or
physical-phone performance.

The accepted supplement is `source/blender/caillou-tv.blend`, SHA-256
`425be712842861c0f5642f061923039c70c093625738cd26e2483155274f03b4`.
Its 253,700-byte GLB contains two meshes/24 triangles, replacing the original
pair's 24 triangles. The final safe camera fit has at most 2.069 pixels of
corner error at 837 × 840; phone framing at 390 × 844 uses 114.901004° vertical
FOV while keeping the same position and orientation. The earlier nine-check TV
review accepted the TV/menu, phone image and matched original TV. The final
Caillou-only/chair implementation passes 12 browser checks with five screenshots
and zero browser errors, including original-layout restoration with the flag
disabled. The final published version passes 11 anonymous hosted checks with
three screenshots and zero browser errors; the public TV and hidden menu were
visually verified. Exact hashes, reproduction and
release scope are in [Caillou verification](../caillou-verification.md).
