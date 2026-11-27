# Lightweight Lexus driving

User authorizes the proposed arcade driving mode: enter/exit, chase camera,
keyboard and simultaneous touch steering/pedals, rolling/steering wheels,
brake/reverse and reset to driveway. No physics engine or new textures.

Driving is confined to the existing paved driveway and L-shaped streets. The
whole car footprint is sampled against their union in bounded 120 Hz substeps,
preventing shortcuts through landscaping, house/fences and off road ends.
Speed is capped at 8 m/s forward and 3 m/s reverse. No suspension/crash simulation.

A separate Blender wheel rig and hash-bound manifest preserve the detailed
vehicle geometry/UVs/materials and original native source. Runtime pivot binding
uses the authored four wheel centers/12 component IDs. Existing doors close on
entry and remain interactive after parking. Car shadows are disabled while
moving to avoid continuously redrawing the house shadow map; restored on exit.

The walking collider follows the parked car. Exit tries clear adjacent points;
blocked exits leave the user driving with guidance. Walk bounds expand only to
cover authored roads. Menus, focus loss and hidden tabs stop vehicle input.
Day/night persists. Public driving uses the current render loop, no additional
renderer. Validate pure movement/collision logic and sequential small stills.
