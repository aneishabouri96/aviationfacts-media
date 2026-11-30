const {chromium}=require('playwright');const fs=require('fs');const {spawn}=require('child_process');
const http=require('http'),path=require('path');const MT={'.html':'text/html','.js':'text/javascript','.woff':'font/woff','.json':'application/json'};
const server=http.createServer((q,r)=>{let f=path.join(__dirname,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end();return;}r.writeHead(200,{'Content-Type':MT[path.extname(f)]||'application/octet-stream'});r.end(d);});}).listen(8792);
const FNAME=process.env.FN||'renderAt';const mode=process.argv[2];// 'frames t1,t2,..' or 'video out.mp4 fps dur'
(async()=>{const b=await chromium.launch({args:(process.env.GPU==='0'?['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']:['--use-angle=metal','--enable-gpu','--ignore-gpu-blocklist'])});
const p=await b.newPage({viewport:{width:1080,height:1920}});p.on('pageerror',e=>console.log('E',e.message));p.on('console',m=>console.log('C',m.text()));
await p.goto('http://localhost:8792/index.html');await p.waitForFunction('window.ready===true',null,{timeout:60000});await p.evaluate(()=>document.fonts.ready);
if(mode==='frames'){for(const t of process.argv[3].split(',').map(Number)){const t0=Date.now();await p.evaluate(([t,f])=>window[f](t),[t,FNAME]);await p.screenshot({path:`chk_${t}.jpg`,type:'jpeg',quality:88});console.log(t,Date.now()-t0,'ms');}}
else{const out=process.argv[3],fps=+process.argv[4],dur=+process.argv[5],st=+(process.argv[6]||0);const n=Math.round(fps*dur);
 const ff=spawn('ffmpeg',['-loglevel','error','-y','-f','image2pipe','-framerate',String(fps),'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p',out]);
 const t0=Date.now();for(let i=Math.round(st*fps);i<n;i++){await p.evaluate(([t,f])=>window[f](t),[i/fps,FNAME]);const buf=await p.screenshot({type:'jpeg',quality:94});if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r));if(i%30==0)console.log(i,((Date.now()-t0)/1000).toFixed(0)+'s');}
 ff.stdin.end();await new Promise(r=>ff.on('close',r));}
await b.close();server.close();})();
