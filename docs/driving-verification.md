# Lexus arcade driving

Decision 0030 authorizes a runtime driving controller for the existing detailed
Lexus. Native source `source/blender/lexus-driving-rig.blend` and the hash-bound
`config/lexus-driving-rig.json` author four steering/rolling pivots for 12 wheel
components. The original placed source and 510,619-triangle delivery remain
unchanged. Runtime binding and reset preserve all world matrices within 1e-5.
Front direction is verified against the actual front bumper, not a screenshot.

Drive from the menu or near the car. WASD/arrows, Space brake, E park/exit and
simultaneous touch steering/pedals are available. The chase camera follows the
vehicle; four doors close on entry. The car is limited to the existing paved
driveway and streets. Whole-footprint samples and bounded substeps prevent
crossing curbs, lawns, structures or road ends. Reset returns the authored pose.
Parking updates the walking collider and tries clear adjacent exit points.
Focus loss, hidden tabs and menu opening clear input and stop the car.
No physics-engine dependency, additional texture or renderer is introduced.
Moving-car shadows are disabled; the existing house shadow map is refreshed
once on entry/exit rather than on every vehicle frame.

Validation: 57 web tests and 321 Python tests pass. Tests cover acceleration,
reverse, braking, bounds, curbs, speed/delta caps, steering, actual front-bumper
direction, wheel binding and reset transforms. The production menu, car entry,
two seconds of forward movement, one second of left steering and park/exit were
reviewed in-app using the localhost-only `qa=1&still=1` mode. Simulation steps
render only one 720x480 frame per action. The model reached the street, turned,
and exited behind the parked car; no browser errors. Preview server stopped.
Continuous gameplay, physical touch devices and sustained performance remain
unqualified under the low-load constraint.

Published as Sites version 22, commit 8f43a0361b52bfcfed72969377535e6064f87b86. Receipt: build/sites/lexus-driving-publication-receipt.json. Anonymous sequential delivery passes 25 exact-file checks: build/verify/lexus-driving-hosted.json.

Decision 0031 follow-up: removed paved-only driving bounds. Oriented footprint collision checks retain solid buildings, fences, tree/pole trunks, drainage and world limits. Tighter steering and sliding contacts reduce snagging; four-wheel curb samples provide a small rollover lift. Open grass permits parking/exiting. Five native lens inserts (60 triangles, no textures) add brake and reverse indicators in all four presentations. The original vehicle source remains unchanged. C / Driver view switches cameras; mouse/touch drag provides bounded driver look.

58 web tests and 321 Python tests pass; production build passes. Bounded in-app single-frame review confirms a clear left-seat view, brake/reverse lamps, movement across the road to grass at x=-33.49779 without collision, and park/exit on grass. No browser errors observed. Rear lens height was corrected after visual review and re-exported from Blender. No continuous gameplay, stress testing, Blender rendering or physical-phone qualification was performed.
Published as Sites version 23, commit 55c171261b1186e372a4d34b7f20d94abebb8230. Receipt: build/sites/lexus-signals-grass-publication-receipt.json. Anonymous sequential delivery passes 26 exact-file checks in build/verify/lexus-signals-grass-hosted.json. Preview stopped.

Decision 0032 replaces the rejected floating five-mesh lamp overlay with emission on three original fitted lamp components, retaining their textures and geometry. The manifest is authored in the separate native rig. No additional lamp meshes or texture allocations. The old signal asset is no longer staged or referenced. Near-car entry now shows E/click or tap guidance. Driving controls show keycaps/held state, E exit, C camera, R/Center view and context-specific touch/keyboard first-person instructions. Input cancellation also clears driver drag.

Validation: 58 web tests and 321 Python tests pass. Single-frame in-app review confirms E enter/exit/reentry, C first-person, R center, touch-mode instructions, and a close-up of the fitted brake surfaces. No console errors observed. Original vehicle world matrices still pass reset/binding checks. Touch-mode preview is not a physical touch-device test. Preview stopped; no continuous gameplay or stress tests.
Published as Sites version 24, commit 4ad5966a5e9492ce39cd0d31beed6990aee359f3. Receipt: build/sites/vehicle-controls-fitted-publication-receipt.json. Anonymous delivery passes 25 exact-file checks: build/verify/vehicle-controls-fitted-hosted.json.

Decision 0033: driver eye raised 10 cm; collapsible HUD keeps speed/camera/exit accessible and starts compact on touch. Expanded native surroundings contain 11 backdrop homes, 11 added trees, 8 added road/field fixtures and extended connected streets/ground, estimated from Google Earth/Maps. Context is 10 batches / 7,176 triangles / 549,236 bytes with zero added textures. Twelve total unshadowed night pools. New obstacle/bounds metadata drives both vehicle and pedestrian collisions. Existing house/drive/channel remain fixed.

59 web tests and 321 Python tests pass. Expanded-road/field passability and new-house/pole collision cases pass. Bounded single-frame in-app views reviewed daytime road layout, soft night road/grass pools, raised driver view and HUD collapse/reopen. One UI click timed out but its night-view result was confirmed. Physical touch devices and continuous performance remain unqualified. Preview stopped.
Published Sites version 25, commit bcdec27295230212602c6c3ee35760b333d8ba8e. Receipt build/sites/expanded-roads-publication-receipt.json; 25 exact anonymous HTTP checks pass in build/verify/expanded-roads-hosted.json.

Decision 0034, Sites v26: nearby safe-point exit search restores walk input and canvas focus wherever parked. Dual-street driveway added per user markup. All 18 surroundings trees now use a shared 1,000-leaf/branch canopy and existing botanical atlas. Context 262,440 triangles/974,696 bytes, zero added texture allocations. 60 web/321 Python tests and bounded visual driveway/tree/street-exit review pass; 25 anonymous exact-file checks pass in build/verify/trees-driveway-exit-hosted.json. Source commit ff3981d32f3a67fcedde0ab7f43a2d48e4e7ed3c; receipt build/sites/trees-driveway-exit-publication-receipt.json. Preview stopped; physical-device performance unqualified.

Layout switching follow-up: the layout selector remains enabled in driving mode. Switching clears held input and halts the car, then preserves car transform, view choice and suspended walking controls instead of exiting. Local still-frame UI check selected Bailey v2 and retained the driving HUD.
