/** Presentation restrictions apply per mesh, including meshes rebound to hinges. */
export function applyOverlayVisibility(overlays,variantId,mode){
  for(const overlay of overlays.values()){
    overlay.object.visible=(overlay.spec.visibleVariantIds||[overlay.variantId]).includes(variantId);
    const hidden=new Set(overlay.spec.hiddenOverlayIds||[]),roof=new Set(overlay.spec.roofOverlayIds||[]);
    for(const entry of overlay.entries)entry.object.visible=!hidden.has(entry.id)&&(!roof.has(entry.id)||mode==='walk');
  }
}
