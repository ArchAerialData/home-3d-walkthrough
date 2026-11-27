# 0024: Three Bailey interior-design mockups

The user authorizes Bailey v1, Bailey v2 and Bailey v3, including new assets,
finishes and furniture rearrangements based only on their Pinterest Interior
board. Caillou must remain unchanged, and Bailey must use the original normal
TV. This is a scoped exception to fidelity/placement rules for Bailey only.

References inspected in-app on 2026-11-26:
- https://www.pinterest.com/baileydodsonsmith/interior/
- https://www.pinterest.com/baileydodsonsmith/interior/materials-board/
- https://www.pinterest.com/baileydodsonsmith/interior/bathroom/

Visible inspiration: warm timber cabinetry, paper globe lamps, low timber-framed
seating, burgundy/blue material boards, plaid, geometric textiles, striped
banquettes, checker floors, green/blue rectangular tiles and wood vanities.
Signed-out browsing limited deeper access; do not claim all 792 pins reviewed.
No Pinterest photographs are redistributed as textures or artwork. These are
original geometric and procedural-texture interpretations of the visible ideas.

v1 Walnut & Olive: warm timber, olive accents, textured sand upholstery,
rectangular coffee/dining tables and paper globe lamps.
v2 Burgundy & Blue: wine cabinetry, powder blue upholstery, plaid rugs,
a conversation chair arrangement, round pedestal tables and cube lamps.
v3 Oak & Sea Glass: pale timber/cream, sea-glass tile, striped dining bench,
chaise seating and stone-topped coffee table.

The three separate Blender supplements author geometry, packed finish images,
material-ID bindings, hidden original IDs and replacement furniture colliders.
Base house and Caillou sources remain immutable. The original living TV pair
source.mesh.000531/.000532 stays visible for Bailey; Caillou TV and bottles are
not shared with Bailey. Patio, exterior doors, detailed car and corrected
neighborhood context are shared once, avoiding duplicate assets/rigs.

Runtime finish changes assign separate native-exported materials to existing
meshes and compatible render batches; original material instances restore on
return to Caillou. Only explicit furniture collider indices 43,46,47,48,49,50
are replaced. Structural collisions and door animations remain intact. Keep
normal house walls/openings; rearrangement permission does not require removing
structural walls. All versions use original style 0 as their structure.

Expose four named presentations in the menu, retaining Caillou as default.
Original three layouts remain available in data/API but hidden from this menu.
Low-load checks only; full rendering and physical-phone qualification remain
outstanding. Procedural texture carriers are hidden and add no visible geometry.
