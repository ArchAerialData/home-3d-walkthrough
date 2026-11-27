# Captain Toad and fuller foliage verification

2026-11-26. Native source: `source/blender/captain-toad.blend`; input FBX and
textures under `assets/models/captain-toad`. Rebuild with
`python scripts/build/captain_toad.py`, then `npm run web:build`.
Context rebuild: `python scripts/build/neighborhood_context.py`.

Native save/reopen/export: 29 skin joints, 3,494 triangles, idle/walk/run clips,
465,564-byte delivery asset. Exact source and asset hashes are recorded in
`build/captain-toad/verification.json` and staged metadata. Source mesh topology,
UVs and skin weights are retained. Imported incidental action was removed before
authoring the three deliberate loops.

Context revision 6: 18 shared detailed crowns, 1,000 leaves per crown, leaf
coverage scale 1.5, 262,440 expanded triangles and 974,632 bytes. No new textures.
Existing crown positions/envelopes, street lamps and driveway are retained.

Verification:
- 65 web tests pass, including character asset/skin/clip contracts, complete
  circuits against all four furniture inventories, oriented forward/reverse
  impacts, independently moving joints, bounce/settle and bounded integration.
- 321 Python tests pass.
- Local in-app review uses `qa=1&still=1`, one 720x480 render per action.
  Idle, walking indoors, fuller foliage, airborne upside-down tumble and resumed
  running after landing were visually inspected. No continuous rendering test.
- Closed entry and patio doors opened, allowed passage and closed behind him;
  Caillou progressed to the final return leg without blocking. Bailey v3 reached
  return leg 10 with no blockage. All variants' static routes are CPU-validated.
- Banish hides the model and disables updates; reload preserves Summon Toad;
  summoning and changing to Bailey v3 restores roaming. No browser errors in the
  final focused review.

Scope limits: model-specific articulated cartoon dynamics, conservative 2D
structure collisions and a ground plane. No per-limb rigid-body contacts or
terrain-height solver. No stress suite, native render or physical-phone test.
Publication and exact anonymous HTTP delivery receipt will be recorded below.

Published as Sites version 27 at the existing public URL. Commit `8d12a2cbea4cd491476fff0d99e024080a404286`; receipt `build/sites/captain-toad-publication-receipt.json`. Anonymous sequential HTTP delivery passes all 26 exact-file checks (including character GLB, context GLB, metadata, notices and bundle), recorded in `build/verify/captain-toad-hosted-delivery.json`. Hosted rendering was not repeated under the low-load constraint. The owned local preview server was stopped and QA tab closed.

## Sound, outdoor start and closed exterior doors

Follow-up: synthesized original Web Audio impact/squeal/falling pitch, bounce and recovery cues; gesture-unlocked, distance-attenuated, event-rate-limited, saved mute preference and silent while banished. No audio download or third-party recording. No claim of authentic game voice clips. Outdoor start is HTML feet `[1,-60]`, 5.395 m ahead of the parked Lexus; initial 12-second pause plus an extended open driveway/lawn circuit before the indoor tour. All four route sets pass. A driving simulation confirms a straight drive from the parked spawn reaches the NPC. Both entry leaves and dining/patio door now default to closed at initial load and Reset View, after authored-pose geometry checks. Existing clips and manual controls are preserved.

67 web tests and 321 Python tests pass. Audio scheduling/mute/gesture gating tested with a fake audio context; subjective listening and real-phone audio remain unqualified. No heavy rendering or stress suite run.

Summon follow-up: choose clear connected ground 1.4–3.6 m from the visitor (or beside the vehicle when driving), avoiding current door leaves, furniture and the car footprint. Find a route to the nearest tour destination in the navigation worker, retaining closed-door interaction. Navigation bounds now cover the expanded outdoor world. No valid nearby spot returns gracefully to prior roaming. Tests cover all four layouts, expanded fields, vehicle clearance and obstructed positions; total now 70 web tests. Focused one-frame UI check confirms all three exterior doors initially closed, mute toggle functioning without browser errors, nearby summon/replanning, and Bailey v2 switching while remaining in driving mode. No subjective listening or physical-phone qualification claimed.

Published sound/summon/closed-door/in-car-switch follow-up as Sites v28, commit `5fc6167483d9323d14d519b497ec9954fbb0284b`. Receipt: `build/sites/toad-sounds-summon-publication-receipt.json`. All 26 exact anonymous HTTP checks pass in `build/verify/toad-sounds-summon-hosted.json`. Preview stopped and owned tabs closed.

## Faster, smoother roaming

Walk speed .62 → .95 m/s; ordinary run 1.45 → 1.9 m/s. Acceleration/deceleration bounded to 3.5 m/s² and clip playback matched to speed. Most leg transitions retain movement; only every third leg has a 0.4-second pause (previously 2–4 seconds on every leg). Initial wait 12 → 3 seconds, summon pause .4 seconds, post-ragdoll pause .25 seconds. Landing over 4 m from the nearest circuit segment triggers a 2.6 m/s catch-up run toward the nearest circuit destination; it returns to ordinary pace within 1.5 m of the route. Door approaches are limited to .65 m/s and all collision/wait checks remain. No geometry, route clearances or door animation changes. CPU tests cover segment-based distance and speed transitions; 72 web / 321 Python tests pass. No continuous render or stress tests.

Pacing published as Sites v30, commit `393bc4147b13aa7edbb34c74e4b6191437ddbecf`. Receipt `build/sites/toad-pacing-publication-receipt.json`; all 26 exact anonymous HTTP checks passed in `build/verify/toad-pacing-hosted.json`.


- Fast carjack / night polish (decision 0036): implemented recovery sprint, safe player exit, brief collision-aware joyride, park/exit and resumed normal route. Added native flush porch/carport lighting, balanced indoor night fill, and supported fruit-plate placements in all Bailey layouts. Focused single-frame review completed with zero browser errors after correcting the scoped vertical placement contract; carjack phases idle/chase/ride/exit completed, player walking restored and NPC resumed walking with blockedTime=0. Published Sites v31 (commit 4ebfc16281503a7058ccbf7abeeb6fdb2a2543df). 77 web / 321 Python checks pass; 26 anonymous exact-file HTTP checks pass. Receipts: build/sites/toad-carjack-publication-receipt.json and build/verify/toad-carjack-hosted.json. Physical-phone/performance qualification remains outstanding.
