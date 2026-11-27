# 0008: Phone-first production viewer and public delivery

Status: accepted; initial viewer published and anonymously checked. Real-device qualification and delivery optimization remain. Date: 2026-11-24.

Build the interactive website from the verified refined Blender source and publish
it through ChatGPT Sites. It must work without a visitor account. Phones are the
primary interface; desktop support uses the same scene and interaction state.
The local original-versus-export comparison harness remains a separate QA tool.

## Scene and runtime contract

Retain every original source mesh, layout and supported door animation. The
authoritative geometry, UVs, shader assignments and source IDs come from the saved
Blender file. Production optimization must preserve those identities, world
placements, transparency and animation boundaries. Do not rebuild geometry in the
viewer or use simplified staging as a mobile fallback.

The first public viewer uses the verified 14,667,108-byte phone GLB on both phones
and desktops. It contains all three styles; switching visibility does not trigger
a separate style download. This is an explicit interim exception to decision
0003's shared-house/lazy-style delivery target. That asset split, KTX2 delivery and
further draw-call optimization remain outstanding. Runtime batching may combine
static opaque geometry only with matching material, style, roof and shadow state,
retaining source-ID provenance and validated world geometry. Doors, fans and
transparent surfaces retain their separate interaction/render boundaries.

Style changes include source-dependent structure and collisions as well as furniture. In walk mode,
the verified source mesh inventories are 882 for Oxblood & Olive, 914 for Teal &
Rust and 852 for Sage & Sand. The kitchen wall exists only in the first style.
Roof visibility follows the original roof membership, including its descendants.

glTF positions are meters in East/Up/South coordinates. Navigation retains the
original North/Up/East feet convention through an explicit conversion. Retain
source room viewpoints as navigation targets, eye height, player radius and 2-D
collision bounds. Resolve an unsafe target to a walkable point inside its original
room footprint; route safely or move directly to that destination instead of
animating through walls. Do not
treat the hidden collision helper extrusion as new physical geometry. Room,
collision, camera and spawn helpers never render. Door pivots remain enabled so
their original leaf meshes can render and animate.

Keep the production renderer and dependencies pinned independently from the
original r128 extraction/comparison environment. Verify independent Base Color,
normal and ORM UV transforms, alpha, source shadow metadata and environment
orientation after the renderer transition. Use one explicit web lighting recipe;
do not combine calibrated native Blender light power with duplicate web lights.

## Interface and delivery

Use a restrained interface over the model: mode selection, room navigation,
staging style and door interaction. Phones need touch movement and looking,
orbit/pinch, portrait/landscape support, safe-area spacing and usable touch targets.
Desktop adds keyboard/mouse controls. Loading, retry/error and context-loss states
must remain understandable. Movement stops on pointer cancellation, lost focus
and backgrounding; it must not resume from a stuck input.

Keep the viewer static and portable. Build outputs must contain their required
assets or resolve them through verified public URLs, without localhost paths,
authenticated API calls or expiring preview links. Shared texture storage and
adaptive rendering reduce initial viewer cost; lazy style assets remain future
work. Record downloaded bytes, loaded resources and render statistics
separately; GLB size does not measure GPU memory or sustained phone performance.

Sites publication uses an isolated generated checkout under
`build/sites/home-viewer/`, containing the viewer source and verified delivery
assets. It does not upload the Blender authoring file or replace the authoring
repository. Blender and texture masters remain under Git LFS; the Sites project
is separate from the future GitHub source host.

## Acceptance evidence

Test the actual controls and rendered scene in desktop and touch-enabled phone
viewports. For all styles, check visible source inventories, active colliders,
roof mode, room jumps, independent doors and resource loading. Include loading
failure/retry, resize, background/resume and WebGL context loss. Test the deployed
URL from a new browser context with no stored credentials and inspect binary,
texture and decoder responses. A Sites preview alone is insufficient.

Viewport emulation is an automated layout/interaction check, not a real iPhone or
Android benchmark. Real Safari/Chrome device tests, measured sustained frame rate
and mobile-network loading remain explicit release gates. Record actual results,
the public URL and any remaining limitations in `docs/viewer-verification.md`.
