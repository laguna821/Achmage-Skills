import fs from 'node:fs/promises';import path from 'node:path';import crypto from 'node:crypto';import {fileURLToPath,pathToFileURL} from 'node:url';
import {paper,metrics,effects,hetero,robust,cluster,specs,interval,descriptors,allEffects,explain,modelInfo} from './data.mjs';
const root=path.dirname(fileURLToPath(import.meta.url)),out=path.join(root,'output');await fs.mkdir(out,{recursive:true});
const C={ink:'#142F4C',muted:'#52677D',blue:'#2164A5',teal:'#08777B',line:'#CED9E4',pale:'#EEF3F8',white:'#FFFFFF'};
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;');
const N=(type,geometry={},children=[],key)=>({type,roles:[],geometry:Object.fromEntries(Object.entries(geometry).map(([k,v])=>[k.toLowerCase(),String(v)])),children,...(key?{key}:{})});
const text=(x,y,s,size=28,fill=C.ink,weight=400,anchor='start')=>N('text',{x,y,'font-size':size,'font-family':'Pretendard Variable','font-weight':weight,fill,'text-anchor':anchor},[s]);
const rect=(x,y,w,h,fill=C.pale,stroke='none')=>N('rect',{x,y,width:w,height:h,fill,stroke,'stroke-width':1});
const line=(x1,y1,x2,y2,stroke=C.line,width=2,dash)=>N('line',{x1,y1,x2,y2,stroke,'stroke-width':width,...(dash?{'stroke-dasharray':dash}:{})});
const g=(children,key)=>({...N('g',{},children,key),...(key?{'aria-label':explain(key).label}:{} )});
function svg(children){return N('svg',{viewBox:'0 0 1600 650',width:1600,height:650},[rect(0,0,1600,650,C.white),...children]);}
function xml(n,interactive=true){if(typeof n==='string')return esc(n);let attrs=Object.entries(n.geometry||{}).map(([k,v])=>(k==='viewbox'?'viewBox':k)+'="'+esc(v)+'"').join(' ');if(n.type==='svg')attrs+=' xmlns="http://www.w3.org/2000/svg"';if(n.key&&interactive)attrs+=' data-key="'+esc(n.key)+'" tabindex="0" role="button" aria-label="'+esc(explain(n.key).label)+'"';return '<'+n.type+' '+attrs+'>'+n.children.map(x=>xml(x,interactive)).join('')+'</'+n.type+'>';}
const fmt=(x,d=3)=>(x>0?'+':'')+x.toFixed(d).replace(/(\.\d*?)0+$/,'$1').replace(/\.$/,'');
function forest(rows,{x=0,y=0,w=760,h=440,title='',range=[-.12,.85],ticks=[0,.2,.4,.6,.8],labelW=210,rowH=66,color=C.blue,valueW=120,unit='resolutions / hour',labelFont=28}={}){
 const a=[],left=x+labelW,right=x+w-valueW,top=y+100,bottom=top+rows.length*rowH-20,X=v=>left+(v-range[0])/(range[1]-range[0])*(right-left);
 a.push(text(x,y+36,title,32,C.ink,700),text(right,y+36,'Estimate · 95% CI',23,C.muted,400,'end'));
 for(const t of ticks){a.push(line(X(t),top-24,X(t),bottom+18,t===0?C.muted:C.line,t===0?2:1,t===0?'5 5':null),text(X(t),bottom+52,String(t),24,C.muted,400,'middle'));}
 rows.forEach((r,i)=>{let yy=top+i*rowH,[lo,hi]=interval(r),cross=lo<=0&&hi>=0;const col=cross?C.muted:color;let child=[rect(x,yy-27,w,rowH-8,i%2===0?'#F4F7FA':C.white),text(x+10,yy+8,r.label||modelInfo[r.model]?.label||'',labelFont),line(X(lo),yy,X(hi),yy,col,4),line(X(lo),yy-8,X(lo),yy+8,col,2),line(X(hi),yy-8,X(hi),yy+8,col,2),N('circle',{cx:X(r.b),cy:yy,r:8,fill:cross?C.white:col,stroke:col,'stroke-width':3}),text(x+w-8,yy+8,fmt(r.b),28,col,700,'end')];for(const t of ticks)child.splice(1,0,line(X(t),yy-27,X(t),yy+rowH-35,t===0?C.muted:C.line,t===0?2:1,t===0?'5 5':null)); if(!labelW)child=child.filter(n=>!(n.type==='text'&&n.geometry['font-size']==='0')); a.push(g(child,r.id));});
 a.push(text((left+right)/2,bottom+88,unit,23,C.muted,400,'middle'));return a;
}
const figs=[];
figs.push({id:'methods',tab:'01  Study design',eyebrow:'METHODS',title:'A staggered rollout identifies gains within workers',ko:'단계적 도입에서 같은 상담원의 변화와 비교집단을 함께 읽는다',source:'Table I · Section IV.A–C · Equation (1)',note:'Observational staggered adoption; not a randomized trial of all 5,172 agents.',nodes:svg([
 ...[["5,172","agents"],["3,006,395","chats"],["1,636","post-AI agents"],["25","locations"]].flatMap(([v,l],i)=>[text(20+i*400,60,v,54,C.ink,700),text(20+i*400,104,l,27,C.muted)]),
 line(0,140,1600,140),
 g([rect(20,200,290,126,C.pale),text(40,243,'Chat records',32,C.ink,700),text(40,286,'Agent × month',28)],'sample'),
 ...[[370,200,290,126,'Staggered access','3-hour training','rollout'],[720,200,340,126,'Within-worker model','Agent + time + tenure','rollout'],[1120,200,450,126,'Five outcome measures','Throughput · efficiency · quality','measure']].map(([x,y,w,h,a,b,k])=>g([rect(x,y,w,h,C.pale),text(x+20,y+43,a,30,C.ink,700),text(x+20,y+86,b,25)],k)),
 ...[[310,370],[660,720],[1060,1120]].flatMap(([a,b])=>[line(a,263,b-12,263,C.blue,3),N('path',{d:'M'+(b-22)+' 254 L'+(b-10)+' 263 L'+(b-22)+' 272',fill:'none',stroke:C.blue,'stroke-width':3})]),
 text(20,399,'Identification',30,C.teal,700),text(20,445,'yᵢₜ = β · AIᵢₜ + αᵢ + δₜ + γ′Xᵢₜ + εᵢₜ',36),
 text(20,503,'Standard errors clustered by agent.',28,C.muted),text(20,590,'GPT-3 suggestions to human agents · mainly Philippines → U.S. small businesses',27,C.muted),text(20,633,'Rollout: fall 2020–winter 2021 · AI: activated access · X: tenure-month fixed effects',27,C.muted),
 g([text(900,399,'What the comparison does not resolve',30,C.ink,700),text(900,445,'Time-varying confounding · spillovers',28),text(900,488,'One firm · selected outcomes · turnover',28),text(900,544,'Parallel trends remain an assumption',26,C.muted)],'scope')
])});
const main=effects.filter(e=>e.model==='main');
figs.push({id:'outcomes',tab:'02  Main effects',eyebrow:'RESULTS',title:'Throughput rises; average quality effects remain uncertain',ko:'처리 효율은 개선되지만 품질 동등성을 입증한 것은 아니다',source:'Table II (3) · Table III (1–4)',note:'Every outcome has its own unit and axis. CI = β ± 1.96 × clustered SE; not an equivalence test.',nodes:svg([
 ...main.flatMap((r,i)=>{const m=metrics[i],x=i*320,a=[],X=v=>x+35+(v-m.range[0])/(m.range[1]-m.range[0])*250,[lo,hi]=interval(r),cross=lo<=0&&hi>=0;let col=cross?C.muted:C.blue;
 a.push(text(x+20,32,m.name==='Customer satisfaction'?'Satisfaction · NPS':m.name,27,C.ink,700),text(x+20,97,fmt(r.b,i===3||i===4?2:3),48,col,700),text(x+20,137,['resolutions/hour','minutes','chats/hour','percentage points','NPS points'][i],25,C.muted));
 for(const t of m.ticks)a.push(line(X(t),196,X(t),344,t===0?C.muted:C.line,t===0?2:1,t===0?'5 5':null),text(X(t),382,String(t),24,C.muted,400,'middle'));
 a.push(g([rect(x+10,182,300,165,'#F5F8FB'),line(X(lo),267,X(hi),267,col,5),line(X(lo),253,X(lo),281,col,2),line(X(hi),253,X(hi),281,col,2),N('circle',{cx:X(r.b),cy:267,r:11,fill:cross?C.white:col,stroke:col,'stroke-width':3})],r.id),text(x+20,437,'95% CI',24,C.muted),text(x+20,478,fmt(lo,2)+' to '+fmt(hi,2),28,C.ink,600),text(x+20,540,'N = '+r.n.toLocaleString()+' agent-months',23,C.muted));if(i<4)a.push(line(x+319,0,x+319,570));return a;}),
 line(0,582,1600,582),text(20,626,'+0.301 is ≈15% of the pretreatment baseline: 1.97 resolutions/hour. Regression DV mean: 2.176.',25,C.muted)
])});
figs.push({id:'heterogeneity',tab:'03  Who benefits',eyebrow:'DISTRIBUTION',title:'Larger point estimates concentrate among less experienced workers',ko:'평균 효과 뒤에는 초기 숙련도와 근속기간에 따른 차이가 있다',source:'Online Appendix Table A.VI (1–2)',note:'CI calculated from reported SE. Group differences are not newly tested; N refers to each full model.',nodes:svg([
 text(15,66,'Skill: trailing 3-month index of speed, resolution and NPS',23,C.muted),...forest(hetero.slice(0,5),{x:0,y:0,w:770,title:'A  Skill at deployment',labelW:200,rowH:70,color:C.blue}),
 ...forest(hetero.slice(5),{x:830,y:0,w:770,title:'B  Tenure at deployment',labelW:220,rowH:70,color:C.teal}),
 text(15,572,'N = 12,295 agent-months · tenure FE',25,C.muted),text(845,572,'N = 8,148 agent-months · initial-skill FE',25,C.muted),
 line(0,592,1600,592),text(15,633,'Open circles: intervals crossing zero. Separate skill / tenure interaction specifications; five effects jointly estimated in each.',25,C.muted)
])});
figs.push({id:'robustness',tab:'04  Robustness',eyebrow:'INFERENCE',title:'The positive sign persists; the estimated magnitude varies',ko:'추정법별 방향은 같지만 효과 크기를 하나로 단정할 수 없다',source:'Online Appendix Tables A.V · A.III',note:'Left: reported CIs. Right: normal-approximation CIs from reported clustered SE. A.V TWFE = 0.296; Table II = 0.301.',nodes:svg([
 ...forest(robust,{x:0,y:0,w:1000,title:'A  Alternative DiD estimators',labelW:450,rowH:78,range:[0,.8],ticks:[0,.2,.4,.6,.8],labelFont:25}),
 ...forest(cluster,{x:1060,y:0,w:540,title:'B  SE clustering',labelW:0,rowH:112,range:[.18,.42],ticks:[.2,.3,.4],valueW:75,labelFont:0}),
 ...cluster.flatMap((r,i)=>[text(1070,80+i*112,r.label,26,C.muted),text(1590,145+i*112,'SE '+r.se,23,C.muted,400,'end')]),
 text(1065,540,'β held at +0.301',30,C.ink,700),text(1065,574,'Wider uncertainty ≠ new effect',25,C.muted),
 line(0,580,1600,580),text(10,624,'BJS and dCDH use only five pre-treatment months. Estimators target different comparisons and weights.',25,C.muted)
])});
const mix=(a,b,t)=>'#'+[0,1,2].map(i=>Math.round(parseInt(a.slice(1+i*2,3+i*2),16)*(1-t)+parseInt(b.slice(1+i*2,3+i*2),16)*t).toString(16).padStart(2,'0')).join('');
figs.push({id:'specifications',tab:'05  Model matrix',eyebrow:'SENSITIVITY',title:'Model choice changes the size and precision of each outcome',ko:'모형·가중 대상·관측 수의 차이를 한눈에 비교한다',source:'Tables II–III · Online Appendix A.I · A.II · A.IV',note:'Color is scaled within each column in the improvement direction, never across units. Outline = CI includes zero.',nodes:svg([
 ...metrics.flatMap((m,i)=>[text(428+i*254,40,m.name==='Customer satisfaction'?'Satisfaction':m.name,25,C.ink,700,'middle'),text(428+i*254,80,['resolutions/hour','minutes','chats/hour','percentage points','NPS points'][i],24,C.muted,400,'middle')]),
 ...Object.entries(modelInfo).flatMap(([id,info],j)=>[text(10,166+j*108,info.label==='Pilot-treated comparison'?'Pilot comparison':info.label,26,C.ink,600),...metrics.map((m,i)=>{const e=effects.find(e=>e.model===id&&e.metric===m.id),[lo,hi]=interval(e),cross=lo<=0&&hi>=0;let t=Math.min(.8,Math.abs(e.b)/(Math.max(...effects.filter(e=>e.metric===m.id).map(e=>Math.abs(e.b)))||1)*.8);let fill=e.b*m.dir>=0?mix('#F1F6FA','#7BAECB',t):mix('#F4F3F2','#BBC5CC',t);return g([rect(307+i*254,112+j*108,242,94,fill,cross?C.muted:'none'),text(428+i*254,153+j*108,fmt(e.b,m.id==='rr'||m.id==='nps'?2:3),33,C.ink,700,'middle'),text(428+i*254,188+j*108,cross?'CI crosses 0':'CI excludes 0',23,C.ink,400,'middle')],e.id);})]),
 line(0,566,1600,566),text(10,606,'Pilot comparison lacks the original randomized control identities; team IV requires an exclusion restriction.',25,C.muted),
 text(10,641,'All four satisfaction intervals include zero; this does not establish equivalence.',24,C.muted)
])});
figs.push({id:'translation',tab:'06  Evidence to action',eyebrow:'INTERPRETATION',title:'An adoption decision needs distribution and assumptions beside the mean',ko:'생산성 평균·효과 분배·식별 가정을 함께 제시한다',source:'Tables II–III · Online Appendix A.V–VI · Sections III–IV',note:'Interpretive synthesis: estimates identify effects in this setting, conditional on the identification assumptions.',nodes:svg([
 ...[['01','Average effect','+0.301 resolutions / hour','main-rph'],['02','Who benefits','Skill and tenure heterogeneity','skill-1'],['03','Inference','Estimator and clustering checks','did-sa']].flatMap(([n,a,b,k],i)=>{let x=15+i*538;return [g([text(x,48,n,32,C.teal,700),text(x,119,a,40,C.ink,700),text(x,168,b,28),line(x,205,x+490,205,C.line)],k)];}),
 ...[['What the evidence supports',['Faster handling and more throughput','Larger gains for initially weaker workers','Positive signs across reported DiD checks'],'measure'],['What remains conditional',['Quality equivalence is not established','Subgroup contrasts are not newly tested','Top-skill quality declines are reported'],'limits']].flatMap(([a,ls,k],i)=>{let x=15+i*830;return [g([rect(x,260,760,290,C.pale),text(x+25,309,a,34,C.ink,700),...ls.map((s,j)=>text(x+25,368+j*65,s,28))],k)];}),
 text(15,621,'High-skill quality declines are discussed in Figure III D–E. One-firm estimates do not identify economy-wide welfare.',27,C.muted)
])});
const pele=await import(pathToFileURL(process.argv[2]));
const nativeSource='flowchart LR\n A[Chat logs] --> B[Agent-month]\n B --> C[Staggered AI access]\n C --> D[Within-worker estimate]\n D --> E[Five outcomes]\n E --> F[Heterogeneity]\n E --> G[Robustness]\n F --> H[Bounded interpretation]\n G --> H';
const native=pele.render(nativeSource,{theme:'light',fontFamily:'Pretendard Variable',fontSize:24}).svg;
if(typeof native!=='string')throw Error('Pele SVG result missing');
await fs.writeFile(path.join(out,'method.pele'),nativeSource);await fs.writeFile(path.join(out,'method-native.svg'),native);
const baselineSyntax='xychart-beta\n title "RPH effect by initial skill — point estimates only"\n x-axis ["Q1", "Q2", "Q3", "Q4", "Q5"]\n y-axis "Resolutions/hour" 0 --> 0.8\n bar [0.527, 0.315, 0.302, 0.261, 0.015]';
const baselineSVG=pele.render(baselineSyntax,{theme:'light',fontFamily:'Pretendard Variable',fontSize:24}).svg;
await fs.writeFile(path.join(out,'native-estimates.pele'),baselineSyntax);await fs.writeFile(path.join(out,'native-estimates.svg'),baselineSVG);
for(const f of figs){await fs.writeFile(path.join(out,f.id+'.svg'),xml(f.nodes));await fs.writeFile(path.join(out,f.id+'.ast.json'),JSON.stringify(f.nodes));}
const n=(type,roles,children)=>({type,roles,children});
const deck={schemaVersion:2,title:"Generative AI at Work — methods and results",audience:"International research conference · methods/results segment",purpose:"Explain identification, outcome effects, distribution and sensitivity using the published evidence",designTheme:"datadriven",theme:"light",aspect:"16x9",interaction:{profile:"presentation"},sections:{methods:"METHODS",results:"RESULTS",interpretation:"INTERPRETATION"},slides:figs.map(f=>({
 id:f.id,title:f.title,kind:"diagram",section:f.id==='methods'?'methods':f.id==='translation'?'interpretation':'results',sectionName:f.eyebrow,
 nodes:[n('h1',['headline'],[f.title]),{...f.nodes,roles:[],geometry:{viewbox:'0 0 1600 650',width:'100%'}},
 n('div',['foot'],[n('p',['foot-note'],[f.note]),n('p',['foot-src'],[paper.authors+" (2025) · "+f.source+" · doi:10.1093/qje/qjae044"])])]
}))};
await fs.writeFile(path.join(out,'deck.json'),JSON.stringify(deck,null,2));
const detail=Object.fromEntries([...allEffects.map(e=>e.id),...Object.keys(descriptors)].map(k=>[k,explain(k)]));
await fs.writeFile(path.join(out,'analysis-data.json'),JSON.stringify({paper,detail,figures:figs.map(({nodes,...f})=>f)},null,2));
await fs.writeFile(path.join(out,'figures.json'),JSON.stringify(figs.map(({nodes,...f})=>f),null,2));
const dataBytes=Buffer.byteLength(JSON.stringify(detail)),svgBytes=(await Promise.all(figs.map(f=>fs.stat(path.join(out,f.id+'.svg'))))).reduce((s,f)=>s+f.size,0);
await fs.writeFile(path.join(out,'size-ledger.json'),JSON.stringify({nativeSyntaxBytes:Buffer.byteLength(nativeSource),nativeSVGBytes:Buffer.byteLength(native),scientificSVGBytes:svgBytes,semanticDetailJSONBytes:dataBytes,sharedShellAndFont:"separately measured after packaging",nativeStatisticalCI:false,scientificPlotLayer:"authored SVG; not a Pele-native feature",effects:allEffects.length,figureCount:figs.length,sourceHash:crypto.createHash('sha256').update(await fs.readFile(path.join(root,'data.mjs'))).digest('hex')},null,2));
console.log(JSON.stringify({figures:figs.length,effects:allEffects.length,svgBytes,dataBytes,nativeSyntaxBytes:Buffer.byteLength(nativeSource),out}));
