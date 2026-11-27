/** Original synthesized cartoon cues; no downloaded voices or audio assets. */
export function createToadAudio({Context=globalThis.AudioContext||globalThis.webkitAudioContext,storage,target=globalThis.window}={}){
 let context=null,master=null,muted=false,present=true,last=-Infinity;
 try{storage??=globalThis.localStorage;muted=storage?.getItem('captain-toad-muted')==='true';}catch{}
 const active=new Set();
 function gain(){if(master)master.gain.setValueAtTime(muted||!present?0:.16,context.currentTime);}
 function unlock(){if(!Context)return;try{if(!context){context=new Context();master=context.createGain();master.connect(context.destination);gain();}if(context.state==='suspended')context.resume().catch(()=>{});}catch{}}
 target?.addEventListener('pointerdown',unlock);target?.addEventListener('keydown',unlock);
 function tone(time,duration,start,end,volume,type='triangle'){
  const o=context.createOscillator(),g=context.createGain(),f=context.createBiquadFilter();
  o.type=type;o.frequency.setValueAtTime(start,time);o.frequency.exponentialRampToValueAtTime(end,time+duration);
  f.type='lowpass';f.frequency.value=2200;
  g.gain.setValueAtTime(0,time);g.gain.linearRampToValueAtTime(volume,time+.015);g.gain.exponentialRampToValueAtTime(.001,time+duration);
  o.connect(f);f.connect(g);g.connect(master);active.add(o);
  o.onended=()=>{active.delete(o);o.disconnect();f.disconnect();g.disconnect();};o.start(time);o.stop(time+duration+.02);
 }
 function play(kind,distance=0){
  if(muted||!present||!context||context.state!=='running'||distance>35)return false;
  const now=context.currentTime;if(now-last<.09)return false;last=now;
  const v=1/(1+(Math.max(0,distance)/10)**2),t=now+.01;
  if(kind==='impact'){tone(t,.13,150,55,.9*v);tone(t+.035,.2,580,1150,.6*v,'square');tone(t+.19,.65,1100,340,.55*v);}
  else if(kind==='land'){tone(t,.20,220,65,.65*v);tone(t+.025,.18,440,180,.25*v);}
  else if(kind==='recover'){tone(t,.12,520,700,.35*v);tone(t+.16,.20,680,1050,.35*v);}
  else return false;
  return true;
 }
 return {play,unlock,get muted(){return muted;},setMuted(value){muted=!!value;gain();try{storage?.setItem('captain-toad-muted',String(muted));}catch{}},setPresent(value){present=!!value;gain();if(!present)for(const o of active)try{o.stop();}catch{}},
  dispose(){target?.removeEventListener('pointerdown',unlock);target?.removeEventListener('keydown',unlock);context?.close();}};
}
