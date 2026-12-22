import fs from 'node:fs';import path from 'node:path';import assert from 'node:assert/strict';import {pathToFileURL} from 'node:url';import {bindById,bindXY,tags} from './bind-svg.mjs';
import {completionRate} from '../assets/data.mjs';
const arg=n=>{let i=process.argv.indexOf(n);return i<0?null:process.argv[i+1];};const mod=arg('--pele-module'),out=arg('--out');if(!mod||!out)throw new Error('--pele-module 및 --out 필요');
const {render}=await import(pathToFileURL(mod));const results=[];
function test(name,f){f();results.push({name,passed:true});}
const item=(key)=>({key,label:key,detail:'설명',evidence:'가상'});
const xy=(values,type='bar')=>render('xychart-beta\n x-axis ['+values.map((_,i)=>'"Q'+i+'"').join(',')+']\n y-axis "값" 0 --> 100\n '+type+' ['+values.join(',')+']',{fontSize:18,maxWidth:700,links:false,images:false}).svg;
test('새 값 막대와 ID 연결',()=>{let values=[7,43,19,88],svg=bindXY(xy(values),[{type:'bar',values,items:values.map((_,i)=>item('bar-'+i))}]);assert.equal(tags(svg).filter(t=>t.attrs['data-key']).length,4);});
test('잘못된 값순서 거절',()=>{let values=[7,43,19,88];assert.throws(()=>bindXY(xy(values),[{type:'bar',values:[43,7,19,88],items:values.map((_,i)=>item('wrong-'+i))}]),/불일치/);});
test('동일 값의 서로 다른 관측ID',()=>{let v=[40,40,61,72],s=bindXY(xy(v),[{type:'bar',values:v,items:v.map((_,i)=>item('equal-'+i))}]);assert.equal(new Set(tags(s).filter(t=>t.attrs['data-key']).map(t=>t.attrs['data-key'])).size,4);});
test('노드 누락ID 거절',()=>{let s=render('flowchart TB\n A[실제 노드] --> B[다른 노드]').svg;assert.throws(()=>bindById(s,[{className:'pele-node',id:'missing',item:item('missing')}]),/불일치/);});
test('한글노드 자체닫힘 구조 보존',()=>{let s=render('flowchart TB\n A[긴 한국어 검토 조건] --> B[새 근거]').svg;s=bindById(s,[{className:'pele-node',id:'A',item:item('ko')}]);assert.equal(tags(s).filter(t=>t.attrs['data-key']).length,1);});
let dense={points:75,rendered:0,blocked:false};
test('고밀도 꺾은선 표식 생략 감지',()=>{const v=Array.from({length:75},(_,i)=>10+i%80),s=xy(v,'line');dense.rendered=tags(s).filter(t=>t.name==='circle'&&t.parent?.attrs.class?.includes('pele-line')).length;assert(dense.rendered<v.length);assert.throws(()=>bindXY(s,[{type:'line',values:v,items:v.map((_,i)=>item('dense-'+i))}]),/표식 누락/);dense.blocked=true;});
test('실제 생성 산식의 분모0·결측·음수 검사',()=>{assert.equal(completionRate(0,0),null);assert.equal(completionRate(2,null),null);assert.equal(completionRate(null,4),null);assert.equal(completionRate(3,4),75);assert.equal(completionRate(0,4),0);assert.throws(()=>completionRate(5,4));assert.throws(()=>completionRate(-1,4));});
const manifest=JSON.parse(fs.readFileSync(path.join(out,'manifest.json')));assert.equal(manifest.examples.length,6);
for(const m of manifest.examples){assert(fs.existsSync(path.join(out,m.file)));if(m.id!=='narrow'){const d=JSON.parse(fs.readFileSync(path.join(out,m.id+'.json')));const keys=new Set();for(let i=0;i<m.charts;i++){const ts=tags(fs.readFileSync(path.join(out,'svg',m.id+'-'+i+'.svg'),'utf8'));for(const t of ts)if(t.attrs['data-key'])keys.add(t.attrs['data-key']);}assert.deepEqual([...keys].sort(),d.items.map(i=>i.key).sort());}}
results.push({name:'6개 예제 원자료-SVG ID집합',passed:true});
test('모든 독립 SVG에 동작 없는 버튼 없음',()=>{for(const f of fs.readdirSync(path.join(out,'svg'))){const s=fs.readFileSync(path.join(out,'svg',f),'utf8');assert(!s.includes('role="button"'));assert(!s.includes('tabindex="0"'));assert(s.includes('<title'));assert(s.includes('<desc'));}});
const report={pele:'1.6.0',tests:results,dense,scope:'Node 검사. 실제 화면/조작/스크린리더 별도.',at:new Date().toISOString()};fs.writeFileSync(path.join(out,'checks.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
