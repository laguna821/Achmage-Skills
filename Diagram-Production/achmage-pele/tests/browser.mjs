import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import http from 'node:http';
import {fileURLToPath,pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
const root=fileURLToPath(new URL('../',import.meta.url));
const {chromium}=await import(process.env.PLAYWRIGHT_MODULE?pathToFileURL(process.env.PLAYWRIGHT_MODULE).href:'playwright');
const out=path.resolve(process.argv[2]);fs.mkdirSync(out,{recursive:true});
const server=http.createServer((req,res)=>{const pathname=decodeURIComponent(new URL(req.url,'http://localhost').pathname);const p=path.resolve(root,'.'+pathname);if(!p.startsWith(root)){res.writeHead(403).end();return;}try{const b=fs.readFileSync(p);res.setHeader('content-type',({'.mjs':'text/javascript','.js':'text/javascript','.html':'text/html','.css':'text/css','.woff2':'font/woff2'})[path.extname(p)]||'application/octet-stream');res.end(b);}catch{res.writeHead(404).end();}});await new Promise(r=>server.listen(0,'127.0.0.1',r));
const browser=await chromium.launch({...(process.platform==='win32'?{channel:'msedge'}:{}),headless:true});const page=await browser.newPage();const checks=[],errors=[];page.on('pageerror',e=>errors.push(e.message));
async function check(name,fn){try{await fn();checks.push({name,ok:true});}catch(e){checks.push({name,ok:false,message:e.message});}}
const base='http://127.0.0.1:'+server.address().port;
try{
 await page.goto(base+'/gallery/index.html');await page.evaluate(()=>document.fonts.ready);
 for(const width of [360,768,1440])for(const dark of [false,true]){
  await page.setViewportSize({width,height:1000});await page.selectOption('#width',String(width));
  if((await page.getAttribute('body','data-theme')==='dark')!==dark)await page.click('#theme');
  await check('gallery '+width+' '+dark,async()=>{assert(await page.locator('#stage svg').count());assert(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1));});
  await page.screenshot({path:path.join(out,`gallery-${width}-${dark?'dark':'light'}.png`),fullPage:true});
 }
 await check('theme keeps SVG identity',async()=>{assert(await page.evaluate(()=>{const old=document.querySelector('#stage svg');document.querySelector('#theme').click();return old===document.querySelector('#stage svg');}));});
 await check('all catalog selections',async()=>{for(const id of await page.locator('[data-type]').evaluateAll(bs=>bs.map(b=>b.dataset.type))){await page.locator(`[data-type="${id}"]`).click();assert.equal(await page.locator('#stage > svg').count(),1);await page.locator('#stage').screenshot({path:path.join(out,'type-'+id+'.png')});}});
 await page.goto(base+'/gallery/playground.html');await page.waitForFunction(()=>window.ready===true);await page.setViewportSize({width:1000,height:1000});
 await check('fonts loaded',async()=>assert(await page.evaluate(()=>document.fonts.check('18px "Achmage SameTone"'))));
 await check('invalid current source preserves last figure',async()=>{assert(await page.evaluate(async()=>{const old=controller.result.svg;await controller.update('not a diagram');return !!controller.error&&controller.result.svg===old&&controller.element.textContent.includes('이전 정상');}));});
 await check('recovery',async()=>{assert(await page.evaluate(async()=>{await controller.update('flowchart TB\n A[다시 확인]-->B[완료]');return !controller.error&&controller.result.source.includes('다시 확인');}));});
 await check('mounted theme identity',async()=>assert(await page.evaluate(()=>{const svg=controller.element.querySelector('svg');controller.setTheme('dark');return svg===controller.element.querySelector('svg');})));
 await check('font remeasure',async()=>assert(await page.evaluate(async()=>{const svg=controller.element.querySelector('svg');await controller.setFont('pretendard');return !controller.error&&controller.result.font==='pretendard'&&svg!==controller.element.querySelector('svg');})));
 await check('keyboard selection and source data',async()=>{const mark=page.locator('#stats [data-key]').first();await mark.focus();await page.keyboard.press('Enter');assert.equal(await mark.getAttribute('aria-pressed'),'true');assert((await page.locator('#stats [data-detail]').innerText()).includes('신규 시작'));});
 await check('selection persists by key',async()=>assert(await page.evaluate(async()=>{await stats.update(statInput);return stats.element.querySelector('[data-key="quarter-0"]').getAttribute('aria-pressed')==='true';})));
 await check('hide show refresh',async()=>assert(await page.evaluate(async()=>{const h=document.getElementById('host');h.hidden=true;h.hidden=false;await controller.refresh();return !!controller.result&&!controller.error;})));
 await page.screenshot({path:path.join(out,'playground.png'),fullPage:true});
 await check('destroy stops future work',async()=>assert(await page.evaluate(async()=>{const el=controller.element;controller.destroy();await controller.refresh();let threw=false;try{controller.update('flowchart TB\n A-->B');}catch{threw=true;}return !el.isConnected&&threw;})));
 await check('no page errors',()=>assert.deepEqual(errors,[]));
}finally{await browser.close();await new Promise(r=>server.close(r));}
fs.writeFileSync(path.join(out,'browser.json'),JSON.stringify({checks,errors},null,2));console.log(JSON.stringify(checks));if(checks.some(x=>!x.ok))process.exitCode=1;
