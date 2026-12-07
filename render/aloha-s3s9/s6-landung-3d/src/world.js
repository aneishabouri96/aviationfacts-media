// ---------------- sky dome (linear HDR, tone-mapped like the rest so the horizon matches the fog) ----------------
const sky=new THREE.Mesh(new THREE.SphereGeometry(100000,64,32),new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,depthTest:false,fog:false,uniforms:{...U,uHaze:{value:HAZE}},
vertexShader:`varying vec3 vd;void main(){vd=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
fragmentShader:`varying vec3 vd;uniform float time;uniform vec3 sun;uniform vec3 uHaze;uniform float uEnv;
float h2(vec2 p){vec3 p3=fract(vec3(p.xyx)*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
float fbm2(vec2 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*n2(p);p=p*2.03+vec2(1.7,9.2);a*=.5;}return s;}
void main(){vec3 d=normalize(vd);vec3 zen=vec3(.16,.36,.72);vec3 c=mix(uHaze,zen,pow(clamp(d.y,0.,1.),.45));
 float sd=max(dot(d,sun),0.);
 if(d.y>0.){vec2 uv=d.xz/max(d.y,.04);float ci=smoothstep(.52,.85,fbm2(vec2(uv.x*.5,uv.y*1.6)+vec2(3.,time*.003)));c=mix(c,vec3(1.,1.,1.02),ci*.30*smoothstep(.02,.3,d.y));}
 else c=mix(uHaze,uEnv>.5?vec3(.16,.19,.12):uHaze,smoothstep(0.,.25,-d.y));
 c+=vec3(1.,.95,.85)*(pow(sd,1200.)*8.+pow(sd,12.)*.12);gl_FragColor=vec4(min(c,vec3(1.)),1.);
}`}));sky.renderOrder=-10;scene.add(sky);
{const es=new THREE.Scene();const sk2=sky.clone();sk2.material=sky.material.clone();sk2.material.uniforms.uEnv={value:1};sk2.material.uniforms.sun={value:SUN};sk2.material.uniforms.time={value:0};sk2.material.uniforms.uHaze={value:HAZE};sk2.scale.setScalar(.001);es.add(sk2);
 scene.environment=pm.fromScene(es,0,1,400).texture;scene.environmentIntensity=.7;}

// ---------------- ground: one big plane, procedural Maui isthmus (fields, Kahului airport RWY 02/20, town, coast, ocean) ----------------
const numC=document.createElement('canvas');numC.width=256;numC.height=512;
{const g=numC.getContext('2d');g.fillStyle='#000';g.fillRect(0,0,256,512);g.fillStyle='#fff';g.font='bold 560px "Liberation Sans", Arial';g.textAlign='center';g.textBaseline='middle';g.save();g.translate(128,262);g.scale(.62,1);g.fillText('2',0,0);g.restore();}
const numT=new THREE.CanvasTexture(numC);numT.anisotropy=8;numT.minFilter=THREE.LinearMipmapLinearFilter;
const GROUND_GLSL=`
varying vec3 vWP;uniform sampler2D uNum;
float hs(vec2 p){vec3 p3=fract(vec3(p.xyx)*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),f.x),f.y);}
const mat2 RO=mat2(.8,.6,-.6,.8);
float fbm(vec2 p,int n){float s=0.,a=.5;for(int i=0;i<7;i++){if(i>=n)break;s+=a*vn(p);p=RO*p*2.07+vec2(5.3,1.7);a*=.5;}return s;}
// anti-aliased noise: fade octaves whose wavelength is below the pixel footprint
float fbmAA(vec2 p,float fw,int n){float s=0.,a=.5,w=0.;for(int i=0;i<7;i++){if(i>=n)break;float k=1.-smoothstep(.25,.7,fw);s+=a*mix(.5,vn(p),k);w+=a;p=RO*p*2.07+vec2(5.3,1.7);fw*=2.07;a*=.5;}return s/w;}
float sdBox(vec2 p,vec2 b){vec2 d=abs(p)-b;return length(max(d,0.))+min(max(d.x,d.y),0.);}
float smin(float a,float b,float k){float h=clamp(.5+.5*(b-a)/k,0.,1.);return mix(b,a,h)-k*h*(1.-h);}
vec2 toEN(vec2 p){return vec2(-p.x*.940+p.y*.342,p.x*.342+p.y*.940)*.001;} // world (x,z) m -> (east,north) km from RWY 02 threshold
float landSD(vec2 en){ // km, >0 = land
 float isth=-sdBox(en-vec2(-.5,-4.03),vec2(8.5,6.48));
 float wm=1.-length((en-vec2(-16.5,.5))/vec2(11.,12.));wm*=9.;
 float hal=1.-length((en-vec2(28.,-19.6))/vec2(29.,22.));hal*=22.;
 float l=-smin(-isth,smin(-wm,-hal,2.),2.5);
 l+=(fbm(en*.9,4)-.5)*.55+(vn(en*7.)-.5)*.06;return l;}
