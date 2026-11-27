import test from 'node:test';import assert from 'node:assert/strict';
import {createToadAudio} from './toad-audio.js';
test('audio waits for a gesture, respects distance/mute/banishment, and persists preference',()=>{
 const events={},saved={};let ctx;
 const param=()=>({value:0,setValueAtTime(){},linearRampToValueAtTime(){},exponentialRampToValueAtTime(){}});
 class Context{constructor(){ctx=this;this.currentTime=0;this.state='running';this.oscillators=[];}createGain(){return {gain:param(),connect(){},disconnect(){}};}createBiquadFilter(){return {frequency:param(),connect(){},disconnect(){}};}createOscillator(){const o={frequency:param(),connect(){},disconnect(){},start(){},stop(){this.stopped=true;}};this.oscillators.push(o);return o;}close(){}}
 const a=createToadAudio({Context,storage:{getItem:k=>saved[k],setItem:(k,v)=>saved[k]=v},target:{addEventListener:(k,v)=>events[k]=v,removeEventListener(){}}});
 assert.equal(a.play('impact'),false);events.pointerdown();assert.equal(a.play('impact',5),true);assert.equal(ctx.oscillators.length,3);
 assert.equal(a.play('land'),false);ctx.currentTime=1;assert.equal(a.play('land',40),false);
 a.setMuted(true);assert.equal(saved['captain-toad-muted'],'true');assert.equal(a.play('recover'),false);
 a.setMuted(false);a.setPresent(false);assert.ok(ctx.oscillators.every(o=>o.stopped));assert.equal(a.play('impact'),false);
 a.setPresent(true);assert.equal(a.play('recover'),true);a.dispose();
});
