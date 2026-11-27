# 0036 — Fast Toad retaliation, night balance and table support

User authorizes a quick cartoon carjacking after a vehicle impact: recover,
sprint at 10 m/s, approach the driver door, safely eject the player to normal
walking, drive at roughly 2.8 m/s for at most five seconds/ten meters, park,
exit, and resume normal routing. Another impact is required to rearm it.
The existing collision solver remains authoritative. A blocked joyride parks
early. Banishing, summoning, changing layouts or reclaiming the car cancels
the prank. Navigation now routes around the current parked vehicle.

Two flush fixtures are authored under the existing carport and porch ceiling
in the separate neighborhood Blender source. Front street illumination grows;
14 outdoor point lights use no additional shadow maps. Indoor night environment
fill rises from .12 to .19, ambient/hemisphere factor from .32 to .48, while
point-light factor falls from 1.8 to 1.65 to limit concentrated bright spots.
Day lighting is unchanged.

The retained dining fruit ensemble moves as a unit onto each Bailey tabletop.
Native placement manifests preserve its mesh details. Placement validation
permits a lift of at most 2 cm only for the 15 explicitly identified dining-bowl
source components in Bailey variants; all other translations remain horizontal.
Caillou and the base house asset remain unchanged.

Verification uses CPU tests, native export checks and bounded single-frame
720x480 review. No render loop, stress test or physical-phone qualification.
