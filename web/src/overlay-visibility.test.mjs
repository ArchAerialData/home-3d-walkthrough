import test from 'node:test';
import assert from 'node:assert/strict';
import {applyOverlayVisibility} from './overlay-visibility.js';
test('Patio roof follows walk/orbit and superseded wooden patio leaf stays hidden',()=>{
  const entry=id=>({id,object:{visible:true}});
  const patio={variantId:'caillou',object:{visible:false},spec:{roofOverlayIds:['roof']},entries:[entry('roof'),entry('sofa')]};
  const doors={variantId:'caillou',object:{visible:false},spec:{hiddenOverlayIds:['old-patio']},entries:[entry('old-patio'),entry('entry')]};
  const all=new Map([['patio',patio],['doors',doors]]);
  applyOverlayVisibility(all,'caillou','walk');assert.equal(patio.entries[0].object.visible,true);assert.equal(doors.entries[0].object.visible,false);assert.equal(doors.entries[1].object.visible,true);
  applyOverlayVisibility(all,'caillou','orbit');assert.equal(patio.entries[0].object.visible,false);assert.equal(patio.entries[1].object.visible,true);
  applyOverlayVisibility(all,null,'walk');assert.equal(patio.object.visible,false);assert.equal(doors.object.visible,false);
  applyOverlayVisibility(all,'caillou','walk');assert.equal(patio.object.visible,true);assert.equal(patio.entries[0].object.visible,true);assert.equal(doors.entries[0].object.visible,false);
});
