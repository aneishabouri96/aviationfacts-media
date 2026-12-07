// ---------------- bent skin petals along the tear (same jag functions as the shader) ----------------
const hhJ=p=>{p=p*.1031;p-=Math.floor(p);p*=p+33.33;p*=p+p;return p-Math.floor(p);};
const plJ=(x,seed)=>{const i=Math.floor(x),f=x-i;return lerp(hhJ(i+seed*17.31),hhJ(i+1+seed*17.31),f)*2-1;};
const jagJ=(x,seed)=>plJ(x*2.4,seed)*.20+plJ(x*8,seed+1)*.075+plJ(x*27,seed+2)*.025;
const zFrontJ=a=>10.95+jagJ(a,1),zAftJ=a=>5.45+jagJ(a,2)*1.3,yEdgeJ=(x,z)=>x<0?-2.92+jagJ(z,3)*1.1:-2.50+jagJ(z,4);
const petalGrp=new THREE.Group();plane.add(petalGrp);
{const pos=[],aR=[],idx=[];let base=0;
 function petal(B,T,D,N,w,l,ang){const NU=4,NV=4;const kap=ang/l;
  for(let i=0;i<=NV;i++)for(let j=0;j<=NU;j++){const u=j/NU-.5,v=i/NV;const lu=l*Math.max(.08,1-Math.abs(u)*1.7+(hhJ(base+j*3.1)-.5)*.5);const sv=v*lu;
   const r0=B.clone().addScaledVector(T,u*w).addScaledVector(D,sv);aR.push(r0.x,r0.y,r0.z);
   const sx=Math.sin(kap*sv)/kap,cx=(1-Math.cos(kap*sv))/kap;const p=B.clone().addScaledVector(T,u*w).addScaledVector(D,sx).addScaledVector(N,cx);pos.push(p.x,p.y,p.z);}
  for(let i=0;i<NV;i++)for(let j=0;j<NU;j++){const a=base+i*(NU+1)+j,b=a+NU+1;idx.push(a,b,a+1,b,b+1,a+1);}base+=(NV+1)*(NU+1);}
 const arcP=p=>Math.atan2(p.x,p.y-YC)*ARC;
 // front and aft edges (circumferential)
 for(const edge of['F','A'])for(let th=-1.80;th<=1.62;th+=.085){if(rnd()<.35)continue;const p0=shellPt(10,th);const a=arcP(p0);const z=edge==='F'?zFrontJ(a):zAftJ(a);
  if(yEdgeJ(p0.x,z)>p0.y)continue;const B=shellPt(z,th,1.003),N=shellN(z,th);const T=new THREE.Vector3(N.y,-N.x,0);const D=new THREE.Vector3(0,0,edge==='F'?-1:1);
  petal(B,T,D,N,lerp(.12,.30,rnd()),lerp(.08,.26,rnd()),lerp(.3,1.5,rnd())*(edge==='F'?1.2:1));}
 // side edges (longitudinal)
 for(const sgn of[-1,1])for(let z=5.6;z<10.85;z+=.1){if(rnd()<.35)continue;const y=yEdgeJ(sgn,z);const [w,top]=prof(z);const h=top-YC;const th=sgn*Math.acos(cl((y-YC)/h,-1,1));
  const B=shellPt(z,th,1.003),N=shellN(z,th);const D=new THREE.Vector3(-N.y*sgn,N.x*sgn,0);if(D.y<0)D.negate();const T=new THREE.Vector3(0,0,1);
  petal(B,T,D,N,lerp(.12,.30,rnd()),lerp(.08,.28,rnd()),lerp(.4,1.7,rnd()));}
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('aR',new THREE.Float32BufferAttribute(aR,3));g.setIndex(idx);g.computeVertexNormals();
 const mm=new THREE.MeshStandardMaterial({color:0xffffff,map:white,metalness:.35,roughness:.3});livery(mm,{piece:true,petal:true});const m=new THREE.Mesh(g,mm);petalGrp.add(m);}
