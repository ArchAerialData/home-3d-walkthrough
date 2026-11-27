# Caillou exterior door verification

Status: native/reopened and independent glTF validation pass; runtime and release
acceptance remain in progress. Version 7 remains the last verified
public release. This supplement is intended to be bundled with the pending
rendering-clarity release; no new public completion is claimed.

[Decision 0014](decisions/0014-caillou-exterior-doors.md) records the user's
authorization for wooden rails/stiles and clear centers on exactly three
existing exterior leaves. Its source replacement set is `.000131`, `.000132`,
`.000133`, `.000134` and `.000178`; internal laundry leaf `.000206` stays intact.

The isolated source is `source/blender/caillou-exterior-doors.blend`.
Six wood/clear-center parts are grouped under three existing hinge bindings:
`door.entry.1`, `door.entry.2` and `door.dining.1`. The original open pose,
opening sizes, animation durations and collision positions remain authoritative.
The base house source/GLB and three original layouts remain protected.

## Native and delivery evidence

`build/caillou/exterior-doors.json` and `exterior-doors-saved-report.json`
both pass. The saved supplement contains six meshes, three hinge groups,
two shared materials and **1,302 triangles**. Each wood frame has 432 triangles;
each clear pane has two. The original source-envelope tolerance is 0.000001 m.
All 54 distributed native aperture rays hit glass with no opaque wood backing.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| `source/blender/caillou-exterior-doors.blend` | 6,471,571 | `2180c10dbe28e20d8074f969cbb5d37921ba31276301553d6f42c887e58a0020` |
| `build/caillou/caillou-exterior-doors.glb` | 235,448 | `34203dd14c084579fc9e52d48c2ab0aeaaccc99e36291ff1583c5510a1878888` |

`build/caillou/exterior-doors-glb-report.json` independently decodes the export
and passes inventory, material, pivot binding and bounds checks, with zero
measured bound difference from the native report. Its 27 projected aperture
rays confirm transparent glass and no opaque backing. Both reports retain the
production-house hash `3f6f8f43280ed83db627ab1504c4d1e6f838756828565292fb80560cdaa52be1`.

Wood reuses the existing honey-wood master, delivered at 1024 × 1024, plus
128 × 128 normal/ORM maps. The glass uses alpha 0.16, roughness 0.06 and two-sided
rendering, with depth writing and shadow casting disabled. This avoids an extra
transmission render pass on phones while keeping the center visibly transparent.
It does not add or alter the original exterior frames or hinges.

## Reproduction

```powershell
npm run caillou:doors
npm run caillou:doors -- --verify-existing
npm run web:assets
```

The first command authors, saves, reopens, exports and independently verifies the
supplement. The second rechecks the saved source/export without rebuilding them.
`build/caillou/exterior-doors-staging-report.json` passes independent staging:
six parts, three original-pivot bindings, the exact five source replacements and
unchanged house source. `web:assets` stages this supplement after the botanical,
Caillou and clarity stages. The combined production build and 321 Python /46 web
tests pass. Initial in-app review confirms the front door's center shows the
room behind it and its existing Close Door action moves the supplement. Complete
frame/collision, original-layout and matched visual acceptance remain pending.

## Remaining acceptance

- Runtime source-transform preservation and synchronized open/close/reset behavior.
- Existing source collision and interaction behavior, including touch operation.
- Original-layout restoration and matched open/closed visual acceptance.
- Complete hosted rendering/control verification when it can be performed safely.

The supplement is published in Sites version 8 under the user's explicit
instruction to publish without intensive testing after PC crashes/restarts.
`build/sites/clarity-publication-receipt.json` binds the successful deployment;
`build/verify/clarity-hosted-delivery.json` verifies its exact 235,448-byte GLB
along with the other public files. Native, reopened, glTF, staging, build/unit
and partial in-app review evidence above passed. The remaining integrated checks
were interrupted and must not be reported as passing. Physical iPhone/Android
performance remains untested. See [clarity verification](clarity-verification.md).
