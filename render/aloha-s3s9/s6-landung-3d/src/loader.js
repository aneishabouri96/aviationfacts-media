// ---------------- load the 737 ----------------
new GLTFLoader().load('models/b737.glb',g=>{const m=g.scene;const b=new THREE.Box3().setFromObject(m),s=new THREE.Vector3(),c=new THREE.Vector3();b.getSize(s);b.getCenter(c);m.position.sub(c);
 window.dims=[s.x,s.y,s.z];
 m.traverse(o=>{if(o.isMesh){const mm=o.material;const nm=(mm.name||'');
   if(/^b737_paint_(top|side|bottom)$/.test(nm)){mm.map=white;mm.color.set(0xffffff);mm.metalness=.2;mm.roughness=.33;livery(mm);}
   if(/nac_paint/.test(nm)){mm.map=null;mm.color.set(0xd9dce0);mm.metalness=.85;mm.roughness=.22;}
   if(/wing_paint/.test(nm)){mm.map=null;mm.color.set(0xc9ccd0);mm.metalness=.4;mm.roughness=.4;} mm.needsUpdate=true;}});
 window.M=m;m.traverse(o=>{if(o.isMesh&&/^(eal_1|aerial_atc)$/.test(o.name))o.visible=false;});plane.add(m);
 {plane.updateMatrixWorld(true);const rc=new THREE.Raycaster(),paint=[];m.traverse(o=>{if(o.isMesh&&o.visible&&/b737_paint/.test(o.material.name||''))paint.push(o);});
  const yc=-2.45,NZ=24,NA=16,A=0.62,pos=[],idx=[];const z0=8.45,z1=13.55;
  for(let i=0;i<=NZ;i++){const z=z0+(z1-z0)*i/NZ;let ys=[];for(const sx of[-1.18,1.18]){rc.set(new THREE.Vector3(sx,-9,z),new THREE.Vector3(0,1,0));const h=rc.intersectObjects(paint,false)[0];if(h)ys.push(h.point.y);}
   const y=ys.length?ys.reduce((a,b)=>a+b)/ys.length:-4.2;const r=Math.hypot(1.18,y-yc)+.004;
   for(let j=0;j<=NA;j++){const a=-A+2*A*j/NA;pos.push(Math.sin(a)*r,yc-Math.cos(a)*r,z);}}
  for(let i=0;i<NZ;i++)for(let j=0;j<NA;j++){const a=i*(NA+1)+j,b=a+NA+1;idx.push(a,a+1,b,a+1,b+1,b);}
  const gg=new THREE.BufferGeometry();gg.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));gg.setIndex(idx);gg.computeVertexNormals();
  const pmat=new THREE.MeshStandardMaterial({color:0xffffff,map:white,metalness:.2,roughness:.33});pmat.name='b737_paint_patch';livery(pmat,{noHole:true});
  plane.add(new THREE.Mesh(gg,pmat));}
