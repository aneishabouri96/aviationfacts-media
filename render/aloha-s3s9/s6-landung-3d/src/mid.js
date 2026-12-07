const hemi=new THREE.HemisphereLight(0xcfe0f5,0x6a6448,.75);scene.add(hemi);
const sunL=new THREE.DirectionalLight(0xfff2dc,3.2);scene.add(sunL);scene.add(sunL.target);
sunL.castShadow=true;sunL.shadow.mapSize.set(2048,2048);Object.assign(sunL.shadow.camera,{left:-21,right:21,top:21,bottom:-21,near:1,far:160});sunL.shadow.bias=-.0004;sunL.shadow.normalBias=.03;
const plane=new THREE.Group();scene.add(plane);
const white=new THREE.CanvasTexture((()=>{const c=document.createElement('canvas');c.width=c.height=8;const g=c.getContext('2d');g.fillStyle='#f2f3f4';g.fillRect(0,0,8,8);return c})());white.colorSpace=THREE.SRGBColorSpace;
// ---------------- livery + damage (plane-local coords: nose +z, y up) ----------------
const uInv={value:new THREE.Matrix4()};
const DU={uCut:{value:0},uCrack:{value:0},uCrack2:{value:0},uOpen:{value:0}};
const atlasC=document.createElement('canvas');atlasC.width=2048;atlasC.height=768;const atlas=new THREE.CanvasTexture(atlasC);atlas.colorSpace=THREE.SRGBColorSpace;atlas.anisotropy=8;
function drawAtlas(){const g=atlasC.getContext('2d');g.clearRect(0,0,2048,768);g.textAlign='center';g.textBaseline='middle';
 g.fillStyle='#c8202a';g.font='210px Lobster';g.fillText('Aloha',1024,128);
 g.font='170px Lobster';g.fillText('Aloha',900,384);
 g.save();g.translate(1440,384);g.fillStyle='#c8202a';for(let i=0;i<5;i++){g.rotate(Math.PI*2/5);g.beginPath();g.ellipse(0,-34,18,34,0,0,Math.PI*2);g.fill();}g.fillStyle='#f2b51e';g.beginPath();g.arc(0,0,14,0,7);g.fill();g.restore();
 g.fillStyle='#2a2d33';g.font='bold 150px "Liberation Sans"';g.fillText('N73711',1024,640);
 atlas.needsUpdate=true;}
