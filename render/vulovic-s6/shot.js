// node shot.js frames shot:t,shot:t  |  node shot.js plan plan.json out.mp4   (GPU=0 for CPU)
const {chromium}=require('playwright');const fs=require('fs');const {spawn}=require('child_process');
const http=require('http'),path=require('path');const MT={'.html':'text/html','.js':'text/javascript','.woff':'font/woff','.json':'application/json','.glb':'model/gltf-binary','.jpg':'image/jpeg','.png':'image/png'};
const PORT=+(process.env.PORT||8798);
const server=http.createServer((q,r)=>{let f=path.join(__dirname,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end();return;}r.writeHead(200,{'Content-Type':MT[path.extname(f)]||'application/octet-stream'});r.end(d);});}).listen(PORT);
const mode=process.argv[2];
(async()=>{const b=await chromium.launch({args:(process.env.GPU==='0'?['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']:['--use-angle=metal','--enable-gpu','--ignore-gpu-blocklist'])});
const p=await b.newPage({viewport:{width:1920,height:1080}});p.on('pageerror',e=>console.log('E',e.message));
await p.goto(`http://localhost:${PORT}/index.html`);await p.waitForFunction('window.ready===true',null,{timeout:120000});await p.evaluate(()=>document.fonts.ready);
const plan=JSON.parse(fs.readFileSync(path.join(__dirname,'plan.json')));const dur=Object.fromEntries(plan.map(x=>[x[0],x[2]]));
if(mode==='frames'){for(const it of process.argv[3].split(',')){const [s,t]=it.split(':');await p.evaluate(([s,t,d])=>renderShot(s,t,d),[s,+t,dur[s]||6]);await p.screenshot({path:`chk_${s}_${t}.jpg`,type:'jpeg',quality:90});console.log(it);}}
else{const pl=JSON.parse(fs.readFileSync(process.argv[3]));const out=process.argv[4];
 const ff=spawn('ffmpeg',['-loglevel','error','-y','-f','image2pipe','-framerate','30','-c:v','mjpeg','-i','-','-c:v','libx264','-preset','medium','-crf','25','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',out]);
 const t0=Date.now();for(const [s,st,d] of pl){const n=Math.round(d*30);for(let i=0;i<n;i++){await p.evaluate(([s,t,d])=>renderShot(s,t,d),[s,st+i/30,d]);const buf=await p.screenshot({type:'jpeg',quality:94});if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r));}console.log(s,((Date.now()-t0)/1000).toFixed(0)+'s');}
 ff.stdin.end();await new Promise(r=>ff.on('close',r));}
await b.close();server.close();})();
