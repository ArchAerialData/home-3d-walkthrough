import test from 'node:test';
import assert from 'node:assert/strict';
import {Texture,MeshStandardMaterial,SRGBColorSpace,RepeatWrapping} from 'three';
import {applyClarityTextures} from './texture-clarity.js';

test('Higher color images preserve sampler, UV transforms, shader factors and shared texture identity',()=>{
  const texture=new Texture({width:512,height:512});texture.colorSpace=SRGBColorSpace;texture.channel=1;
  texture.wrapS=RepeatWrapping;texture.offset.set(.2,.3);texture.repeat.set(3,4);texture.rotation=.2;texture.flipY=false;texture.updateMatrix();
  const materials=['one','two'].map(id=>{const m=new MeshStandardMaterial({map:texture,roughness:.7});m.userData.source_id=id;return m;});
  const record={url:'oak.jpg',sha256:'hash',source_image_sha256:'old',sourceWidth:512,sourceHeight:512,width:1024,height:1024,slot:'map',colorSpace:'srgb',materialIds:['one','two'],family:'oak'};
  const image={width:1024,height:1024};const result=applyClarityTextures(new Set(materials),[record],new Map([['oak.jpg',image]]),16);
  assert.equal(result.materials,2);assert.equal(materials[0].map,materials[1].map);assert.notEqual(materials[0].map,texture);
  for(const key of ['channel','wrapS','wrapT','magFilter','minFilter','flipY','colorSpace'])assert.equal(materials[0].map[key],texture[key]);
  assert.deepEqual(materials[0].map.matrix.toArray(),texture.matrix.toArray());assert.equal(materials[0].roughness,.7);
  assert.equal(materials[0].map.image,image);assert.equal(materials[0].map.anisotropy,8);
});

test('Clarity rejects an undeclared image size or changed source-map contract',()=>{
  const material=new MeshStandardMaterial();material.userData.source_id='one';
  const record={url:'oak.jpg',sha256:'hash',sourceWidth:512,sourceHeight:512,width:1024,height:1024,slot:'map',colorSpace:'srgb',materialIds:['one']};
  assert.throws(()=>applyClarityTextures(new Set([material]),[record],new Map([['oak.jpg',{width:1024,height:1024}]]),8),/Original color map/);
  assert.throws(()=>applyClarityTextures(new Set([material]),[record],new Map([['oak.jpg',{width:512,height:512}]]),8),/image contract/);
});
