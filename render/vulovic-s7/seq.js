// Renders clean footage frames (no HUD/text) from the S1/S2 bundles for reuse in S7.
// node seq.js  -> writes media/seq/<name>_NNN.jpg (1280x720). Needs the S1/S2 working copies with node_modules.
const {chromium}=require('playwright');const fs=require('fs'),path=require('path'),http=require('http');
const ONLY=process.argv[2];
const JOBS=[ // [name, bundleDir, kind, shot, t0, t1, fps, dur]
 ['chain','../vulovic-s2','s2','into_clouds',0.5,2.5,15,7.1],
 ['f1','../vulovic-s1','s1',null,8.0,12.0,15,0],
 ['f2','../vulovic-s2','s2','find',9.0,15.0,15,21.0],
 ['f3','../vulovic-s2','s2','impact',0.0,3.6,15,3.6],
 ['f4','../vulovic-s2','s2','search',2.0,7.2,15,10.0],
 ['final','../vulovic-s2','s2calm','impact',0.0,1.8,30,3.6]];
const MT={'.html':'text/html','.js':'text/javascript','.woff':'font/woff','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.glb':'model/gltf-binary'};
(async()=>{const out=path.join(__dirname,'media/seq');fs.mkdirSync(out,{recursive:true});
 const b=await chromium.launch({args:['--use-angle=metal','--enable-gpu','--ignore-gpu-blocklist']});
 for(const [name,dir,kind,shot,t0,t1,fps,dur] of JOBS){if(ONLY&&name!==ONLY)continue;const root=path.resolve(__dirname,dir);const port=8890+Math.floor(Math.random()*90);
  const srv=http.createServer((q,r)=>{let f=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end();return;}r.writeHead(200,{'Content-Type':MT[path.extname(f)]||'application/octet-stream'});r.end(d);});}).listen(port);
  const p=await b.newPage({viewport:{width:1920,height:1080},deviceScaleFactor:2/3});await p.goto(`http://localhost:${port}/index.html`);await p.waitForFunction('window.ready===true',null,{timeout:120000});
  const n=Math.round((t1-t0)*fps);for(let i=0;i<n;i++){const t=t0+i/fps;
   if(kind=='s1')await p.evaluate(t=>{window.renderAt(t);},t);else if(kind=='s2calm')await p.evaluate(([s,t,d])=>{window.CALM=true;window.renderShot(s,t,d);},[shot,t,dur]);else await p.evaluate(([s,t,d])=>{window.renderShot(s,t,d);},[shot,t,dur]);
   await p.evaluate(()=>{for(const id of['hud','note','cred','card']){const e=document.getElementById(id);if(e)e.style.visibility='hidden';}});
   await p.screenshot({path:path.join(out,`${name}_${String(i).padStart(3,'0')}.jpg`),type:'jpeg',quality:82});}
  await p.close();srv.close();console.log(name,n);}
 await b.close();})();
