# 0035 — Captain Toad, cartoon collisions and fuller canopies

The user authorizes the supplied Dola Captain Toad model, idle/walk/run animation,
outdoor/indoor roaming with existing doors, a persistent banish/summon control,
vehicle-triggered ragdoll behavior, and denser surrounding trees.

The supplied FBX, its skin weights, topology and texture detail are retained in a
separate Blender 5.3 source. Height is an estimated 0.9 m. Three in-place skeletal
clips drive a shared NPC across Caillou and all Bailey variants. The original
house source, car geometry and furniture are not modified.

Routes are generated against each presentation's collision inventory, with
explicit room centres for the return journey. Native door clips open near Toad;
he waits for leaf clearance and closes only doors he opened, once both he and
the viewer are clear. Exceptional detours use the existing navigation worker.

Vehicle impacts use an oriented car footprint, ballistic torso, spring-damped
limb joints, ground bounces, boundary rebound and automatic recovery. This is a
bounded lightweight cartoon ragdoll, not a general rigid-body physics engine or
per-triangle collision simulation. No physics dependency, new light, or dynamic
shadow map is added. Banish hides the whole character and stops updates; local
storage remembers the visitor's choice. Summon restores him.

The 18 context canopies reuse one native mesh and the existing botanical atlas.
Leaf blades expand 1.5x around their attachments within existing crown bounds;
triangle, draw object and texture counts stay unchanged. The original detailed
house tree remains intact.

License and supplied attribution: `assets/models/captain-toad/SOURCE.md`.
Credit appears in the menu and public third-party notices.

Follow-up authorization adds original synthesized cartoon impact/flying/bounce/recovery sounds with persistent mute and proximity attenuation. The NPC starts farther outdoors in front of the parked car and lingers on the lawn/driveway before visiting indoors. The two front leaves and rear patio door start closed (and reset closed), using existing clips. Authored model/reference pose validation still occurs before these runtime starting poses are applied.

Summon places Toad in a nearby clear, connected location and replans toward the nearest circuit destination off-thread. Expanded outdoor bounds permit summons across the drivable area. When driving, summon anchors to the vehicle rather than its trailing camera. The layout selector is no longer disabled in the car; layout changes halt motion but retain vehicle position and camera mode.

Pacing follow-up authorizes faster locomotion, shorter pauses and catch-up after a large launch. Movement accelerates smoothly with matching animation playback; most room-leg transitions are continuous. Distance from route segments drives catch-up hysteresis (enter beyond 4 m, leave within 1.5 m), with the existing collision and door checks preserved.
