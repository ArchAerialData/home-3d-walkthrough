import test from 'node:test';
import assert from 'node:assert/strict';
import {Group,Mesh,BoxGeometry,MeshStandardMaterial,Vector3} from 'three';
import {bindOverlayRigs} from './overlay-rigs.js';

test('Supplement keeps its authored position, then follows the existing hinge and presentation visibility',()=>{
  const scene=new Group(),pivot=new Group();pivot.position.set(3,0,2);pivot.rotation.y=.7;scene.add(pivot);
  const object=new Group(),group=new Group(),mesh=new Mesh(new BoxGeometry(1,2,.04),new MeshStandardMaterial());
  group.userData={overlay_group_id:'door.glazing',source_parent_id:'door.entry.1.pivot',door_id:'door.entry.1'};mesh.userData.overlay_id='glass';
  mesh.position.set(3.5,1,2);group.add(mesh);object.add(group);scene.add(object);scene.updateMatrixWorld(true);
  const before=mesh.getWorldPosition(new Vector3()),overlay={object,spec:{rigs:[{doorId:'door.entry.1',groupId:'door.glazing',parentSourceId:'door.entry.1.pivot',meshIds:['glass'],worldMatrix:group.matrixWorld.toArray()}]}};
  const rigs=bindOverlayRigs(new Map([['doors',overlay]]),new Map([['door.entry.1',pivot]]));scene.updateMatrixWorld(true);
  assert.ok(mesh.getWorldPosition(new Vector3()).distanceTo(before)<1e-12);assert.equal(mesh.userData.door_id,'door.entry.1');
  pivot.rotation.y+=Math.PI/2;scene.updateMatrixWorld(true);assert.ok(mesh.getWorldPosition(new Vector3()).distanceTo(before)>.5);
  object.visible=false;rigs.setVisibility();assert.equal(group.visible,false);object.visible=true;rigs.setVisibility();assert.equal(group.visible,true);
  rigs.dispose();assert.equal(group.parent,null);
});
