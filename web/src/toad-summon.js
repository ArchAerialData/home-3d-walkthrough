import {blocked,segmentClear} from './navigation.js';
/** Find a nearby clear floor position, connected to the visitor when on foot. */
export function summonPoint(viewer,nav,doors=[],vehicle=null){
 const k=nav.metersPerFoot,origin={x:-viewer.z/k,z:viewer.x/k};
 const fromCar=vehicle&&viewer.x>vehicle[0]-.3&&viewer.x<vehicle[1]+.3&&viewer.z>vehicle[2]-.3&&viewer.z<vehicle[3]+.3;
 for(const radius of [1.4,2,2.8,3.6])for(let i=0;i<16;i++){
  const angle=i*Math.PI/8,p={x:origin.x+Math.cos(angle)*radius/k,z:origin.z+Math.sin(angle)*radius/k};
  if(blocked(p.x,p.z,nav,0,doors))continue;
  if(vehicle&&p.z*k>vehicle[0]-.5&&p.z*k<vehicle[1]+.5&&-p.x*k>vehicle[2]-.5&&-p.x*k<vehicle[3]+.5)continue;
  if(!fromCar&&!segmentClear(origin,p,nav,0,doors))continue;
  return p;
 }
 return null;
}
