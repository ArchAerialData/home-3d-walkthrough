import {distanceToSegmentSquared} from './navigation.js';
export const TOAD_PACE={walk:.95,run:1.9,catchUp:2.6,door:.65,acceleration:3.5};
export function distanceFromCircuit(point,circuit){
 let distance=Infinity;
 for(const leg of circuit.legs)for(let i=1;i<leg.path.length;i++){
  const a=leg.path[i-1],b=leg.path[i];distance=Math.min(distance,distanceToSegmentSquared(point.x,point.z,[a.x,a.z],[b.x,b.z]));
 }
 return Math.sqrt(distance)*circuit.nav.metersPerFoot;
}
export function approachSpeed(current,target,dt){return current+Math.max(-TOAD_PACE.acceleration*dt,Math.min(TOAD_PACE.acceleration*dt,target-current));}
