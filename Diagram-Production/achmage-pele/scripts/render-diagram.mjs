import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createNodeRenderer} from '../runtime/node.mjs';
import {dataTable,esc} from '../runtime/render.mjs';
import {FONTS} from '../runtime/brand.mjs';
const args=process.argv.slice(2),arg=n=>args.includes(n)?args[args.indexOf(n)+1]:undefined;
if(!arg('--input')||!arg('--out'))throw Error('node scripts/render-diagram.mjs --input SOURCE.mmd|JSON --out OUTPUT.svg [--profile web|slide|report|note|image] [--theme light|dark] [--font sametone|pretendard] [--width 760]');
const file=arg('--input'),input=file.endsWith('.json')?JSON.parse(fs.readFileSync(file,'utf8')):fs.readFileSync(file,'utf8');
const engine=await createNodeRenderer({canvasModule:arg('--canvas-module')});
const opts={profile:arg('--profile')||'web',theme:arg('--theme')||'light',font:arg('--font')||'sametone',...(arg('--width')?{width:Number(arg('--width'))}:{})};
const result=engine.render(input,opts),out=path.resolve(arg('--out'));
fs.mkdirSync(path.dirname(out),{recursive:true});
fs.writeFileSync(out+'.json',JSON.stringify({...result,svg:undefined,fonts:engine.fonts},null,2));
if(!result.ok){console.error(JSON.stringify(result.diagnostics));process.exitCode=1;}else{
 const font=FONTS[opts.font],bytes=fs.readFileSync(fileURLToPath(new URL('../assets/fonts/'+font.file,import.meta.url)));
 const css=`@font-face{font-family:'${font.family}';src:url(data:font/woff2;base64,${bytes.toString('base64')}) format('woff2');font-weight:100 900}`;
 const svg=result.svg.replace('<style>','<style>'+css);
 fs.writeFileSync(out,svg);
 fs.writeFileSync(out+'.html',`<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>${esc(result.title)}</title><style>${css}body{font-family:'${font.family}';max-width:1100px;margin:32px auto;padding:0 20px}table{border-collapse:collapse;width:100%}td,th{padding:10px;border-bottom:1px solid #bbb;text-align:left}.view{overflow:auto}pre{white-space:pre-wrap;font:inherit}</style><h1>${esc(result.title)}</h1><p>${esc(result.description)}</p><div class="view">${svg}</div>${dataTable(result.items)}<p>${result.diagnostics.map(x=>esc(x.message)).join(' ')}</p><details><summary>원본 입력</summary><pre>${esc(result.source)}</pre></details></html>`);
 console.log(JSON.stringify({out,profile:opts.profile,diagnostics:result.diagnostics,measurement:result.measurement}));
}
