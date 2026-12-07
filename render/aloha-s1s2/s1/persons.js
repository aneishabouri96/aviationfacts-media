// Photogrammetry people (CC BY): "MAX 2.0" by vrcityphoto, "Brandon seated pose" by goodrobot (Sketchfab). Cropped + normalised at load time.
import * as THREE from 'three';import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
function bake(root,pre,cut=.40){root.updateMatrixWorld(true);const parts=[];
 root.traverse(o=>{if(!o.isMesh)return;let g=o.geometry.clone().applyMatrix4(o.matrixWorld);if(g.index)g=g.toNonIndexed();parts.push({g,mat:o.material});});
 const keep=(test)=>parts.map(({g,mat})=>{const p=g.attributes.position,n=p.count/3,attrs=Object.keys(g.attributes);const ok=[];
   for(let t=0;t<n;t++){const cx=(p.getX(3*t)+p.getX(3*t+1)+p.getX(3*t+2))/3,cy=(p.getY(3*t)+p.getY(3*t+1)+p.getY(3*t+2))/3,cz=(p.getZ(3*t)+p.getZ(3*t+1)+p.getZ(3*t+2))/3;if(test(cx,cy,cz))ok.push(t);}
   const ng=new THREE.BufferGeometry();for(const a of attrs){const src=g.attributes[a],sz=src.itemSize,arr=new src.array.constructor(ok.length*3*sz);ok.forEach((t,i)=>{for(let k=0;k<3*sz;k++)arr[i*3*sz+k]=src.array[t*3*sz+k];});ng.setAttribute(a,new THREE.BufferAttribute(arr,sz,src.normalized));}
   return {g:ng,mat};});
 let P=keep(pre||(()=>true));
 // adaptive person crop: ground removed, narrow window around the upper body
 let y0=1e9,y1=-1e9;P.forEach(({g})=>{g.computeBoundingBox();y0=Math.min(y0,g.boundingBox.min.y);y1=Math.max(y1,g.boundingBox.max.y);});const H=y1-y0;
 const xs=[],zs=[];P.forEach(({g})=>{const p=g.attributes.position;for(let i=0;i<p.count;i+=7)if(p.getY(i)>y0+.65*H){xs.push(p.getX(i));zs.push(p.getZ(i));}});xs.sort((a,b)=>a-b);zs.sort((a,b)=>a-b);
 const cx=xs[xs.length>>1],cz=zs[zs.length>>1];
 P=P.map(({g,mat})=>({g,mat}));
 const parts2=[];P.forEach(({g,mat})=>parts2.push({g,mat}));
 const fin=parts2.map(({g,mat})=>{const tmp=new THREE.Mesh(g,mat);return tmp;});
 const grp=new THREE.Group();const test=(x,y,z)=>y>y0+cut*H&&Math.abs(x-cx)<.24*H&&Math.abs(z-cz)<.42*H;
 // second pass with the adaptive test
 const root2=new THREE.Group();fin.forEach(m=>root2.add(m));
 return {root2,test,y0,H,cx,cz};}
function finish(root2,test,y0,H,cx,cz,targetH,faceSign){
 const out=new THREE.Group();const tmp=bakeKeep(root2,test);tmp.forEach(({g,mat})=>{g.translate(-cx,-y0,-cz);g.scale(targetH/H,targetH/H,targetH/H);g.computeVertexNormals();
  const m=new THREE.Mesh(g,mat);mat.roughness=.85;mat.metalness=0;out.add(m);});
 out.rotation.y=faceSign;const w=new THREE.Group();w.add(out);return w;}
function bakeKeep(root,test){const res=[];root.traverse(o=>{if(!o.isMesh)return;const g=o.geometry,p=g.attributes.position,n=p.count/3,attrs=Object.keys(g.attributes);const ok=[];
  for(let t=0;t<n;t++){const cx=(p.getX(3*t)+p.getX(3*t+1)+p.getX(3*t+2))/3,cy=(p.getY(3*t)+p.getY(3*t+1)+p.getY(3*t+2))/3,cz=(p.getZ(3*t)+p.getZ(3*t+1)+p.getZ(3*t+2))/3;if(test(cx,cy,cz))ok.push(t);}
  const ng=new THREE.BufferGeometry();for(const a of attrs){const src=g.attributes[a],sz=src.itemSize,arr=new src.array.constructor(ok.length*3*sz);ok.forEach((t,i)=>{for(let k=0;k<3*sz;k++)arr[i*3*sz+k]=src.array[t*3*sz+k];});ng.setAttribute(a,new THREE.BufferAttribute(arr,sz,src.normalized));}
  res.push({g:ng,mat:o.material});});return res;}
// [file, face rotation (to face -z), seated height ground->head (m), y offset, crop fraction]
const SPECS=[['hi/max.glb',Math.PI,1.38,0,.55],['hi/p41.glb',Math.PI/2,1.36,0,.55],['hi/p46.glb',Math.PI,1.38,0,.58],['hi/p47.glb',Math.PI,1.32,0,.55],
 ['hi/p31.glb',Math.PI,1.30,0,.55],['hi/r3.glb',Math.PI,1.32,0,.55],
 ['hi/r1.glb',Math.PI,1.36,0,.55,1],['hi/r2.glb',Math.PI,1.36,0,.55,1],['hi/r5.glb',Math.PI,1.32,0,.55,1],['hi/r6.glb',Math.PI,1.38,0,.55,1],['hi/r7.glb',Math.PI,1.34,0,.55,1]];
export async function loadPeople(base='models/'){const L=new GLTFLoader();const get=u=>new Promise((ok,no)=>L.load(u,g=>ok(g.scene),undefined,no));const T=[];
 for(const [f,face,th,yo,cut,shirt] of SPECS){try{const s=await get(base+f);const b=bake(s,null,cut);const w=finish(b.root2,b.test,b.y0,b.H,b.cx,b.cz,th,face);w.children[0].position.y+=yo;w.userData.neck=shirt?th-.20:-9;T.push(w);}catch(e){console.log('person fail',f,e.message)}}
 return T;}
