// node make.js -> out/thumb_A..E.jpg (1280x720)
const {chromium}=require('playwright');const fs=require('fs'),path=require('path'),http=require('http');
const MT={'.html':'text/html','.woff':'font/woff','.jpg':'image/jpeg','.png':'image/png'};
(async()=>{fs.mkdirSync(path.join(__dirname,'out'),{recursive:true});const srv=http.createServer((q,r)=>{const f=path.join(__dirname,decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end();return;}r.writeHead(200,{'Content-Type':MT[path.extname(f)]||'application/octet-stream'});r.end(d);});}).listen(8999);
 const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});
 for(const v of(process.argv[2]||'A,B,C,D,E').split(',')){await p.goto(`http://localhost:8999/thumbs.html?v=${v}`);await p.waitForFunction('window.done===true');await p.screenshot({path:path.join(__dirname,'out',`thumb_${v}.jpg`),type:'jpeg',quality:92});console.log(v);}
 await b.close();srv.close();})();