// damage geometry shared by every clipped material: jagged tear lines (random polylines = sharp zig-zag like torn sheet metal)
const DMG=`
uniform float uCut,uCrack,uCrack2,uOpen;
#define YC -2.5
float hh(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float pl(float s,float seed){float i=floor(s),f=fract(s);return mix(hh(i+seed*17.31),hh(i+1.+seed*17.31),f)*2.-1.;}
float jag(float s,float seed){return pl(s*2.4,seed)*.20+pl(s*8.,seed+1.)*.075+pl(s*27.,seed+2.)*.025;}
float arcOf(vec3 P){return atan(P.x,P.y-YC)*1.92;}
float yEdge(vec3 P){return P.x<0.?-2.92+jag(P.z,3.)*1.1:-2.50+jag(P.z,4.);}
float zFront(float a){return 10.95+jag(a,1.);}
float zAft(float a){return 5.45+jag(a,2.)*1.3;}
float yCrack(float z){return -1.33+jag(z,5.)*.35;}
float holeSD(vec3 P){float a=arcOf(P);return min(min(zFront(a)-P.z,P.z-zAft(a)),P.y-yEdge(P));}
`;
const liveryGLSL=`
uniform sampler2D uAtlas;varying vec3 vMP;uniform vec4 uPR;uniform float uMode;
float h2w(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n2w(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2w(i),h2w(i+vec2(1,0)),f.x),mix(h2w(i+vec2(0,1)),h2w(i+vec2(1,1)),f.x),f.y);}
float band(float v,float a,float b){float w=fwidth(v)*1.2+1e-4;return smoothstep(a-w,a+w,v)-smoothstep(b-w,b+w,v);}
vec4 txt(vec2 p,vec2 C,vec2 dz,float W,float H,float row,float s){
 vec2 q=vec2(-s*(p.x-C.x),p.y-C.y);vec2 d=normalize(vec2(-s*dz.x,dz.y));if(d.x<0.)d=-d;vec2 n=vec2(-d.y,d.x);
 float a=dot(q,d)/W+.5,b=dot(q,n)/H+.5;if(a<0.||a>1.||b<0.||b>1.)return vec4(0.);vec4 tt=texture2D(uAtlas,vec2(a,(2.-row+b)/3.));return tt;}
vec3 aloha(vec3 base,vec3 P){
 vec3 Y=pow(vec3(.96,.70,.10),vec3(2.2)),O=pow(vec3(.90,.30,.13),vec3(2.2)),R=pow(vec3(.86,.42,.10),vec3(2.2));vec3 c=base;float s=P.x>=0.?1.:-1.;
 bool fin=abs(P.x)<.75&&P.y>.35;
 float kn=smoothstep(11.,15.2,P.z);float Y0=-2.04-1.06*pow(kn,1.3);float fN=1.-.78*kn;
 float a=(P.y-Y0)/fN;float b=dot(vec2(P.z,P.y)-vec2(-13.25,1.145),vec2(.976,.219));
 const float RB=4.0;vec2 q=vec2(RB-a,RB-b);float v=RB-(length(max(q,0.))+min(max(q.x,q.y),0.));
 float m=1.-smoothstep(14.9,15.2,P.z);
 c=mix(c,Y,band(v,.62,.70)*m);c=mix(c,O,band(v,.10,.62)*m);c=mix(c,Y,band(v,-.38,.10)*m);c=mix(c,R,band(v,-.56,-.46)*m);
 if(fin){vec4 t=txt(P.zy,vec2(-11.85,2.75),vec2(.45,-.89),16.,2.0,0.,s);c=mix(c,t.rgb,t.a);}
 else{c=mix(c,vec3(.70,.73,.76),smoothstep(-3.55,-3.75,P.y)*(1.-smoothstep(13.,14.5,P.z)));
   if(abs(P.x)>.35){vec4 t=txt(P.zy,vec2(10.3,-0.90),vec2(1.,0.),6.4,.8,1.,s);c=mix(c,t.rgb,t.a);
     t=txt(P.zy,vec2(-4.6,-3.05),vec2(1.,0.),4.0,.5,2.,s);c=mix(c,t.rgb,t.a);}}
 if(!fin){float ln=0.;float fw=max(fwidth(P.z),fwidth(P.y));float lw=max(.012,fw*.8);
  float zz=P.z+0.37;float cj=abs(fract(zz/2.55)-.5)*2.55;ln=max(ln,1.-smoothstep(lw*.5,lw*1.5,cj));
  for(int k=0;k<3;k++){float yy=k==0?-0.92:(k==1?-3.05:-1.33);ln=max(ln,(1.-smoothstep(lw*.5,lw*1.5,abs(P.y-yy)))*.7);}
  vec4 D[3];D[0]=vec4(11.58,-2.33,.44,.93);D[1]=vec4(-9.2,-2.33,.40,.90);D[2]=vec4(-.05,-1.90,.26,.50);
  for(int k=0;k<3;k++){vec2 q=abs(vec2(P.z,P.y)-D[k].xy)-D[k].zw+.08;float sdf=length(max(q,0.))+min(max(q.x,q.y),0.)-.08;ln=max(ln,1.-smoothstep(lw*.5,lw*1.6,abs(sdf)));}
  float rv=(1.-smoothstep(.0,.25,abs(fract(zz/0.11)-.5)*2.))*(1.-smoothstep(lw,lw*2.,min(abs(P.y+.80),abs(P.y+3.17))))*step(fw,.02);
  float fade=1.-smoothstep(.015,.05,fw);c*=1.-(ln*.42+rv*.18)*fade;
  float g=n2w(P.zy*1.3)*.6+n2w(P.zy*6.)*.4;c*=.955+.045*g;
  c*=1.-.10*smoothstep(-2.9,-4.3,P.y)*(.6+.4*n2w(vec2(P.z*.25,P.y*3.)));
  c*=1.-.06*smoothstep(.6,1.,n2w(vec2(P.z*.9,P.y*.15)))*smoothstep(-1.5,-2.9,P.y);
 }
 return c;}
vec3 inner(vec3 P){ // inside of the skin: zinc-chromate primer, frames every 20 in, stringers; cockpit: dark grey lining
 if(P.z>12.05)return vec3(.05,.055,.06);
 float fr=1.-smoothstep(.02,.035,abs(fract(P.z/.508)-.5)*.508);float st=1.-smoothstep(.015,.03,abs(fract(arcOf(P)/.23)-.5)*.23);
 vec3 c=vec3(.30,.36,.25)*(1.-.12*st)+fr*vec3(.05,.05,.04);return c*(.85+.15*n2w(P.zy*4.));}
float pieceSD(vec3 P){float a=arcOf(P);float yc=yCrack(P.z);
 float s1=P.z-(uPR.x+jag(a,uPR.x*1.37)*.8),s2=(uPR.y+jag(a,uPR.y*1.37)*.8)-P.z;
 float s3=uPR.z<-40.?P.y-yc:a-(uPR.z+jag(P.z,uPR.z*2.1)*.6);float s4=uPR.w<-40.?yc-P.y:(uPR.w+jag(P.z,uPR.w*2.1)*.6)-a;
 return min(min(s1,s2),min(s3,s4));}
`;
function livery(mm,opt={}){const piece=!!opt.piece;mm.onBeforeCompile=sh=>{sh.uniforms.uInv=uInv;sh.uniforms.uAtlas={value:atlas};Object.assign(sh.uniforms,DU);sh.uniforms.uPR={value:opt.pr||new THREE.Vector4(-99,99,-99,99)};sh.uniforms.uMode={value:opt.petal?2:(piece?1:0)};
 sh.vertexShader=(piece?'attribute vec3 aR;':'')+'uniform mat4 uInv;varying vec3 vMP;\n'+sh.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n'+(piece?'vMP=aR;':'vMP=(uInv*modelMatrix*vec4(position,1.)).xyz;'));
 sh.fragmentShader=sh.fragmentShader.replace('#include <common>','#include <common>\n'+DMG+liveryGLSL).replace('#include <map_fragment>',`#include <map_fragment>
 ${opt.noHole?'':'if(vMP.y<-4.15&&vMP.z>8.6&&vMP.z<13.4&&abs(vMP.x)<1.1)discard;'}
 float rimM=0.;vec3 P=vMP;float hs=holeSD(P);
 if(uMode>1.5){rimM=0.;}
 else if(uMode>.5){float ps=pieceSD(P);if(hs<0.||ps<0.)discard;float e=min(hs,ps);float rw=.025+.03*hh(floor(P.z*14.)+floor(P.y*14.)*7.);rimM=1.-smoothstep(rw,rw+.01,e);}
 else if(uCut>.5){if(hs>0.)discard;float rw=.025+.035*hh(floor(P.z*14.)+floor(P.y*14.)*7.+3.);rimM=1.-smoothstep(rw,rw+.01,-hs);}
 vec3 bc=gl_FrontFacing?aloha(diffuseColor.rgb,P):inner(P);
 if(uCrack>0.&&P.x<0.&&uCut<.5){float zf=zFront(arcOf(P));float tip=zf-5.7*uCrack;float yc=yCrack(P.z);
  float w=(.004+.07*uOpen)*smoothstep(tip,tip+1.2,P.z);float d=abs(P.y-yc);
  if(P.z<zf+.03&&P.z>tip){if(d<w)bc=vec3(.012);else if(d<w+.025*(.3+uOpen))rimM=max(rimM,1.);}
  float w2=(.004+.06*uOpen);float d2=abs(P.z-zf);if(P.y<yc&&P.y>mix(yc,-3.0,uCrack2)){if(d2<w2)bc=vec3(.012);else if(d2<w2+.02*(.3+uOpen))rimM=max(rimM,1.);}}
 diffuseColor.rgb=mix(bc,vec3(.80,.81,.83),rimM*(gl_FrontFacing?1.:.7));`)
 .replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,.3,rimM);if(!gl_FrontFacing)roughnessFactor=.75;')
 .replace('#include <metalnessmap_fragment>','#include <metalnessmap_fragment>\nmetalnessFactor=mix(metalnessFactor,.9,rimM);if(!gl_FrontFacing)metalnessFactor=mix(.1,.9,rimM);');};
 mm.customProgramCacheKey=()=>'liv'+(piece?'P':'S')+(opt.petal?'t':'')+(opt.noHole?'n':'');mm.side=THREE.DoubleSide;mm.needsUpdate=true;}
