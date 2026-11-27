import test from 'node:test';
import assert from 'node:assert/strict';
import {selectRenderQuality} from './render-quality.js';

test('Phone detail rises from the old 1.5x ceiling to 2x with bounded portrait/landscape buffers',()=>{
  for(const devicePixelRatio of[2,3])for(const[width,height]of[[390,844],[844,390]]){
    const quality=selectRenderQuality({width,height,devicePixelRatio,touch:true});
    assert.equal(quality.pixelRatio,2);assert.equal(quality.drawingBuffer.pixels,1_316_640);
    assert.ok(quality.drawingBuffer.pixels>width*height*1.5**2);
    assert.ok(quality.drawingBuffer.pixels<=1_600_000);
  }
});

test('Desktop 1x displays receive modest supersampling and high-DPI displays remain bounded',()=>{
  const normal=selectRenderQuality({width:1280,height:720,devicePixelRatio:1});
  assert.equal(normal.pixelRatio,1.25);assert.deepEqual(normal.drawingBuffer,{width:1600,height:900,pixels:1_440_000});
  const retina=selectRenderQuality({width:1280,height:720,devicePixelRatio:3});
  assert.ok(retina.pixelRatio>2);assert.ok(retina.pixelRatio<=2.5);assert.ok(retina.drawingBuffer.pixels<=5_000_000);
});

test('Pixel and GPU dimension limits are hard caps even for ultra-wide or huge viewports',()=>{
  for(const touch of[false,true])for(const[width,height]of[[5000,3000],[7680,4320],[18000,200],[200,18000]]){
    const q=selectRenderQuality({width,height,devicePixelRatio:4,touch,maxTextureSize:4096});
    assert.ok(q.drawingBuffer.pixels<=q.maxPixels);assert.ok(q.drawingBuffer.width<=4096&&q.drawingBuffer.height<=4096);
    assert.ok(q.pixelRatio>0&&q.pixelRatio<=q.targetPixelRatio);
  }
});

test('Invalid inputs fail before allocation and transient zero-sized viewports stay finite',()=>{
  for(const bad of[{width:-1},{height:Infinity},{devicePixelRatio:NaN},{devicePixelRatio:0},{maxTextureSize:0}])
    assert.throws(()=>selectRenderQuality({width:390,height:844,...bad}),/Invalid/);
  const zero=selectRenderQuality({width:0,height:0,touch:true});assert.ok(Number.isFinite(zero.pixelRatio));assert.equal(zero.drawingBuffer.pixels,1);
});
