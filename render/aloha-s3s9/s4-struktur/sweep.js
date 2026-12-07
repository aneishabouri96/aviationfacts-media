// no screenshots: runs renderAt over the whole timeline, reports JS errors and cards/texts running off-screen
const {chromium}=require('playwright');const fs=require('fs'),http=require('http'),path=require('path');
const D=process.argv[2],PORT=+process.argv[3],END=+process.argv[4],STEP=+(process.argv[5]||.25);
const MT={'.html':'text/html','.js':'text/javascript','.json':'application/json','.woff':'font/woff','.glb':'model/gltf-binary'};
const server=http.createServer((q,r)=>{let f=path.join(D,decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end();return;}r.writeHead(200,{'Content-Type':MT[path.extname(f)]||'application/octet-stream'});r.end(d);});}).listen(PORT);
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});const p=await b.newPage({viewport:{width:1920,height:1080}});const errs=new Set();p.on('pageerror',e=>errs.add(e.message));
await p.goto(`http://localhost:${PORT}/index.html`);await p.waitForFunction('window.ready===true',null,{timeout:120000});
const res=await p.evaluate(([END,STEP])=>{const out=new Set();for(let t=0;t<=END;t+=STEP){try{window.renderAt(t);}catch(e){out.add('ERR@'+t.toFixed(2)+' '+e.message);continue;}
 document.querySelectorAll('.card').forEach(c=>{if(+c.style.opacity>.5){const r=c.getBoundingClientRect();if(r.left<30||r.right>1890)out.add('card off '+c.id+' '+Math.round(r.left)+'-'+Math.round(r.right));}});
 document.querySelectorAll('#L text').forEach(x=>{const o=x.closest('[opacity]');const r=x.getBoundingClientRect();if(r.width>0&&(r.left<20||r.right>1900||r.top<10||r.bottom>1075))out.add('text off "'+x.textContent+'" @'+t.toFixed(1));});}
 return [...out];},[END,STEP]);
console.log([...errs,...res].join('\n')||'clean');await b.close();server.close();})();
