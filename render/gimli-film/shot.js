// node shot.js frames 1,5,6.5   |   node shot.js video out.mp4 30 9.0   (GPU=0 for CPU/swiftshader)
const {chromium}=require('playwright');const fs=require('fs');const {spawn}=require('child_process');
const http=require('http'),path=require('path');const MT={'.html':'text/html','.js':'text/javascript','.woff':'font/woff','.json':'application/json','.glb':'model/gltf-binary','.gltf':'model/gltf+json','.bin':'application/octet-stream','.png':'image/png','.jpg':'image/jpeg','.ttf':'font/ttf'};
const PORT=+(process.env.PORT||8796);
const server=http.createServer((q,r)=>{let f=path.join(__dirname,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end();return;}r.writeHead(200,{'Content-Type':MT[path.extname(f)]||'application/octet-stream'});r.end(d);});}).listen(PORT);
const mode=process.argv[2];const W=+(process.env.W||1920),H=+(process.env.H||1080);
(async()=>{const b=await chromium.launch({args:(process.env.GPU==='0'?['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']:['--use-angle=metal','--enable-gpu','--ignore-gpu-blocklist'])});
const VPW=+(process.env.VPW||1920),VPH=+(process.env.VPH||1080);const p=await b.newPage({viewport:{width:VPW,height:VPH},deviceScaleFactor:W/VPW});p.on('pageerror',e=>console.log('E',e.message));p.on('console',m=>console.log('C',m.text()));
await p.goto(`http://localhost:${PORT}/${process.env.PAGE||'film.html'}${process.env.Q||''}`);await p.waitForFunction('window.ready===true',null,{timeout:300000});await p.evaluate(()=>document.fonts.ready);
if(mode==='frames'){for(const t of process.argv[3].split(',').map(Number)){const t0=Date.now();await p.evaluate(t=>window.renderAt(t),t);await p.screenshot({path:`chk_${t}.jpg`,type:'jpeg',quality:90});console.log(t,Date.now()-t0,'ms');}}
else{const out=process.argv[3],fps=+process.argv[4],dur=+process.argv[5],st=+(process.argv[6]||0);const n=Math.round(fps*dur);
 const ff=spawn('ffmpeg',['-loglevel','error','-y','-f','image2pipe','-framerate',String(fps),'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','medium','-crf','16','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',out]);
 const t0=Date.now();for(let i=Math.round(st*fps);i<n;i++){await p.evaluate(t=>window.renderAt(t),i/fps);const buf=await p.screenshot({type:'jpeg',quality:94});if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r));if(i%30==0)console.log(i,((Date.now()-t0)/1000).toFixed(0)+'s');}
 ff.stdin.end();await new Promise(r=>ff.on('close',r));}
await b.close();server.close();})();
