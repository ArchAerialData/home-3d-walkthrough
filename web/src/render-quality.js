/** Stable resolution policy: improve small-screen detail without allocating an
 * unbounded Retina/4K render target. Ratios change only when viewport/DPR changes. */
export function selectRenderQuality({width,height,devicePixelRatio=1,touch=false,maxTextureSize=16384}){
  if(!Number.isFinite(width)||width<0||!Number.isFinite(height)||height<0
    ||!Number.isFinite(devicePixelRatio)||devicePixelRatio<=0
    ||!Number.isFinite(maxTextureSize)||maxTextureSize<1)throw new Error('Invalid render dimensions or device limits.');
  const cssWidth=Math.max(1,Math.floor(width)),cssHeight=Math.max(1,Math.floor(height));
  const maxPixels=touch?1_600_000:5_000_000;
  const targetPixelRatio=touch?Math.min(Math.max(devicePixelRatio,1),2):Math.min(Math.max(devicePixelRatio,1.25),2.5);
  const textureLimit=Math.floor(maxTextureSize);
  const pixelRatio=Math.min(targetPixelRatio,Math.sqrt(maxPixels/(cssWidth*cssHeight)),textureLimit/cssWidth,textureLimit/cssHeight);
  const bufferWidth=Math.max(1,Math.floor(cssWidth*pixelRatio)),bufferHeight=Math.max(1,Math.floor(cssHeight*pixelRatio));
  return{pixelRatio,targetPixelRatio,maxPixels,deviceClass:touch?'phone':'desktop',anisotropy:8,
    drawingBuffer:{width:bufferWidth,height:bufferHeight,pixels:bufferWidth*bufferHeight}};
}
