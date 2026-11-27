# 0025 — Bailey quality and circulation correction

The user rejected the version-16 Bailey variants for hidden television imagery,
floating soundbar, doubled doorway surfaces, coarse finishes and blocked patio
access. The user explicitly authorizes rearrangement and realistic furniture
scale in these mockups. Caillou and the original house remain protected.

Correct material classification uses only the semantic material family, never
the staging suffix (`oxblood_olive` had accidentally matched the olive override).
Keep the television material intact. Shared wooden/glass doors must hide the
original leaf components from the verified exterior-door manifest. Retain source
normal, roughness and AO maps for compatible recolored surfaces and the verified
depth bias. New surfaces use packed 1K color and tangent-normal textures.

New furniture uses rounded multi-segment edges, smooth curves and upholstery
welt seams. Console heights physically support the retained soundbar and vase.
Narrower dining tables and shifted chairs provide at least 0.90 m between the
chairs and counter stools; the stools now have actual collision footprints.
Move v2's conversation chair clear of the dining approach. A saved native
placement manifest moves the retained primary bed ensemble 0.35 m north to
clear its open door; move the dresser and its tabletop objects 0.20 m east to
open the approach around the leaf. Geometry and materials remain unchanged by
these translations. Only Bailey replaces the bed and dresser colliders.

Load only the selected Bailey supplement and dispose the previous supplement
when switching. Higher detail must not require retaining three full sets of
textures. Shared house/exterior assets remain single instances.

Verification is bounded: native save/reopen/export checks, pure collision-route
checks, unit tests, and sequential 720x480 still frames with no animation loop.
No Blender renders, full-house browser suite, stress or physical-phone test.
Record publication and exact anonymous delivery separately from local evidence.
