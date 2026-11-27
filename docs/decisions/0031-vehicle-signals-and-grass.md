# Vehicle signals, open-ground driving and driver camera

User supersedes decision 0030's paved-only restriction: permit all open ground,
including grass and curbs. Keep world bounds, solid source/patio colliders,
tree trunks, lighting posts and the drainage depression blocked. Oriented-box
collision tests replace road-union containment; blocked motion tries sliding
along the obstacle, and slow steering has a tighter maximum lock. Curbs cause a
small chassis lift rather than stopping the car. No rigid-body engine.

Five small rear lens inserts are authored in the separate Blender driving rig
and exported as a 60-triangle signal supplement. Red brake lights respond to
braking (including decelerating with the opposite pedal); white reverse lamps
light during reverse selection/motion. They add emissive surfaces, not dynamic
shadow lights. Original car geometry and materials remain untouched.

Driver view uses a native-authored left-seat eye position, with clamped mouse/
touch look. C or the camera button toggles it; chase view remains available.
Retain safe park/exit, reset, focus cancellation and low-load verification.
