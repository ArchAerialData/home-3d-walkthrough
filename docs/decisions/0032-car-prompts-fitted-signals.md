# Vehicle prompts and fitted signals

The user requests keyboard/touch entry and exit visuals and first-person helpers,
and rejects the floating rectangular signal additions from decision 0031.

The near-car action shows E/click or tap instructions. The driving HUD displays
keyboard keycaps, held-control feedback, camera mode and input-specific help.
E enters/parks/exits, C switches cameras, R/Center view resets driver look.
Pointer cancellation, blur and menu entry clear held controls and driver drag.

Remove the separate signal geometry and its delivery asset. The native rig manifest
binds existing boot5.001 and boot9 inner brake surfaces and boot8 reverse lenses.
Runtime clones only those materials and adds restrained, texture-masked emission.
No vertex, UV, original vehicle source or base house changes are made. This avoids
external geometry and retains the modeled lamp housings and original detail.

Keep review bounded to CPU checks and single-frame localhost views. Touch-mode
UI preview is not physical-device qualification.