// generic clip for interior parts (lining, bins): hidden inside the hole once the roof is gone; insulation-coloured fringe at the tear
function clipMat(mm,fringe){mm.onBeforeCompile=sh=>{sh.uniforms.uInv=uInv;Object.assign(sh.uniforms,DU);
 sh.vertexShader='uniform mat4 uInv;varying vec3 vMP;\n'+sh.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvMP=(uInv*modelMatrix*vec4(position,1.)).xyz;');
 sh.fragmentShader=sh.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vMP;'+DMG).replace('#include <map_fragment>',`#include <map_fragment>
 if(uCut>.5){float hs=holeSD(vMP);if(hs>0.)discard;${fringe?'float f=1.-smoothstep(.05,.16+.08*hh(floor(vMP.z*9.)),-hs);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.78,.62,.30)*(.7+.3*hh(floor(vMP.z*40.)+floor(vMP.y*40.))),f);':''}}`);};
 mm.customProgramCacheKey=()=>'clip'+(fringe?1:0);mm.side=THREE.DoubleSide;mm.needsUpdate=true;return mm;}
document.fonts.load('210px Lobster').then(drawAtlas);
// fuselage profile (probed from the model): half width and top y over z
const PROF=[[-20,1.88,-.56],[7,1.88,-.61],[9,1.82,-.64],[10,1.70,-.69],[11,1.54,-.84],[12,1.35,-1.06],[13,1.10,-1.46]];
function prof(z){if(z<=PROF[0][0])return [PROF[0][1],PROF[0][2]];for(let i=1;i<PROF.length;i++)if(z<=PROF[i][0]){const a=PROF[i-1],b=PROF[i],k=(z-a[0])/(b[0]-a[0]);return [lerp(a[1],b[1],k),lerp(a[2],b[2],k)];}const l=PROF[PROF.length-1];return [l[1],l[2]];}
const YC=-2.5,FLOOR=-3.15,ARC=1.92;
function shellPt(z,th,s=1){const [w,top]=prof(z);const h=top-YC;return new THREE.Vector3(Math.sin(th)*w*s,YC+Math.cos(th)*h*s,z);}
function shellN(z,th){const [w,top]=prof(z);const h=top-YC;return new THREE.Vector3(Math.sin(th)/w,Math.cos(th)/h,0).normalize();}
// ---------------- interior: floor, seats, passengers (stylised, exterior only), lining, bins, galley, cockpit ----------------
const interior=new THREE.Group();plane.add(interior);
function ctex(w,h,fn,rep=1){const c=document.createElement('canvas');c.width=w;c.height=h;fn(c.getContext('2d'),w,h);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.wrapS=t.wrapT=THREE.RepeatWrapping;t.repeat.set(rep,rep);t.anisotropy=8;return t;}
const carpet=ctex(256,256,(g,w,h)=>{g.fillStyle='#3a4a63';g.fillRect(0,0,w,h);for(let i=0;i<4000;i++){g.fillStyle=`rgba(${rnd()<.5?20:120},${rnd()<.5?30:130},${rnd()<.5?50:160},.18)`;g.fillRect(rnd()*w,rnd()*h,2,2);}},6);
{const fl=new THREE.Mesh(new THREE.PlaneGeometry(3.44,24),new THREE.MeshStandardMaterial({map:carpet,roughness:.95}));fl.rotation.x=-Math.PI/2;fl.position.set(0,FLOOR,1.0);fl.receiveShadow=true;interior.add(fl);
 const ai=new THREE.Mesh(new THREE.PlaneGeometry(.5,24),new THREE.MeshStandardMaterial({color:0x6b5a48,roughness:.9}));ai.rotation.x=-Math.PI/2;ai.position.set(0,FLOOR+.004,1.0);ai.receiveShadow=true;interior.add(ai);}
const SX=[-1.36,-.90,-.44,.44,.90,1.36],ROWP=.81,ROW1=10.30;const seatPos=[];
for(let k=0;k<22;k++){const z=ROW1-k*ROWP;if(z<-9)break;SX.forEach((x,i)=>seatPos.push([x,z,k+1,i]));}
const fabric=ctex(128,128,(g,w,h)=>{g.fillStyle='#2b4270';g.fillRect(0,0,w,h);g.globalAlpha=.2;g.strokeStyle='#15233d';for(let i=0;i<w;i+=6){g.beginPath();g.moveTo(i,0);g.lineTo(i,h);g.stroke();}},2);
function instanced(geo,mat,list,fn){const m=new THREE.InstancedMesh(geo,mat,list.length);const o=new THREE.Object3D();list.forEach((p,i)=>{fn(o,p,i);o.updateMatrix();m.setMatrixAt(i,o.matrix);});m.castShadow=true;m.receiveShadow=true;interior.add(m);return m;}
instanced(new RoundedBoxGeometry(.44,.13,.47,2,.045),new THREE.MeshStandardMaterial({map:fabric,roughness:.95}),seatPos,(o,p)=>o.position.set(p[0],FLOOR+.42,p[1]+.02));
instanced(new RoundedBoxGeometry(.44,.70,.12,2,.05),new THREE.MeshStandardMaterial({map:fabric,roughness:.95}),seatPos,(o,p)=>{o.position.set(p[0],FLOOR+.82,p[1]-.22);o.rotation.x=-.12;});
instanced(new RoundedBoxGeometry(.40,.22,.13,2,.03),new THREE.MeshStandardMaterial({color:0xeeeeea,roughness:.9}),seatPos,(o,p)=>{o.position.set(p[0],FLOOR+1.08,p[1]-.255);o.rotation.x=-.12;});
instanced(new THREE.BoxGeometry(.05,.07,.42),new THREE.MeshStandardMaterial({color:0x8a8f96,roughness:.5,metalness:.4}),seatPos.filter(p=>p[3]!==0&&p[3]!==3),(o,p)=>o.position.set(p[0]-.245,FLOOR+.62,p[1]));
// stylised seated passengers (only seen small, from outside): head + hair + shoulders
const paxG=new THREE.Group(),paxB=new THREE.Group();interior.add(paxG);interior.add(paxB);
{const occ=seatPos.filter((p,i)=>rnd()<.74);const skin=[0xc89a7a,0x9a6b4c,0xe0b896,0x6e4a33,0xd8a888],hair=[0x1a1410,0x3b2a1e,0x6a4a2a,0xb89a6a,0x2a2a2a,0x8a8a88],shirt=[0xe8e4dc,0x6a87b0,0xa63a3a,0x3a5a3a,0xd8c070,0x34343c,0x9ab0c8,0xc87a4a];
 const rr=occ.map(()=>[(rnd()-.5)*.05,rnd()*.08,(rnd()-.5)*.4]);
 for(const bowed of[false,true]){ // bowed = heads down, braced against the wind (used for the cockpit view, seen from the front)
 const head=new THREE.InstancedMesh(new THREE.SphereGeometry(.105,16,12),new THREE.MeshStandardMaterial({roughness:.7}),occ.length);const hr=new THREE.InstancedMesh(new THREE.SphereGeometry(.112,16,12,0,Math.PI*2,0,1.75),new THREE.MeshStandardMaterial({roughness:.85}),occ.length);
 const sh=new THREE.InstancedMesh(new RoundedBoxGeometry(.40,.42,.24,2,.09),new THREE.MeshStandardMaterial({roughness:.9}),occ.length);const o=new THREE.Object3D();const C=new THREE.Color();
 occ.forEach((p,i)=>{const [dx,dy,ry]=rr[i];const hy=FLOOR+1.18+dy-(bowed?.20:0),hz=p[1]-.02+(bowed?.16:0);o.rotation.set(0,ry,0);o.position.set(p[0]+dx,hy,hz);o.updateMatrix();head.setMatrixAt(i,o.matrix);head.setColorAt(i,C.set(skin[i%5]));
  o.position.y=hy+.015;o.rotation.x=bowed?1.1:-.25;o.updateMatrix();hr.setMatrixAt(i,o.matrix);hr.setColorAt(i,C.set(hair[(i*7)%6]));o.rotation.x=bowed?.45:0;o.position.set(p[0]+dx,FLOOR+.84,p[1]-.06+(bowed?.08:0));o.updateMatrix();sh.setMatrixAt(i,o.matrix);sh.setColorAt(i,C.set(shirt[(i*5)%8]));});
 [head,hr,sh].forEach(m=>{m.castShadow=true;m.receiveShadow=true;(bowed?paxB:paxG).add(m);});}}
// cabin lining (inner shell above the floor), clipped by the tear, insulation fringe at the edges
{const NZ=120,NA=40,pos=[],idx=[];const z0=-9.6,z1=12.05;const thF=Math.acos((FLOOR+.05-YC)/(1.94*.93));
 for(let i=0;i<=NZ;i++){const z=z0+(z1-z0)*i/NZ;for(let j=0;j<=NA;j++){const th=-thF+2*thF*j/NA;const p=shellPt(z,th,.92);pos.push(p.x,p.y,p.z);}}
 for(let i=0;i<NZ;i++)for(let j=0;j<NA;j++){const a=i*(NA+1)+j,b=a+NA+1;idx.push(a,b,a+1,a+1,b,b+1);}
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setIndex(idx);g.computeVertexNormals();
 const lin=new THREE.Mesh(g,clipMat(new THREE.MeshStandardMaterial({color:0xd8cdb8,roughness:.85}),true));lin.receiveShadow=true;interior.add(lin);}
// overhead bins both sides
{const bm=clipMat(new THREE.MeshStandardMaterial({color:0xe4dccb,roughness:.7}),false);
 for(const s of[-1,1]){const g=new THREE.BoxGeometry(.48,.40,15.4,1,1,50);const m=new THREE.Mesh(g,bm);m.position.set(s*1.10,-1.48,-1.9);m.rotation.z=s*-.35;m.receiveShadow=true;m.castShadow=true;interior.add(m);}}
// forward galley (right) and the cockpit bulkhead with door frame
const cabMat=new THREE.MeshStandardMaterial({color:0xb4ab98,roughness:.8});
{
 const bh=new THREE.Shape();{const F2=FLOOR-.05,thF=Math.acos((F2-YC)/(1.43*.97));const q0=shellPt(12.05,-thF,.97);bh.moveTo(q0.x,q0.y);for(let j=1;j<=40;j++){const q=shellPt(12.05,-thF+2*thF*j/40,.97);bh.lineTo(q.x,q.y);}bh.closePath();}const hole=new THREE.Path();hole.moveTo(-.31,FLOOR+.01);hole.lineTo(-.31,-1.30);hole.lineTo(.31,-1.30);hole.lineTo(.31,FLOOR+.01);hole.closePath();bh.holes.push(hole);
 const bg=new THREE.ExtrudeGeometry(bh,{depth:.06,bevelEnabled:false});const b=new THREE.Mesh(bg,new THREE.MeshStandardMaterial({color:0x6a6c6c,roughness:.75,envMapIntensity:.35,side:THREE.DoubleSide}));b.position.z=12.05;b.receiveShadow=true;b.castShadow=true;interior.add(b);
 const tm=new THREE.MeshStandardMaterial({color:0xb9bcbf,roughness:.35,metalness:.8});
 for(const x of[-.33,.33]){const p=new THREE.Mesh(new THREE.BoxGeometry(.04,1.86,.1),tm);p.position.set(x,FLOOR+.92,12.03);interior.add(p);}
 const tp=new THREE.Mesh(new THREE.BoxGeometry(.7,.05,.1),tm);tp.position.set(0,-1.29,12.03);interior.add(tp);
 for(const y of[-2.85,-2.0,-1.5]){const h=new THREE.Mesh(new THREE.BoxGeometry(.03,.12,.07),tm);h.position.set(-.33,y,11.99);h.rotation.y=.7;interior.add(h);}}
// cockpit interior seen from between the pilots: seat backs, ceiling panel, pedestal, folded jumpseat
const ckMat=new THREE.MeshStandardMaterial({color:0x2a2c30,roughness:.8,envMapIntensity:.4}),shp=new THREE.MeshStandardMaterial({color:0x6e604c,roughness:1,envMapIntensity:.4});
const cockpit=new THREE.Group();interior.add(cockpit);
{for(const x of[-.52,.52]){const back=new THREE.Mesh(new RoundedBoxGeometry(.5,.85,.16,3,.05),shp);back.position.set(x,FLOOR+.95,12.72);back.rotation.x=.12;cockpit.add(back);
  const hr=new THREE.Mesh(new RoundedBoxGeometry(.3,.22,.14,3,.05),shp);hr.position.set(x,FLOOR+1.5,12.68);cockpit.add(hr);
  const base=new THREE.Mesh(new RoundedBoxGeometry(.5,.14,.5,2,.04),shp);base.position.set(x,FLOOR+.45,12.95);cockpit.add(base);}
 
 const ped=new THREE.Mesh(new THREE.BoxGeometry(.36,.6,.7),ckMat);ped.position.set(0,FLOOR+.3,13.3);cockpit.add(ped);
 const obs=new THREE.Mesh(new RoundedBoxGeometry(.45,.75,.12,2,.04),new THREE.MeshStandardMaterial({color:0x50535a,roughness:.9}));obs.position.set(-.9,FLOOR+.9,12.25);cockpit.add(obs);
 cockpit.traverse(o=>{if(o.isMesh){o.castShadow=o.receiveShadow=true;}});}
const ckLight=new THREE.PointLight(0xdfe6f0,1.2,3,1.5);ckLight.position.set(0,-1.5,12.9);cockpit.add(ckLight);
// cockpit door (flies off aft in shot C)
const door=new THREE.Mesh(new THREE.BoxGeometry(.6,1.82,.04),new THREE.MeshStandardMaterial({color:0x9c9d98,roughness:.6}));const doorG=new THREE.Group();doorG.add(door);interior.add(doorG);door.castShadow=true;
// shadow proxies (invisible): remaining fuselage shells cast the interior shadows; the gap shell only before the tear
const proxMat=new THREE.MeshBasicMaterial({colorWrite:false,depthWrite:false,side:THREE.DoubleSide});
function shellGeo(z0,z1,th0,th1,s=1.0,nz=30,na=40){const pos=[],idx=[];for(let i=0;i<=nz;i++){const z=z0+(z1-z0)*i/nz;for(let j=0;j<=na;j++){const p=shellPt(z,th0+(th1-th0)*j/na,s);pos.push(p.x,p.y,p.z);}}
 for(let i=0;i<nz;i++)for(let j=0;j<na;j++){const a=i*(na+1)+j,b=a+na+1;idx.push(a,b,a+1,a+1,b,b+1);}const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setIndex(idx);return g;}
const proxA=new THREE.Mesh(shellGeo(-14,5.5,-1.95,1.95),proxMat),proxF=new THREE.Mesh(shellGeo(10.9,13.6,-1.95,1.95),proxMat),proxGap=new THREE.Mesh(shellGeo(5.4,11.0,-1.95,1.95),proxMat);
[proxA,proxF,proxGap].forEach(m=>{m.castShadow=true;plane.add(m);});

