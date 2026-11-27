# 0021 — Replace crude car panels and correct US driver side

The user rejected the initial car's detail and intersections and explicitly
requested left-hand drive. Replace the approximate car geometry while preserving
driveway placement, white finish, approximate RX350 dimensions and four opening
side doors. The native Blender supplement remains the authoring source.

Revision 2 uses sculpted side skins that stop at door seams and follow actual
wheel openings, curved hood/roof, bounded window apertures, spindle grille with
recessed bumper cheeks, multi-element lights, annular tires, split-spoke alloys,
brake rotors/calipers, door cards, seat detailing and a separate steering assembly.
Local +X maps to the vehicle's physical left when facing the nose; prior labels
and steering used the opposite side. Correct both labels and steering, not just
a cosmetic name. The four existing generic viewer actions remain compatible.

Native geometry tests check door painted panels against fixed painted body and
wheels at five poses (20 checks). A discovered front-pillar/jamb overlap was
corrected by adjusting hinge clearance and pillar thickness. This scoped check
does not claim that every pair of decorative surfaces is disjoint. Renderer-free
glTF tests independently verify left-hand drive, outward door motion, stationary
unrelated components and visibility. A small CPU depth-buffer shape diagram
supports silhouette inspection without Blender/GPU rendering. Still an authored
approximation, not factory CAD or a licensed exact vehicle model.