vec3 groundCol(vec2 p,float fw,out float water,out float rough,out vec3 nW){
 vec2 en=toEN(p);water=0.;rough=.95;nW=vec3(0,1,0);
 float ls=landSD(en);
 float fwk=fw*.001; // pixel footprint in km
 if(ls<0.){ // ---- ocean ----
  float dep=-ls;vec2 q=p*.02;
  float wv=fbm(q*.5+vec2(time*.01,time*.008),5);
  float fk=1.-smoothstep(.6,6.,fw);vec2 g1=vec2(fbm(p*.06+vec2(time*.25,0.),3),fbm(p*.06+vec2(3.1,time*.2),3))-.5;vec2 g2=vec2(fbm(p*.011,4),fbm(p*.011+5.,4))-.5;
  nW=normalize(vec3(g1.x*.16*fk+g2.x*.12,1.,g1.y*.16*fk+g2.y*.12));
  vec3 deep=vec3(.006,.035,.090),mid=vec3(.008,.060,.125),shal=vec3(.025,.15,.17);
  vec3 c=mix(shal,mid,smoothstep(.0,.12,dep));c=mix(c,deep,smoothstep(.2,2.,dep));c*=.92+.16*wv;
  float surf=(1.-smoothstep(.0,.035+.02*vn(p*.01),dep))*smoothstep(.35,.75,vn(vec2(p.x*.05+time*.2,p.y*.05)+dep*90.));surf*=1.-smoothstep(4.,25.,fw);c=mix(c,vec3(.75,.78,.8),surf*.8);
  water=1.-surf;rough=.06+surf*.8;return c;}
 // ---- land ----
 vec3 c;
 float sand=1.-smoothstep(.008,.03,ls);
 // cane field patchwork: warped blocks (~1.3 x 0.9 km, own orientation) split into irregular fields
 vec2 fp=en*1000.;fp+=vec2(fbm(fp*.0012,3),fbm(fp*.0012+7.3,3))*140.-70.;
 vec2 bs=vec2(1300.,900.);vec2 bid=floor(fp/bs);float ba=(hs(bid+.7)-.5)*.5+.14;mat2 R=mat2(cos(ba),-sin(ba),sin(ba),cos(ba));
 vec2 lp=R*(fp-(bid+.5)*bs);                       // block-local metres
 float nx=2.+floor(hs(bid+1.9)*3.),ny=2.+floor(hs(bid+4.1)*3.);vec2 cell=vec2(bs.x/nx,bs.y/ny)*1.25;
 vec2 jit=vec2(hs(bid+8.8),hs(bid+2.2))*cell;vec2 fid=floor((lp+jit)/cell);vec2 ff=fract((lp+jit)/cell);
 float hf=hs(fid*1.37+bid*7.1+.2);
 vec3 caneD=vec3(.045,.085,.022),caneL=vec3(.075,.12,.035),soil=vec3(.15,.085,.05),fallow=vec3(.15,.12,.07),stub=vec3(.11,.095,.055);
 vec3 fc=hf<.40?caneD:hf<.60?caneL:hf<.76?soil:hf<.90?stub:fallow;
 fc*=.86+.28*hs(fid+bid*3.3+9.);
 float rowS=sin(dot(lp,hf>.6?vec2(1.,0.):vec2(0.,1.))*1.7)*.5+.5;fc*=1.+.12*(rowS-.5)*(1.-smoothstep(.3,1.2,fw));
 fc*=.82+.36*fbmAA(fp*.015+hf*20.,fw*.015,5);
 vec2 fe=min(ff,1.-ff)*cell;float fedge=1.-smoothstep(1.,2.5+fw*.8,min(fe.x,fe.y));
 vec2 be=abs(fract(fp/bs)-.5);be=(.5-be)*bs;float road=1.-smoothstep(3.,5.+fw*.8,min(be.x,be.y));
 fc*=1.-.22*fedge;fc=mix(fc,vec3(.19,.115,.07),road*.75*(1.-smoothstep(10.,40.,fw)));
 // dry kiawe scrub towards the south coast / Kihei, lusher towards the mountains
 float dryk=smoothstep(-8.6,-9.8,en.y)+smoothstep(-.5,2.,en.x)*smoothstep(-4.,-8.,en.y);
 float sc1=fbmAA(p*.035,fw*.035,5),sc2=fbmAA(p*.004+2.,fw*.004,4);vec3 scrub=mix(vec3(.19,.15,.09),vec3(.05,.075,.03),smoothstep(.42,.62,sc1*.6+sc2*.5));scrub*=.85+.3*fbmAA(p*.3,fw*.3,3);
 c=mix(fc,scrub,clamp(dryk,0.,1.));
 // Kahului / Wailuku town: west of the airport
 float town=smoothstep(.3,-.3,length((en-vec2(-4.,.6))/vec2(2.2,1.3))-1.)+smoothstep(.3,-.3,length((en-vec2(-6.6,-.3))/vec2(1.3,1.6))-1.);
 if(town>0.){vec2 bp=p*.025;float blk=hs(floor(bp));float st=1.-smoothstep(.0,.08,min(fract(bp.x),fract(bp.y)));
  vec3 tc=mix(vec3(.12,.12,.11),vec3(.30,.29,.27),blk)*(.8+.4*vn(p*.3));tc=mix(tc,vec3(.06,.10,.04),step(.62,hs(floor(p*.08))));tc=mix(tc,vec3(.08,.08,.08),st);c=mix(c,tc,town);}
 c=mix(c,vec3(.30,.27,.20),sand*.9);
 // ---- Kahului airport ----
 float ap=-sdBox(p-vec2(80.,1050.),vec2(420.,1500.));
 if(ap>-60.){float g=fbmAA(p*.05,fw*.05,6);vec3 grass=mix(vec3(.09,.12,.04),vec3(.20,.18,.08),smoothstep(.3,.7,g));grass=mix(grass,vec3(.22,.19,.10),.5*smoothstep(.55,.75,fbmAA(p*.008+3.,fw*.008,4)));grass*=.85+.3*fbmAA(p*.9,fw*.9,4);
  c=mix(c,grass,smoothstep(-60.,0.,ap));
  float ax=abs(p.x);float z=p.y;
  // runway 02/20: 2132 m x 45.7 m (7000 x 150 ft) + paved shoulders
  float onR=step(ax,22.86)*step(0.,z)*step(z,2132.);
  float shoulder=step(ax,30.)*step(-60.,z)*step(z,2192.)*(1.-onR);
  float tw=step(abs(p.x-150.),11.5)*step(-60.,z)*step(z,2192.);float twC=0.;
  for(int i=0;i<5;i++){float zc=i==0?-40.:i==1?560.:i==2?1180.:i==3?1700.:2172.;if(abs(z-zc)<11.5&&p.x>0.&&p.x<150.)twC=1.;}
  float apron=step(abs(p.x-420.),130.)*step(abs(z-1250.),260.);
  float paved=max(max(tw,twC),apron);
  vec3 asph=vec3(.075,.075,.072)*(.85+.3*fbmAA(p*.4,fw*.4,5))*(.92+.16*vn(p*3.));asph*=.88+.24*smoothstep(.35,.65,fbmAA(vec2(p.x*.08,p.y*.012),fw*.08,4));float crk=1.-smoothstep(.0,.025+fw*.2,abs(fbmAA(p*.15,fw*.15,4)-.5));asph*=1.-.12*crk*(1.-smoothstep(.2,.8,fw));
  if(shoulder>0.)c=mix(c,vec3(.13,.125,.11)*(.9+.2*vn(p*.5)),shoulder);
  if(paved>0.){vec3 pc=apron>0.?vec3(.21,.21,.20)*(.9+.2*vn(p*.2)):asph*1.25;
   float yl=tw*step(abs(p.x-150.),.15+fw*.3);yl=max(yl,twC*(1.-step(11.5,abs(p.x-150.)))*0.);
   for(int i=0;i<5;i++){float zc=i==0?-40.:i==1?560.:i==2?1180.:i==3?1700.:2172.;if(p.x>22.86&&p.x<150.)yl=max(yl,step(abs(z-zc),.15+fw*.3));}
   pc=mix(pc,vec3(.55,.42,.08),yl*(1.-smoothstep(.5,2.,fw)));c=mix(c,pc,paved);rough=.85;}
  if(onR>0.){vec3 rc=asph;
   // rubber deposits in the touchdown zones (both ends)
   float tdz=smoothstep(180.,320.,z)*(1.-smoothstep(650.,1100.,z))+smoothstep(1950.,1820.,z)*(1.-smoothstep(1500.,1200.,z));
   float trk=exp(-pow((ax-3.3)/1.6,2.))*.8+exp(-pow(ax/1.2,2.))*.3;rc*=1.-.55*tdz*trk*(.6+.4*vn(vec2(p.x*2.,z*.05)));
   float m=0.;float lw=fw*.35;
   m=max(m,1.-smoothstep(.0,lw+.02,abs(ax-21.95)-.46));                                      // edge lines (3 ft)
   if(z>6.&&z<51.7||z>2080.3&&z<2126.){float k=floor(ax/3.)+.5;float bx=abs(ax-(k*3.))-.875;if(ax<19.5&&ax>1.)m=max(m,1.-smoothstep(0.,lw+.02,bx));} // threshold bars
   float zc=z;if(zc>100.&&zc<2032.){float cz=mod(zc-100.,61.)-18.3;if(abs(cz)<18.3)m=max(m,1.-smoothstep(0.,lw+.02,ax-.45));} // centreline 120 ft / 80 ft
   for(int e=0;e<2;e++){float zz=e==0?z:2132.-z;
    if(zz>311.&&zz<356.7)m=max(m,(1.-smoothstep(0.,lw+.02,abs(ax-15.5)-4.57)));                 // aiming point
    for(int k=0;k<5;k++){float z0=k==0?152.:k==1?457.:k==2?610.:k==3?762.:914.;float nb=k==0?3.:k<3?2.:1.;
     if(zz>z0&&zz<z0+22.9){for(int b=0;b<3;b++){if(float(b)<nb){float xc=11.9+float(b)*3.35;m=max(m,1.-smoothstep(0.,lw+.02,abs(ax-xc)-.91));}}}}}
   if(z>63.&&z<81.3&&ax<4.)m=max(m,texture2D(uNum,vec2(.5-p.x/8.,(z-63.)/18.3)).r);
   if(z>2050.8&&z<2069.1&&ax<4.)m=max(m,texture2D(uNum,vec2(.5+p.x/8.,(2069.1-z)/18.3)).r);
   m*=1.-smoothstep(1.,3.5,fw);
   rc=mix(rc,vec3(.50,.50,.48)*(.82+.18*vn(p*4.))*(.85+.15*vn(p*.7)),m*(1.-.45*tdz*trk)*(.82+.18*vn(p*1.3+4.)));c=mix(c,rc,onR);rough=.8;}
 }
 return c;}`;
const groundMat=new THREE.MeshStandardMaterial({color:0xffffff,roughness:.95,metalness:0});
groundMat.onBeforeCompile=sh=>{sh.uniforms.uNum={value:numT};sh.uniforms.time=U.time;
 sh.vertexShader='varying vec3 vWP;\n'+sh.vertexShader.replace('#include <worldpos_vertex>','#include <worldpos_vertex>\nvWP=(modelMatrix*vec4(transformed,1.)).xyz;');
 sh.fragmentShader=sh.fragmentShader.replace('#include <common>','#include <common>\nuniform float time;\n'+GROUND_GLSL)
 .replace('#include <map_fragment>','#include <map_fragment>\nfloat gW,gR;vec3 gN;float gfw=max(length(fwidth(vWP.xz)),.001);diffuseColor.rgb=groundCol(vWP.xz,gfw,gW,gR,gN);')
 .replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nroughnessFactor=gR;')
 .replace('#include <normal_fragment_begin>','#include <normal_fragment_begin>\nnormal=normalize((viewMatrix*vec4(gN,0.)).xyz);');};
// the worldpos chunk is only emitted when needed: force it
groundMat.customProgramCacheKey=()=>'ground';
const ground=new THREE.Mesh(new THREE.PlaneGeometry(240000,240000,1,1),groundMat);ground.rotation.x=-Math.PI/2;ground.receiveShadow=true;scene.add(ground);

// ---------------- mountains: West Maui (Pu'u Kukui 1764 m) and Haleakala (3055 m) as heightfields ----------------
const EN2W=(e,n)=>[(-e*.940+n*.342)*1000,(e*.342+n*.940)*1000]; // (east,north) km -> world (x,z) m
const hsh=(x,y)=>{const s=Math.sin(x*127.1+y*311.7)*43758.5453;return s-Math.floor(s);};
const vnJ=(x,y)=>{const i=Math.floor(x),j=Math.floor(y),f=x-i,g=y-j;const u=f*f*(3-2*f),v=g*g*(3-2*g);return lerp(lerp(hsh(i,j),hsh(i+1,j),u),lerp(hsh(i,j+1),hsh(i+1,j+1),u),v);};
const fbmJ=(x,y,n)=>{let s=0,a=.5;for(let i=0;i<n;i++){s+=a*vnJ(x,y);x=x*2.03+5.1;y=y*2.03+1.3;a*=.5;}return s;};
const ridgeJ=(x,y,n)=>{let s=0,a=.5;for(let i=0;i<n;i++){s+=a*(1-Math.abs(vnJ(x,y)*2-1));x=x*2.1+3.3;y=y*2.1+7.7;a*=.5;}return s;};
function mountain(cE,cN,sizeKm,N,hfn,colfn){const g=new THREE.PlaneGeometry(sizeKm*1000,sizeKm*1000,N,N);g.rotateX(-Math.PI/2);const p=g.attributes.position;const col=[],EN=[];
 for(let i=0;i<p.count;i++){const e=cE+p.getX(i)/1000,n=cN-p.getZ(i)/1000;EN.push([e,n]);const h=hfn(e,n);const [x,z]=EN2W(e,n);p.setXYZ(i,x,h,z);}
 g.computeVertexNormals();const nr=g.attributes.normal;
 for(let i=0;i<p.count;i++){const h=p.getY(i);const c=colfn(h,nr.getY(i),EN[i][0],EN[i][1]);col.push(c[0],c[1],c[2]);}
 g.setAttribute('color',new THREE.Float32BufferAttribute(col,3));
 const mt=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.95,metalness:0});
 mt.onBeforeCompile=sh=>{sh.vertexShader='varying vec3 vWP;varying vec3 vWN;\n'+sh.vertexShader.replace('#include <worldpos_vertex>','#include <worldpos_vertex>\nvWP=(modelMatrix*vec4(transformed,1.)).xyz;vWN=normal;');
  sh.fragmentShader=sh.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vWP;varying vec3 vWN;\nfloat hs(vec2 p){vec3 p3=fract(vec3(p.xyx)*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}\nfloat vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),f.x),f.y);}\nfloat fb(vec2 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*vn(p);p=mat2(.8,.6,-.6,.8)*p*2.1+3.;a*=.5;}return s;}')
  .replace('#include <color_fragment>','#include <color_fragment>\nfloat dn=fb(vWP.xz*.0011);float dn2=fb(vWP.xz*.006+7.);float sl=1.-clamp(vWN.y,0.,1.);diffuseColor.rgb*=.45+.9*dn*(.6+.8*dn2);diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.75,.9,.7),smoothstep(.15,.5,sl)*.6);');};
 mt.customProgramCacheKey=()=>'mtn';
 const m=new THREE.Mesh(g,mt);m.receiveShadow=false;scene.add(m);return m;}
// West Maui: deeply eroded old volcano, radial valleys (Iao), green upper slopes, dry brown on the leeward / lower flanks
mountain(-16.5,.5,30,220,(e,n)=>{const de=e+15.9,dn=n-.5;const r=Math.hypot(de/1.0,dn/1.12);const a=Math.atan2(dn,de);
  let h=1.78*Math.exp(-Math.pow(r/6.2,2.2));const val=Math.pow(Math.abs(Math.sin(a*7+fbmJ(e*.3,n*.3,3)*4)),.6);h*=lerp(.62,1,val*sm((r-1)/3)+(1-sm((r-1)/3)));
  h*=.82+.36*ridgeJ(e*.35,n*.35,5);const edge=1-Math.hypot((e+16.5)/11.5,(n-.5)/12.5);h=h*sm(edge*3)-.03-(edge<0?.2:0);return Math.max(-60,h*1000);},
 (h,ny,e,n)=>{const k=sm((h-200)/700),st=1-ny;const g=[.04,.085,.03],b=[.19,.14,.075];const lush=sm(((n-.5)-(e+15.9))/8+.3);let c=[0,1,2].map(i=>lerp(b[i],g[i],cl(k*.7+lush*.5)));const f=.8+.4*fbmJ(e*2,n*2,3);return c.map(v=>v*f*(1-st*.3));});
// Haleakala: broad shield, pasture/forest belt, bare reddish-brown summit area
mountain(22.,-17.,62,220,(e,n)=>{const de=e-19.2,dn=n+19.6;const r=Math.hypot(de,dn*1.1);let h=3.06*Math.pow(Math.max(0,1-r/24),1.4);
  h+=(.10*ridgeJ(e*.2,n*.2,5)*sm(r/6)+.05*fbmJ(e*.8,n*.8,3))*sm((24-r)/5);h-=.04;const coast=1-Math.hypot((e-28)/29,(n+19.6)/22);h=h*sm(coast*4)+(coast<0?-.3:0);return Math.max(-80,h*1000);},
 (h,ny)=>{const c1=[.11,.12,.05],c2=[.05,.085,.03],c3=[.16,.10,.07],c4=[.22,.17,.14];let c=h<700?c1:h<2000?[0,1,2].map(i=>lerp(c2[i],c3[i],sm((h-1300)/700))):[0,1,2].map(i=>lerp(c3[i],c4[i],sm((h-2000)/800)));
  if(h<700)c=[0,1,2].map(i=>lerp(c1[i],c2[i],sm((h-250)/450)));return c.map(v=>v*(.9+.2*(1-ny)));});

// ---------------- cloud banks: Haleakala's afternoon cloud belt + cap over West Maui (soft lit billboards) ----------------
const cloudTex=(()=>{const c=document.createElement('canvas');c.width=c.height=256;const g=c.getContext('2d');
 for(let i=0;i<260;i++){const a=rnd()*6.28,rr=Math.pow(rnd(),.8);const x=128+Math.cos(a)*rr*92,y=150+Math.min(Math.sin(a)*rr*55,18),s=lerp(10,34,rnd())*(1.2-rr*.5);const gr=g.createRadialGradient(x,y,0,x,y,s);gr.addColorStop(0,'rgba(255,255,255,.16)');gr.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=gr;g.fillRect(0,0,256,256);}
 const t=new THREE.CanvasTexture(c);return t;})();
const cloudMat=new THREE.ShaderMaterial({transparent:true,depthWrite:false,fog:true,uniforms:THREE.UniformsUtils.merge([THREE.UniformsLib.fog,{map:{value:cloudTex}}]),
 vertexShader:`varying vec2 vUv;#include <fog_pars_vertex>
 void main(){vUv=uv;vec4 mvPosition=viewMatrix*vec4((instanceMatrix*vec4(0.,0.,0.,1.)).xyz,1.);float s=length(instanceMatrix[0].xyz);mvPosition.xy+=position.xy*s;gl_Position=projectionMatrix*mvPosition;
 #include <fog_vertex>
 }`,
 fragmentShader:`uniform sampler2D map;varying vec2 vUv;#include <fog_pars_fragment>
 void main(){vec4 t=texture2D(map,vUv);vec3 c=mix(vec3(.52,.57,.66),vec3(.98,.98,.97),smoothstep(.25,.8,vUv.y));gl_FragColor=vec4(c,clamp(t.a*.8,0.,.6));
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 #include <fog_fragment>
 }`});
cloudMat.vertexShader=cloudMat.vertexShader.replace('varying vec2 vUv;#include','varying vec2 vUv;\n#include');cloudMat.fragmentShader=cloudMat.fragmentShader.replace('varying vec2 vUv;#include','varying vec2 vUv;\n#include');
{const L=[];for(let i=0;i<380;i++){let e,n,h,s;if(i<300){const a=lerp(-.3,4.5,rnd());const rr=lerp(9,18,rnd());e=19.2+Math.cos(a)*rr;n=-19.6+Math.sin(a)*rr*.95;h=lerp(1300,2600,rnd());s=lerp(1400,3200,rnd());}
  else{const a=rnd()*6.28,rr=Math.pow(rnd(),.6)*4.5;e=-15.9+Math.cos(a)*rr;n=.5+Math.sin(a)*rr;h=lerp(1500,2200,rnd());s=lerp(1000,2200,rnd());}
  const [x,z]=EN2W(e,n);L.push([x,h,z,s]);}
 const cm=new THREE.InstancedMesh(new THREE.PlaneGeometry(1,.42),cloudMat,L.length);const o=new THREE.Object3D();L.forEach((q,i)=>{o.position.set(q[0],q[1],q[2]);o.scale.setScalar(q[3]);o.updateMatrix();cm.setMatrixAt(i,o.matrix);});cm.frustumCulled=false;cm.renderOrder=2;scene.add(cm);}
// a few airport buildings (terminal, hangars) west of the runway
{const bm=new THREE.MeshStandardMaterial({color:0xb9b4a8,roughness:.8}),rm=new THREE.MeshStandardMaterial({color:0x5d6a6e,roughness:.6,metalness:.3});
 [[560,1250,40,9,300,bm],[470,950,60,11,45,rm],[470,880,50,10,40,rm],[600,1560,70,8,30,bm],[330,1650,25,24,25,bm]].forEach(b=>{const m=new THREE.Mesh(new THREE.BoxGeometry(b[2],b[3],b[4]),b[5]);m.position.set(b[0],b[3]/2,b[1]);m.castShadow=false;scene.add(m);});
 const tw=new THREE.Mesh(new THREE.CylinderGeometry(3,4,26,12),bm);tw.position.set(380,13,1400);scene.add(tw);const cab=new THREE.Mesh(new THREE.CylinderGeometry(5,4,4,12),new THREE.MeshStandardMaterial({color:0x223038,roughness:.2,metalness:.5}));cab.position.set(380,28,1400);scene.add(cab);}
// runway edge lights every 60 m
{const L=[];for(let z=0;z<=2132;z+=60.96)for(const x of[-24.4,24.4])L.push([x,z]);const g=new THREE.CylinderGeometry(.09,.12,.42,8);g.translate(0,.21,0);
 const lm=new THREE.InstancedMesh(g,new THREE.MeshStandardMaterial({color:0xd8d4c0,roughness:.4,metalness:.3,emissive:0x332a10}),L.length);const o=new THREE.Object3D();L.forEach((q,i)=>{o.position.set(q[0],0,q[1]);o.updateMatrix();lm.setMatrixAt(i,o.matrix);});lm.castShadow=true;scene.add(lm);}
