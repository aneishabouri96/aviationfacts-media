// ---------------- shadow-casting depth material that respects the roof opening ----------------
const depthMat=new THREE.MeshDepthMaterial({depthPacking:THREE.RGBADepthPacking});
depthMat.onBeforeCompile=sh=>{sh.uniforms.uInv=uInv;Object.assign(sh.uniforms,DU);
 sh.vertexShader='uniform mat4 uInv;varying vec3 vMP;\n'+sh.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvMP=(uInv*modelMatrix*vec4(position,1.)).xyz;');
 sh.fragmentShader=sh.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vMP;'+DMG).replace('void main() {','void main() {\nif(holeSD(vMP)>0.)discard;');};
depthMat.customProgramCacheKey=()=>'holeDepth';
// landing gear: the model's 'aerial_atc' mesh holds gear, antennas and window parts; keep only the main + nose gear
function gearOnly(mm){mm=mm.clone();mm.onBeforeCompile=sh=>{sh.uniforms.uInv=uInv;
 sh.vertexShader='uniform mat4 uInv;varying vec3 vMP;\n'+sh.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvMP=(uInv*modelMatrix*vec4(position,1.)).xyz;');
 sh.fragmentShader=sh.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vMP;').replace('#include <map_fragment>','#include <map_fragment>\nbool mg=vMP.y<-3.55&&abs(vMP.x)>1.4&&abs(vMP.x)<3.35&&vMP.z>-.9&&vMP.z<.5;bool ng=abs(vMP.x)<.5&&vMP.z>10.4&&vMP.z<11.75&&vMP.y<-4.3;if(!(mg||ng))discard;');};
 mm.customProgramCacheKey=()=>'gearOnly';return mm;}
const gearDepth=new THREE.MeshDepthMaterial({depthPacking:THREE.RGBADepthPacking});
gearDepth.onBeforeCompile=sh=>{sh.uniforms.uInv=uInv;sh.vertexShader='uniform mat4 uInv;varying vec3 vMP;\n'+sh.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvMP=(uInv*modelMatrix*vec4(position,1.)).xyz;');
 sh.fragmentShader=sh.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vMP;').replace('void main() {','void main() {\nbool mg=vMP.y<-3.55&&abs(vMP.x)>1.4&&abs(vMP.x)<3.35&&vMP.z>-.9&&vMP.z<.5;bool ng=abs(vMP.x)<.5&&vMP.z>10.4&&vMP.z<11.75&&vMP.y<-4.3;if(!(mg||ng))discard;');};
gearDepth.customProgramCacheKey=()=>'gearDepth';
// ---------------- load the 737 ----------------
new GLTFLoader().load('models/b737.glb',g=>{const m=g.scene;const b=new THREE.Box3().setFromObject(m),s=new THREE.Vector3(),c=new THREE.Vector3();b.getSize(s);b.getCenter(c);m.position.sub(c);
 window.dims=[s.x,s.y,s.z];
 m.traverse(o=>{if(o.isMesh){const mm=o.material;const nm=(mm.name||'');o.castShadow=true;o.receiveShadow=true;
   if(/^b737_paint_(top|side|bottom)$/.test(nm)){mm.map=white;mm.color.set(0xffffff);mm.metalness=.2;mm.roughness=.33;livery(mm);o.customDepthMaterial=depthMat;}
   if(/nac_paint/.test(nm)){mm.map=null;mm.color.set(0xd9dce0);mm.metalness=.85;mm.roughness=.22;}
   if(/wing_paint/.test(nm)){mm.map=null;mm.color.set(0xc9ccd0);mm.metalness=.4;mm.roughness=.4;} mm.needsUpdate=true;}});
 window.M=m;m.traverse(o=>{if(o.isMesh&&o.name==='eal_1')o.visible=false;if(o.isMesh&&o.name==='aerial_atc'){o.material=gearOnly(o.material);o.customDepthMaterial=gearDepth;}});plane.add(m);
 {plane.updateMatrixWorld(true);const rc=new THREE.Raycaster(),paint=[];m.traverse(o=>{if(o.isMesh&&o.visible&&/b737_paint/.test(o.material.name||''))paint.push(o);});
  const yc=-2.45,NZ=24,NA=16,A=0.62,pos=[],idx=[];const z0=8.45,z1=13.55;
  for(let i=0;i<=NZ;i++){const z=z0+(z1-z0)*i/NZ;let ys=[];for(const sx of[-1.18,1.18]){rc.set(new THREE.Vector3(sx,-9,z),new THREE.Vector3(0,1,0));const h=rc.intersectObjects(paint,false)[0];if(h)ys.push(h.point.y);}
   const y=ys.length?ys.reduce((a,b)=>a+b)/ys.length:-4.2;const r=Math.hypot(1.18,y-yc)+.004;
   for(let j=0;j<=NA;j++){const a=-A+2*A*j/NA;pos.push(Math.sin(a)*r,yc-Math.cos(a)*r,z);}}
  for(let i=0;i<NZ;i++)for(let j=0;j<NA;j++){const a=i*(NA+1)+j,b=a+NA+1;idx.push(a,a+1,b,a+1,b+1,b);}
  const gg=new THREE.BufferGeometry();gg.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));gg.setIndex(idx);gg.computeVertexNormals();
  const pmat=new THREE.MeshStandardMaterial({color:0xffffff,map:white,metalness:.2,roughness:.33});pmat.name='b737_paint_patch';livery(pmat,{noHole:true});
  const pmesh=new THREE.Mesh(gg,pmat);pmesh.castShadow=true;plane.add(pmesh);}
 document.fonts.ready.then(()=>{drawAtlas();window.ready=true;});});
DU.uCut.value=1;proxGap.visible=false;proxA.visible=proxF.visible=false;doorG.visible=false;

// ---------------- tyre smoke (world-fixed soft billboards, left behind on the runway) ----------------
const smokeTex=ctex(128,128,(g,w,h)=>{for(let i=0;i<14;i++){const x=64+(rnd()-.5)*50,y=64+(rnd()-.5)*40,s=lerp(18,40,rnd());const gr=g.createRadialGradient(x,y,0,x,y,s);gr.addColorStop(0,'rgba(255,255,255,.5)');gr.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=gr;g.fillRect(0,0,w,h);}});
smokeTex.wrapS=smokeTex.wrapT=THREE.ClampToEdgeWrapping;smokeTex.repeat.set(1,1);
const SMK=[];
const smA=new THREE.InstancedBufferAttribute(new Float32Array(200),1);const smG=new THREE.PlaneGeometry(1,1);smG.setAttribute('aA',smA);
const smMat=new THREE.ShaderMaterial({transparent:true,depthWrite:false,fog:true,uniforms:THREE.UniformsUtils.merge([THREE.UniformsLib.fog,{map:{value:smokeTex}}]),
 vertexShader:`attribute float aA;varying float vA;varying vec2 vUv;
#include <fog_pars_vertex>
void main(){vA=aA;vUv=uv;vec4 mvPosition=viewMatrix*vec4((instanceMatrix*vec4(0.,0.,0.,1.)).xyz,1.);float s=length(instanceMatrix[0].xyz);mvPosition.xy+=position.xy*s;gl_Position=projectionMatrix*mvPosition;
#include <fog_vertex>
}`,
 fragmentShader:`uniform sampler2D map;varying float vA;varying vec2 vUv;
#include <fog_pars_fragment>
void main(){float a=texture2D(map,vUv).a*vA;vec3 c=mix(vec3(.62,.63,.65),vec3(.95,.95,.96),vUv.y);gl_FragColor=vec4(c,a);
#include <fog_fragment>
}`});
const smMesh=new THREE.InstancedMesh(smG,smMat,200);smMesh.frustumCulled=false;smMesh.renderOrder=6;scene.add(smMesh);
function spawnSmoke(list,n,bigness){for(const w of list)for(let i=0;i<n;i++)SMK.push({p:w.clone().add(new THREE.Vector3((rnd()-.5)*.8,.05+rnd()*.25,(rnd()-.5)*1.5)),t0:w.t0+rnd()*.1,v:new THREE.Vector3((rnd()-.5)*1.6+1.0,lerp(.1,.6,rnd()),lerp(-2,6,rnd())*bigness),s0:lerp(.6,1.1,rnd())*bigness,fw:lerp(10,26,rnd())*Math.sqrt(bigness),gr:lerp(1.6,3.,rnd())*bigness,life:lerp(1.4,2.6,rnd()),b:lerp(.45,.8,rnd())});}
function updateSmoke(u){let k=0;const _o2=new THREE.Object3D();for(const p of SMK){const a=u-p.t0;let al=0;
  if(a>0&&a<p.life){const ph=a/p.life;_o2.position.copy(p.p).addScaledVector(p.v,a*(1-ph*.4));_o2.position.z+=p.fw*(1-Math.exp(-3*a))/3;_o2.scale.setScalar(p.s0*(1+p.gr*Math.sqrt(ph)*2));al=p.b*(1-ph)*(1-ph)*sm(a/.06);}
  else{_o2.position.set(0,-999,0);_o2.scale.setScalar(.001);}
  _o2.updateMatrix();smMesh.setMatrixAt(k,_o2.matrix);smA.setX(k,al);k++;if(k>=200)break;}
 for(;k<200;k++){_o2.position.set(0,-999,0);_o2.scale.setScalar(.001);_o2.updateMatrix();smMesh.setMatrixAt(k,_o2.matrix);smA.setX(k,0);}
 smMesh.instanceMatrix.needsUpdate=true;smA.needsUpdate=true;}

// ---------------- right engine exhaust heat haze only (left engine has quit) ----------------
const fbTex=new THREE.FramebufferTexture(1920,1080);
const rtM=new THREE.WebGLRenderTarget(960,540,{type:THREE.HalfFloatType});
const hazeScene=new THREE.Scene(),hazeG=new THREE.Group();hazeScene.add(hazeG);
const HU={time:{value:0}};
const hazeMat=new THREE.ShaderMaterial({uniforms:HU,transparent:true,depthWrite:false,depthTest:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,
 vertexShader:`varying vec3 vL;varying vec3 vN;varying vec3 vV;void main(){vL=position;vec4 w=modelMatrix*vec4(position,1.);vN=normalize(mat3(modelMatrix)*normal);vV=normalize(cameraPosition-w.xyz);gl_Position=projectionMatrix*viewMatrix*w;}`,
 fragmentShader:`uniform float time;varying vec3 vL;varying vec3 vN;varying vec3 vV;
 float h(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453);}
 float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z);}
 void main(){float along=clamp(vL.y/14.+.5,0.,1.);
  vec3 q=vec3(vL.x*2.2,vL.z*2.2,vL.y*1.1-time*38.);
  float a=n3(q)-.5,b=n3(q+vec3(9.1,3.7,1.3))-.5;float a2=n3(q*2.3)-.5,b2=n3(q*2.3+vec3(4.,7.,2.))-.5;
  float edge=pow(abs(dot(vN,vV)),1.4);float fade=smoothstep(0.,.06,along)*(1.-smoothstep(.35,1.,along));
  float k=edge*fade;gl_FragColor=vec4((vec2(a,b)+.5*vec2(a2,b2))*k,k,1.);}`});
{const m=new THREE.Mesh(new THREE.CylinderGeometry(1.7,.62,14,40,24,true),hazeMat);m.rotation.x=-Math.PI/2;m.position.set(-4.4,-4.3,-3.6-7);hazeG.add(m);}
const fsq=new THREE.Mesh(new THREE.PlaneGeometry(2,2),new THREE.ShaderMaterial({uniforms:{tC:{value:fbTex},tM:{value:rtM.texture},amt:{value:.0105}},
 vertexShader:`varying vec2 vU;void main(){vU=uv;gl_Position=vec4(position.xy,0.,1.);}`,
 fragmentShader:`uniform sampler2D tC,tM;uniform float amt;varying vec2 vU;void main(){vec4 m=texture2D(tM,vU);vec2 o=m.xy*amt;vec4 c=texture2D(tC,vU+o);c.rgb*=1.+m.z*.015;gl_FragColor=c;}`,toneMapped:false}));fsq.frustumCulled=false;const fsScene=new THREE.Scene();fsScene.add(fsq);const fsCam=new THREE.Camera();
function renderHaze(t,amt){HU.time.value=t;fsq.material.uniforms.amt.value=amt;hazeG.matrixAutoUpdate=false;hazeG.matrix.copy(plane.matrixWorld);hazeG.matrixWorldNeedsUpdate=true;
 r.setRenderTarget(null);r.render(scene,cam);r.copyFramebufferToTexture(new THREE.Vector2(0,0),fbTex);r.setRenderTarget(rtM);r.setClearColor(0x000000,0);r.clear();r.render(hazeScene,cam);r.setRenderTarget(null);r.render(fsScene,fsCam);}

// ---------------- overlays ----------------
const $=id=>document.getElementById(id);
function fade(id,t,a,b=1e9,d=.45){const e=$(id);const o=Math.min(sm((t-a)/d),1-sm((t-b)/d));e.style.opacity=o;return o;}
function slideIn(id,t,a,b=1e9,dx=-40){const o=fade(id,t,a,b);$(id).style.transform=`translateX(${(1-o)*dx}px)`;return o;}
const NS='http://www.w3.org/2000/svg';
function tape(spd){const svg=$('tape');let s=`<rect x="0" y="0" width="150" height="430" fill="rgba(10,18,28,.80)" stroke="rgba(255,204,0,.55)" stroke-width="2"/>`;
 for(let v=100;v<=260;v+=5){const y=215+(spd-v)*7.5;if(y<8||y>422)continue;const big=v%20===0;s+=`<line x1="${big?96:116}" y1="${y}" x2="150" y2="${y}" stroke="#fff" stroke-width="${big?3:2}" opacity=".85"/>`;if(big)s+=`<text x="88" y="${y+11}" font-family="Mono" font-size="30" fill="#fff" text-anchor="end">${v}</text>`;}
 s+=`<path d="M4,190 L118,190 L146,215 L118,240 L4,240Z" fill="#000" stroke="#FFCC00" stroke-width="3"/><text x="112" y="230" font-family="Mono" font-size="38" fill="#FFCC00" text-anchor="end">${Math.round(spd)}</text>`;svg.innerHTML=s;}
function readout(kt){$('ro').innerHTML=`<span>SPEED</span>${String(Math.max(0,Math.round(kt))).padStart(4,' ')}<i>KT</i>`;}

// ---------------- timeline (local seconds) ----------------
// A approach 0-9.2 (replaces S6_speed 61.2-70.4 on the S5-S8 timeline) · B touchdown 9.2-13.8 · C rollout 13.8-17.2 (B+C replace S6_roll 77.2-85.2)
const SH=[['A',0,9.2],['B',9.2,13.8],['C',13.8,17.2]];window.SH=SH;
const V0=87.5;            // 170 kt in m/s
const TD=.7,TSTOP=7.2;    // roll-shot local times: main-wheel touchdown, full stop (time compressed for the edit)
const ZTD=420;            // touchdown point, m past the RWY 02 threshold
const PIV=new THREE.Vector3(0,-5.61,-.12); // main-wheel contact point in plane space
const nz=(t,f,s)=>Math.sin(t*f+s)*.6+Math.sin(t*f*2.3+s*1.7)*.3+Math.sin(t*f*5.1+s*.3)*.1;
const _q=new THREE.Quaternion(),_e=new THREE.Euler(0,0,0,'YXZ'),_v3=new THREE.Vector3();
function placePlane(gx,gy,gz,yaw,pitchUp,roll){_e.set(-pitchUp,yaw,roll,'YXZ');plane.quaternion.setFromEuler(_e);_v3.copy(PIV).applyQuaternion(plane.quaternion);plane.position.set(gx-_v3.x,gy-_v3.y,gz-_v3.z);plane.updateMatrixWorld(true);}
function rollS(u){if(u<TD)return V0*(u-TD);const T=TSTOP-TD,w=Math.min((u-TD)/T,1);return V0*T/2.0*(1-Math.pow(1-w,2.0));}
function rollV(u){if(u<TD)return V0;const w=Math.min((u-TD)/(TSTOP-TD),1);return V0*(1-w);}
const D2R=Math.PI/180;let smokeBuilt=false;
window.renderAt=t=>{U.time.value=t;const sh=SH.find(s=>t>=s[1]&&t<s[2])||SH[SH.length-1];const id=sh[0],tl=t-sh[1];
 let hazeAmt=.0105;
 if(id==='A'){ // final approach, ~5 NM out, crossing the Maalaea Bay shoreline at ~600 m on a 3 deg path; crabbing into the trade wind, wobbling
  const z=-13550+V0*t;const y=Math.max(0,-z*Math.tan(3*D2R)+15)+nz(t,.9,1)*1.2;
  const yaw=-4.5*D2R+nz(t,.55,2)*1.2*D2R,pitch=2.2*D2R+nz(t,.8,3)*.9*D2R,roll=nz(t,.7,4)*3.2*D2R+nz(t,2.1,5)*.8*D2R;
  placePlane(nz(t,.3,6)*3,y,z,yaw,pitch,roll);
  const k=ease(tl/9.2);const P=new THREE.Vector3(0,y,z);
  cam.position.set(P.x+lerp(-19,-30,k),P.y+lerp(14,11,k)+nz(t,.6,7)*.3,P.z+lerp(-42,-34,k));cam.up.set(0,1,0);cam.lookAt(P.x+lerp(8,14,k),P.y-lerp(16,7,k),P.z+lerp(40,30,k));cam.rotateZ(nz(t,.4,8)*.004);cam.fov=34;
  const spd=lerp(176,170,sm(tl/3.5))+nz(t,1.3,9)*.9;readout(spd);tape(spd);
  fade('ro',tl,.3);fade('tape',tl,.3);slideIn('cA1',tl,.4,4.4);slideIn('cA2',tl,4.8);$('plA').style.opacity=0;$('cB1').style.opacity=0;
  $('fade').style.opacity=0;
 } else { // touchdown + rollout share one continuous kinematic
  const u=id==='B'?tl:tl+4.6;
  const zg=ZTD+rollS(u);const hgt=u<TD?1.6*(TD-u)*(1+.3*(TD-u)):0;
  const ub=u-TD;const comp=ub>0?-.10*Math.sin(Math.min(ub,1)*11)*Math.exp(-ub*4):0;
  let pitch=u<TD?4.2:u<2.3?lerp(4.2,3.6,(u-TD)/(2.3-TD)):u<3.2?3.6*(1-ease((u-2.3)/.9)):0;
  if(u>=3.2){const a=u-3.2;pitch=-.45*Math.sin(Math.min(a,1.5)*8)*Math.exp(-a*3.2);}
  const yaw=(u<TD?-2.4:-2.4*(1-sm(ub/.7)))*D2R+(u<TD?nz(u,1.1,2)*.4*D2R:0);const roll=u<TD?nz(u,1.6,3)*1.2*D2R:nz(u,6,4)*.15*D2R*Math.exp(-ub*2);
  placePlane(lerp(-1.2,0,sm(ub/2)),hgt+comp,zg,yaw,pitch*D2R,roll);
  if(!smokeBuilt){smokeBuilt=true;const W=[];const zT=ZTD+.0;for(let i=0;i<8;i++){const x=i%2?2.6:-2.6;const w=new THREE.Vector3(x+(x>0?.3:-.3)*rnd(),0,zT-.12-rnd()*7);w.t0=TD+i*.015;W.push(w);}spawnSmoke(W,16,1);
   const zN=ZTD+rollS(3.2)+11.25;const n=new THREE.Vector3(0,0,zN);n.t0=3.2;spawnSmoke([n],12,.45);}
  updateSmoke(u);
  const kt=170*rollV(u)/V0;readout(kt);fade('ro',u,.2);$('tape').style.opacity=0;['cA1','cA2','plA'].forEach(i=>$(i).style.opacity=0);slideIn('cB1',u,3.6);
  hazeAmt=.0105*lerp(1,.45,sm((u-1)/3));
  if(id==='B'){const k=ease(tl/4.6);const sk=.02+(u>TD&&u<TD+.5?.10*(1-(u-TD)/.5):0);
   cam.position.set(lerp(27,37,k)+nz(t,1.7,1)*sk,lerp(6.2,8.8,k)+nz(t,2.3,2)*sk,zg+lerp(30,9,k));cam.up.set(0,1,0);cam.lookAt(0,lerp(2.2,2.0,k),zg+lerp(-3,1.0,k));cam.fov=lerp(36,40,k);
   $('fade').style.opacity=0;}
  else{const k=ease(tl/3.4);const zc0=ZTD+rollS(4.6);const zc=lerp(zc0,zg,.72);
   cam.position.set(lerp(15,11,k),lerp(10,12.5,k),zc+lerp(-25,-19,k));cam.up.set(0,1,0);cam.lookAt(lerp(.5,0,k),1.8,zg+lerp(7,6,k));cam.fov=36;
   $('fade').style.opacity=0;}
 }
 cam.updateProjectionMatrix();
 sunL.target.position.copy(plane.position);sunL.position.copy(plane.position).addScaledVector(SUN,90);sunL.target.updateMatrixWorld();
 sky.position.copy(cam.position);uInv.value.copy(plane.matrixWorld).invert();
 if(location.search.includes('nohaze'))r.render(scene,cam);else renderHaze(t,hazeAmt);};
