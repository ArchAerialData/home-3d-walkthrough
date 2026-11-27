# Nearby car exits, dual driveway and detailed outdoor trees

The user authorizes normal walking from wherever the vehicle is parked, a second
driveway approach to the perpendicular street in their marked area, and detailed
leaves/branches replacing every blocky surroundings tree.

Vehicle exit now searches nearby safe walking positions rather than rejecting
the action when six fixed offsets overlap collision footprints. It restores
walking input and canvas focus at the selected nearby position. Solid obstacles
remain active; the vehicle stays parked. E and touch exit use the same path.

The context source adds a 4.5 m wide second driveway along E=-10.75, connecting
the existing apron to Long Branch, with a matching curb opening. This follows
the user's sketch; dimensions are estimated.

All 18 context trees use the existing deterministic botanical generator and the
same leaf/bark atlas as the original detailed tree. A single shared canopy mesh
contains 1,000 individual leaves and connected branches, with per-tree transforms.
Native Blender uses the real botanical material. Delivery exports a lightweight
placeholder binding and reuses the already-loaded botanical material at runtime.
The existing original tree and all house/interior geometry remain unchanged.

Context delivery: 26 objects, nine unique glTF meshes, 262,440 instanced triangles,
974,696 bytes and zero additional texture allocations. One canopy datablock is
shared across all 18 trees. New foliage does not cast dynamic shadows.

Validation: 60 web and 321 Python tests pass, including restored movement after
exits near obstacles and throughout expanded outdoors, shared tree geometry and
material bindings. Bounded in-app single-frame review confirms dual driveway,
detailed trees and street exit after turning, with no observed console errors.
No stress tests or physical-device performance qualification were performed.
