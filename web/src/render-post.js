import * as T from 'three';

/** One scene render, half-resolution depth contact shading, one composite.
 * Contrast-aware FXAA leaves low-contrast texture detail untouched. Its edge
 * decisions use a compressed luminance estimate; sampled color stays linear
 * until the final ACES/sRGB output. No duplicate scene or sharpening pass.
 */
export function createPostRenderer(renderer,scene,config,metersPerFoot){
  const available=renderer.extensions.has('EXT_color_buffer_float');
  let enabled=available,width=0,height=0,color,ao,stats=null;
  const postScene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,0,1),quad=new T.Mesh(new T.PlaneGeometry(2,2));
  quad.frustumCulled=false;postScene.add(quad);
  const vertexShader='varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}';
  const radius=config.radius_ft*metersPerFoot;
  const occlusion=new T.ShaderMaterial({depthTest:false,depthWrite:false,toneMapped:false,vertexShader,
    uniforms:{depthMap:{value:null},inverseProjection:{value:new T.Matrix4()},texel:{value:new T.Vector2()},projectionScale:{value:new T.Vector2()},
      radius:{value:radius},bias:{value:config.bias_ft*metersPerFoot},strength:{value:config.intensity},rangeFade:{value:config.range_fade_ft*metersPerFoot}},
    fragmentShader:`precision highp float;varying vec2 vUv;uniform sampler2D depthMap;uniform mat4 inverseProjection;
      uniform vec2 texel,projectionScale;uniform float radius,bias,strength,rangeFade;
      vec3 pos(vec2 uv){float d=texture2D(depthMap,uv).x;vec4 p=inverseProjection*vec4(uv*2.-1.,d*2.-1.,1.);return p.xyz/p.w;}
      void main(){float depth=texture2D(depthMap,vUv).x;if(depth>.999999){gl_FragColor=vec4(1.);return;}
        vec3 p=pos(vUv),r=pos(vUv+vec2(texel.x,0.)),l=pos(vUv-vec2(texel.x,0.)),u=pos(vUv+vec2(0.,texel.y)),d=pos(vUv-vec2(0.,texel.y));
        vec3 dx=abs(r.z-p.z)<abs(p.z-l.z)?r-p:p-l,dy=abs(u.z-p.z)<abs(p.z-d.z)?u-p:p-d,n=normalize(cross(dx,dy));
        float jitter=fract(sin(dot(floor(gl_FragCoord.xy),vec2(12.9898,78.233)))*43758.5453)*6.283185,occ=0.;
        vec2 uvRadius=projectionScale*radius/max(-p.z,.01);
        for(int i=0;i<8;i++){float a=float(i)*2.399963+jitter,scale=sqrt((float(i)+.5)/8.);vec2 uv=vUv+vec2(cos(a),sin(a))*uvRadius*scale;
          if(uv.x<0.||uv.x>1.||uv.y<0.||uv.y>1.)continue;vec3 delta=pos(uv)-p;float dist=length(delta);
          occ+=max((dot(n,delta)-bias)/max(dist,.0001),0.)*(1.-smoothstep(radius*.25,radius,dist))*(1.-smoothstep(radius,rangeFade,abs(delta.z)));}
        gl_FragColor=vec4(vec3(clamp(1.-strength*2.*occ/8.,.35,1.)),1.);}`});
  const composite=new T.ShaderMaterial({depthTest:false,depthWrite:false,toneMapped:true,vertexShader,
    uniforms:{colorMap:{value:null},depthMap:{value:null},aoMap:{value:null},aoTexel:{value:new T.Vector2()},colorTexel:{value:new T.Vector2()},nearFar:{value:new T.Vector2()},radius:{value:radius}},
    fragmentShader:`precision highp float;varying vec2 vUv;uniform sampler2D colorMap,depthMap,aoMap;uniform vec2 aoTexel,colorTexel,nearFar;uniform float radius;
      float viewZ(float d){return nearFar.x*nearFar.y/((nearFar.y-nearFar.x)*d-nearFar.y);}
      float perceptualLuma(vec3 color){float l=max(dot(color,vec3(.299,.587,.114)),0.);return sqrt(l/(1.+l));}
      vec3 fxaa(){vec3 nw=texture2D(colorMap,vUv+vec2(-1.,1.)*colorTexel).rgb,ne=texture2D(colorMap,vUv+colorTexel).rgb,
        sw=texture2D(colorMap,vUv-colorTexel).rgb,se=texture2D(colorMap,vUv+vec2(1.,-1.)*colorTexel).rgb,m=texture2D(colorMap,vUv).rgb;
        float a=perceptualLuma(nw),b=perceptualLuma(ne),c=perceptualLuma(sw),d=perceptualLuma(se),e=perceptualLuma(m);
        float low=min(e,min(min(a,b),min(c,d))),high=max(e,max(max(a,b),max(c,d)));
        if(high-low<max(.03125,high*.125))return m;
        vec2 dir=vec2(-((a+b)-(c+d)),(a+c)-(b+d));
        float reduce=max((a+b+c+d)*.03125,.0078125);dir=clamp(dir/(min(abs(dir.x),abs(dir.y))+reduce),vec2(-8.),vec2(8.))*colorTexel;
        vec3 rgbA=.5*(texture2D(colorMap,vUv-dir/6.).rgb+texture2D(colorMap,vUv+dir/6.).rgb);
        vec3 rgbB=rgbA*.5+.25*(texture2D(colorMap,vUv-dir*.5).rgb+texture2D(colorMap,vUv+dir*.5).rgb);float lm=perceptualLuma(rgbB);
        vec3 filtered=(lm<low||lm>high)?rgbA:rgbB;return mix(m,filtered,.8);}
      void main(){float center=viewZ(texture2D(depthMap,vUv).x),sum=0.,weight=0.;
        for(int i=0;i<4;i++){vec2 o=vec2(float(i==1||i==3),float(i>=2))-.5,uv=vUv+o*aoTexel;float z=viewZ(texture2D(depthMap,uv).x);
          float w=exp(-abs(z-center)/max(radius*.15,.001));sum+=texture2D(aoMap,uv).r*w;weight+=w;}
        float shade=weight>.0001?sum/weight:1.;gl_FragColor=vec4(fxaa()*shade,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`});
  function resize(){
    const size=renderer.getDrawingBufferSize(new T.Vector2());if(size.x===width&&size.y===height)return;
    width=Math.max(1,size.x);height=Math.max(1,size.y);color?.dispose();ao?.dispose();
    color=new T.WebGLRenderTarget(width,height,{type:T.HalfFloatType,format:T.RGBAFormat,depthBuffer:true,stencilBuffer:false});
    color.texture.colorSpace=T.LinearSRGBColorSpace;color.texture.generateMipmaps=false;color.depthTexture=new T.DepthTexture(width,height,T.UnsignedIntType);
    ao=new T.WebGLRenderTarget(Math.ceil(width*config.resolution_scale),Math.ceil(height*config.resolution_scale),{depthBuffer:false});ao.texture.generateMipmaps=false;
    occlusion.uniforms.depthMap.value=color.depthTexture;occlusion.uniforms.texel.value.set(1/width,1/height);
    composite.uniforms.colorMap.value=color.texture;composite.uniforms.depthMap.value=color.depthTexture;composite.uniforms.aoMap.value=ao.texture;
    composite.uniforms.aoTexel.value.set(1/ao.width,1/ao.height);composite.uniforms.colorTexel.value.set(1/width,1/height);
  }
  function render(view){
    if(!enabled){renderer.setRenderTarget(null);renderer.render(scene,view);stats={...renderer.info.render,fullscreenCalls:0};return;}
    resize();renderer.setRenderTarget(color);renderer.render(scene,view);stats={...renderer.info.render,fullscreenCalls:2};
    occlusion.uniforms.inverseProjection.value.copy(view.projectionMatrixInverse);occlusion.uniforms.projectionScale.value.set(view.projectionMatrix.elements[0]*.5,view.projectionMatrix.elements[5]*.5);
    composite.uniforms.nearFar.value.set(view.near,view.far);quad.material=occlusion;renderer.setRenderTarget(ao);renderer.render(postScene,camera);
    quad.material=composite;renderer.setRenderTarget(null);renderer.render(postScene,camera);
  }
  return{render,resize,setEnabled(value){enabled=available&&value;},snapshot(){return{enabled,available,depthBits:24,renderStats:stats,
    colorSize:[width,height],aoSize:[ao?.width||0,ao?.height||0],antialias:'contrast-aware-fxaa',fxaaOriginalWeight:.2,
    targetBytes:enabled?width*height*12+(ao?.width||0)*(ao?.height||0)*4:0};},dispose(){color?.dispose();ao?.dispose();quad.geometry.dispose();occlusion.dispose();composite.dispose();}};
}
