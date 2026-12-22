import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import zlib from 'node:zlib';
import {fileURLToPath,pathToFileURL} from 'node:url';

const recipeDir=path.dirname(fileURLToPath(import.meta.url));
const requiredArg=name=>{
  const at=process.argv.indexOf(name),value=at<0?null:process.argv[at+1];
  if(!value||value.startsWith('--'))throw Error(`필수 인수 ${name}이 필요합니다. --pele-module, --canvas-module, --font-dir, --out을 모두 지정하세요. 자동 설치와 기본 출력 경로는 없습니다.`);
  return path.resolve(value);
};
const modulePath=requiredArg('--pele-module'),canvasPath=requiredArg('--canvas-module'),fontDir=requiredArg('--font-dir');
const canonical=file=>{
  let existing=file;
  while(!fs.existsSync(existing)){const parent=path.dirname(existing);if(parent===existing)break;existing=parent;}
  return path.resolve(fs.realpathSync(existing),path.relative(existing,file));
};
const out=canonical(requiredArg('--out'));
const within=(target,parent)=>{const relative=path.relative(parent,target);return relative===''||(!relative.startsWith('..'+path.sep)&&relative!=='..'&&!path.isAbsolute(relative));};
if(within(out,canonical(recipeDir))||within(canonical(recipeDir),out))throw Error('출력은 레시피 원본과 분리된 디렉터리를 지정하세요.');
for(let current=out;;current=path.dirname(current)){
  if(fs.existsSync(path.join(current,'SKILL.md')))throw Error('스킬 설치 폴더 아래에는 출력하지 않습니다. 별도의 --out 디렉터리를 지정하세요.');
  if(path.dirname(current)===current)break;
}
for(const file of [modulePath,canvasPath,...[400,700].map(weight=>path.join(fontDir,`Pretendard${weight}.woff2`))])if(!fs.statSync(file).isFile())throw Error('필수 입력 파일이 아닙니다: '+file);
const pkg=JSON.parse(fs.readFileSync(path.resolve(path.dirname(modulePath),'../package.json')));
if(pkg.version!=='1.6.0')throw Error('이 적용의 검증 대상은 Pele 1.6.0입니다.');
const pele=await import(pathToFileURL(modulePath));
const data=JSON.parse(fs.readFileSync(path.join(recipeDir,'evidence.json')));
const e=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const sha=file=>crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const pretty=v=>Number(v).toFixed(2);
let measurer,measurement;
{
  const canvasImport=await import(pathToFileURL(canvasPath));
  const canvas=canvasImport.default||canvasImport;
  for(const weight of [400,700])if(!canvas.GlobalFonts.registerFromPath(path.join(fontDir,`Pretendard${weight}.woff2`),'ExplorerPretendard'))throw Error('로컬 Pretendard 등록 실패');
  const context=canvas.createCanvas(10,10).getContext('2d');
  measurer={width(text,size,style){context.font=`${style&2?'italic ':''}${style&1?700:400} ${size}px ExplorerPretendard`;return context.measureText(text).width;}};
  measurement='@napi-rs/canvas와 로컬 Pretendard 400/700 글리프 폭 실측 · 브라우저 경계는 별도 미검증';
}
for(const dir of ['','assets','svg','validation'])fs.mkdirSync(path.join(out,dir),{recursive:true});
for(const file of ['evidence.json','rationale-validation.md','assets/evidence-explorer.css','assets/evidence-explorer.js','validation/experiment-log.md'])fs.copyFileSync(path.join(recipeDir,file),path.join(out,file));
for(const weight of [400,700])fs.copyFileSync(path.join(fontDir,`Pretendard${weight}.woff2`),path.join(out,'assets',`Pretendard${weight}.woff2`));
const sourceWide=fs.readFileSync(path.join(recipeDir,'claim-wide.pele'),'utf8').trimEnd();
const sourceNarrow=fs.readFileSync(path.join(recipeDir,'claim-narrow.pele'),'utf8').trimEnd();
fs.writeFileSync(path.join(out,'claim-wide.pele'),sourceWide+'\n');
fs.writeFileSync(path.join(out,'claim-narrow.pele'),sourceNarrow+'\n');
const options={fontFamily:'ExplorerPretendard',fontSize:18,autoDirection:false,links:false,images:false,measurer};
function render(src,id,width){
  const model=pele.parse(src,{limit:1000,maxEdges:5});
  const result=pele.render(model,{...options,maxWidth:width,idPrefix:id+'-'});
  return result.svg.replace(/<svg\b([^>]*)>/,(_match,attrs)=>{
    const colors=";--pele-font:ExplorerPretendard,'Malgun Gothic',sans-serif;--pele-bg:#fff;--pele-fg:#15334e;--pele-surface:#edf5f6;--pele-line:#3d6479;--pele-border:#73959f";
    attrs=attrs.replace(/\srole="[^"]*"/g,'').replace(/\saria-labelledby="[^"]*"/g,'').replace(/style="([^"]*)"/,(_m,style)=>`style="${style}${colors}"`);
    return `<svg${attrs} role="img" aria-labelledby="${id}-title ${id}-desc"><title id="${id}-title">참여와 신뢰의 방향 없는 연관</title><desc id="${id}-desc">참여와 신뢰를 화살촉 없는 선으로 잇는다. 양의 연관이 보고되었지만 방향은 미정이다. 수치와 방법은 그림 뒤의 텍스트에 있다. 합성 시연 자료다.</desc>`;
  });
}
const wide=render(sourceWide,'claim-wide',620),narrow=render(sourceNarrow,'claim-narrow',280);
for(const [name,svg] of [['claim-wide',wide],['claim-narrow',narrow]])fs.writeFileSync(path.join(out,'svg',name+'.svg'),svg);
const inline=(svg,instance,kind)=>svg.replaceAll('claim-'+kind+'-',instance+'-'+kind+'-').replace(/(<svg\b[^>]*\bclass=")([^"]*)"/,`$1$2 relation-graphic relation-${kind}"`);

function studyMethod(s,prefix){return `<section id="${prefix}-methods-${s.id}" data-method-id="${s.id}" class="method-section"><h3>${s.label} · 방법과 한계</h3><p class="evidence-type">합성 시연 자료 · ${s.design} · n=${s.n}</p><dl><dt>설계·표본·추정치</dt><dd>${e(s.method)}</dd><dt>보정 조건</dt><dd>${e(s.adjustment)}</dd><dt>해석의 범위</dt><dd>${e(s.limit)}</dd><dt>제공되지 않은 정보</dt><dd>${e(s.unknown)}</dd><dt>근거 위치</dt><dd>evidence.json → studies → ${s.id}. 독립 적용 요청의 합성 입력이며 실제 논문·표·쪽 번호는 없다.</dd></dl><a class="return-link" href="#${prefix}-${s.id}">${s.label}를 읽던 곳으로 돌아가기</a></section>`;}
function interviewMethod(prefix){const i=data.interview;return `<section id="${prefix}-methods-${i.id}" data-method-id="${i.id}" class="method-section"><h3>인터뷰 · 주제와 맥락</h3><p class="evidence-type">합성 시연 자료 · 정성 근거 · 인터뷰 12명</p><blockquote><p lang="en">${e(i.quote)}</p><p>번역: “${e(i.translation)}”</p></blockquote><dl><dt>주제의 성격</dt><dd>${e(i.method)}</dd><dt>해석의 범위</dt><dd>${e(i.limit)}</dd><dt>제공되지 않은 정보</dt><dd>참여자 선정, 질문, 분석·코딩 절차, 맥락과 반례가 제공되지 않았다. 12명을 이 주제에 모두 동의한 인원으로 표시하지 않는다.</dd><dt>근거 위치</dt><dd>evidence.json → interview. 독립 적용 요청의 합성 입력이며 실제 인터뷰 원문은 없다.</dd></dl><a class="return-link" href="#${prefix}-${i.id}">인터뷰를 읽던 곳으로 돌아가기</a></section>`;}
function component(prefix){return `<section class="evidence-explorer" data-evidence-explorer aria-labelledby="${prefix}-claim"><header><span class="synthetic">합성 시연 자료 · 실제 연구 결과 아님</span><h2 id="${prefix}-claim">${e(data.claim)}</h2><p class="lead">두 횡단면 설문은 양의 연관을 보고한다. 참여가 신뢰를 높이는지, 신뢰가 참여를 이끄는지, 다른 조건의 영향인지는 이 자료로 정할 수 없다.</p></header><figure>${inline(wide,prefix,'wide')}${inline(narrow,prefix,'narrow')}<figcaption>선은 방향 없는 연관이다. 인과 경로나 시간 순서를 뜻하지 않는다.</figcaption></figure><div class="study-grid">${data.studies.map(s=>`<article class="study" id="${prefix}-${s.id}" data-study-id="${s.id}"><p class="evidence-type">정량 근거 / ${e(s.design)}</p><h3>${s.label} <span style="font-weight:400">· n=${s.n}</span></h3><p>${e(s.metricLabel)} · ${e(s.adjustment)}</p><p class="metric">${s.metric} = ${pretty(s.estimate)}</p><p class="ci">95% 신뢰구간 [${pretty(s.ci[0])}, ${pretty(s.ci[1])}]</p><a class="method-link" data-evidence="${s.id}" href="#${prefix}-methods-${s.id}">${s.label} 방법·한계 열기</a></article>`).join('')}</div><section class="interview" id="${prefix}-${data.interview.id}"><p class="evidence-type">정성 근거 / 인터뷰 12명</p><h3>이미 신뢰하기 때문에 참여한다는 주제</h3><blockquote><p lang="en">${e(data.interview.quote)}</p><p>번역: “${e(data.interview.translation)}”</p></blockquote><p>${e(data.interview.limit)}</p><a class="method-link" data-evidence="${data.interview.id}" href="#${prefix}-methods-${data.interview.id}">인터뷰 주제·맥락 열기</a></section><aside class="interpretation" aria-label="수치를 읽는 조건"><p><strong>보정된 β와 미보정 r은 같은 추정량이 아니다.</strong> 크기 순위, 통합 효과나 총 표본수를 만들지 않았다. 인터뷰의 12명도 설문 표본과 합치지 않는다.</p></aside><details class="methods" open><summary>모든 방법·한계 펼쳐 읽기</summary>${data.studies.map(s=>studyMethod(s,prefix)).join('')}${interviewMethod(prefix)}</details><footer><p class="source-note">근거: ${e(data.source)} 원자료와 보고된 95% 신뢰구간을 그대로 표시했으며 재분석·추가 계산은 하지 않았다.</p><ul class="static-links"><li><a href="note.md">정적 Markdown 원문</a></li><li><a href="claim-wide.pele">Pele 원문</a></li><li><a href="evidence.json">합성 데이터</a></li></ul></footer><dialog aria-labelledby="${prefix}-dialog-title"><div class="dialog-top"><p>방법·한계 · 닫으면 읽던 곳으로 복귀</p><button type="button" data-close autofocus>닫고 돌아가기</button></div><div class="dialog-body" data-dialog-body></div></dialog></section>`;}
const head=title=>`<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${title}</title><link rel="stylesheet" href="assets/evidence-explorer.css"></head>`;
const end='<script src="assets/evidence-explorer.js"></script></body></html>';
fs.writeFileSync(path.join(out,'index.html'),head('참여와 신뢰 · 근거 탐색기')+`<body class="demo-page"><main class="note-shell"><header><p class="eyebrow">연구 노트 / 근거를 읽는 연습</p><h1>함께 움직인다는 사실에서<br>방향을 묻는 단계로</h1><p>아래 탐색기는 하나의 주장에 연결된 정량·정성 근거를 구분한다. 각 방법과 한계를 열어 읽고, 같은 자리로 돌아와 결론을 다시 검토할 수 있다.</p></header>${component('desktop')}<section class="note-tail"><h2>노트의 다음 질문</h2><p>방향을 판단하려면 시간 순서를 확인할 수 있는 설계와 다른 설명을 검토할 자료가 더 필요하다. 여기의 자료는 사용법을 보여 주기 위한 합성 예제다.</p><p><a href="sidebar.html">360px 사이드바용 문서</a> · <a href="embed-host.html">실제 360px 슬롯에서 보기</a> · <a href="rationale-validation.md">제작 근거와 검증 상태</a></p></section></main>`+end);
fs.writeFileSync(path.join(out,'sidebar.html'),head('참여와 신뢰 · 사이드바 근거 탐색기')+`<body class="demo-page" style="background:white"><main class="sidebar-host">${component('sidebar')}</main>`+end);
fs.writeFileSync(path.join(out,'embed-host.html'),head('360px 삽입 슬롯 시연')+`<body class="demo-page"><main style="max-width:1180px;margin:30px auto;padding:20px;display:flex;gap:30px;align-items:flex-start;flex-wrap:wrap"><article style="flex:1 1 360px;min-width:0"><h1>노트 본문 옆의 근거</h1><p>오른쪽 iframe의 실제 폭은 360px이다. 내부 문서는 좁은 컨테이너를 기준으로 도식과 연구 목록을 세로 배치한다.</p><p>작은 화면에서는 iframe이 문서 폭 안으로 줄어든다. 높이와 부모의 스크롤 정책은 실제 프론트엔드가 결정한다.</p><p><a href="index.html">데스크톱 탐색기로 돌아가기</a></p></article><iframe src="sidebar.html" title="합성 자료: 참여와 신뢰의 근거 탐색기" style="width:360px;max-width:100%;height:820px;border:1px solid #c8d5df;background:white"></iframe></main></body></html>`);

const md=`# 참여와 신뢰: 방향은 아직 미정\n\n> **합성 시연 자료입니다. 실제 연구 결과가 아닙니다.**\n\n**주장:** ${data.claim}\n\n두 횡단면 설문은 양의 연관을 보고한다. 같은 시점의 연관만으로 시간 순서나 인과 방향을 정할 수 없다.\n\n![참여와 신뢰를 화살촉 없는 선으로 이은 방향 없는 연관. 수치와 방법은 아래 표와 본문에 있다.](svg/claim-wide.svg)\n\n그림이 표시되지 않아도 핵심은 같다: **참여 — 양의 연관·방향 미정 — 신뢰**.\n\n## 정량 근거\n\n|근거|설계·표본|보고된 추정치|보고된 95% 신뢰구간|조건·방법|\n|---|---|---|---|---|\n${data.studies.map(s=>`|${s.label}|${s.design}, n=${s.n}|${s.metric}=${pretty(s.estimate)}|[${pretty(s.ci[0])}, ${pretty(s.ci[1])}]|${s.adjustment} · [방법·한계](#${s.id}-methods)|`).join('\n')}\n\n보정된 표준화 연관 계수 β와 미보정 상관계수 r은 같은 추정량이 아니다. 통합 효과·크기 순위·총 표본수를 계산하지 않았다. 신뢰구간도 새로 추정하지 않았다.\n\n<a id="interview"></a>\n## 정성 근거: 12명 인터뷰의 주제\n\n> ${data.interview.quote}\n>\n> 번역: “${data.interview.translation}”\n\n${data.interview.method} ${data.interview.limit}\n\n[인터뷰 맥락·한계](#interview-methods)\n\n${data.studies.map(s=>`<a id="${s.id}-methods"></a>\n## ${s.label}의 방법·한계\n\n${s.method}\n\n- 보정: ${s.adjustment}\n- 해석의 범위: ${s.limit}\n- 미제공: ${s.unknown}\n- 근거 위치: evidence.json → studies → ${s.id}. 요청에 제공된 합성 자료로, 실제 논문·표·쪽 번호는 없다.\n\n[정량 근거 표로 돌아가기](#정량-근거)`).join('\n\n')}\n\n<a id="interview-methods"></a>\n## 인터뷰의 맥락·한계\n\n${data.interview.method}\n\n${data.interview.limit} 참여자 선정·질문·분석과 코딩 절차·반례는 미제공이다. 12명을 이 주제의 동의 인원으로 읽거나 설문 표본과 합치지 않는다.\n\n[인터뷰로 돌아가기](#interview)\n\n## Pele 원문\n\n이 문법은 관계의 배치만 생성한다. 실제 Markdown/Obsidian 호스트의 Pele 지원 여부는 미검증이다. 위 SVG와 본문은 코드 블록 렌더러 없이도 사용할 수 있다. 상세 대화상자와 초점·스크롤 복귀는 HTML 호스트 기능이다.\n\n\`\`\`mermaid\n${sourceWide}\n\`\`\`\n\n좁은 컨테이너용 원문은 [claim-narrow.pele](claim-narrow.pele)이며 TB 방향의 **배치**다. 인과 방향을 뜻하지 않는다.\n\n근거: ${data.source}\n`;
fs.writeFileSync(path.join(out,'note.md'),md);
const manifest={application:'independent-application-20261020',skillVersion:'0.8.0 review-draft',peleVersion:pkg.version,peleModulePath:modulePath,peleModuleSha256:sha(modulePath),measurement,fontFiles:[400,700].map(weight=>({file:`assets/Pretendard${weight}.woff2`,sha256:sha(path.join(out,'assets',`Pretendard${weight}.woff2`))})),options:{...options,measurer:measurement},diagrams:[{file:'svg/claim-wide.svg',source:'claim-wide.pele',maxWidth:620},{file:'svg/claim-narrow.svg',source:'claim-narrow.pele',maxWidth:280}],contribution:{pele:'화살촉 없는 연관 관계의 LR/TB 정적 SVG 배치',host:'컨테이너별 표시, 연구·정성 근거 목록, 방법 대화상자, 초점·스크롤 복귀',separateSVG:'없음'},verification:{parsing:'실행',svgGeneration:'실행',browser:'미검증',actualMarkdownHost:'미검증',physicalMobile:'미검증',screenReader:'미검증'}};
fs.writeFileSync(path.join(out,'manifest.json'),JSON.stringify(manifest,null,2));
const roles=[['evidence.json','설명·합성 데이터'],['claim-wide.pele','Pele 원문'],['claim-narrow.pele','Pele 원문'],['svg/claim-wide.svg','정적 SVG'],['svg/claim-narrow.svg','정적 SVG'],['assets/evidence-explorer.js','공유 호스트 동작'],['assets/evidence-explorer.css','공유 스타일'],['assets/Pretendard400.woff2','로컬 제공 서체'],['assets/Pretendard700.woff2','로컬 제공 서체'],['index.html','데스크톱 셸·인라인 SVG·설명 포함'],['sidebar.html','사이드바 셸·인라인 SVG·설명 포함'],['note.md','정적 Markdown 대안']];
fs.writeFileSync(path.join(out,'metrics.json'),JSON.stringify({method:'UTF-8/file bytes 및 각 파일 gzip level 9',files:roles.map(([file,role])=>{const b=fs.readFileSync(path.join(out,file));return{file,role,raw:b.length,gzip9:zlib.gzipSync(b,{level:9}).length};}),note:'HTML은 인라인 SVG와 설명을 포함하므로 별도 SVG·데이터와 중복 합산하지 않는다. 개별 gzip 값의 합을 전송량으로 주장하지 않는다. Pele 런타임은 전달하지 않는다.'},null,2));
console.log(JSON.stringify({out,pele:pkg.version,measurement,svg:2,pages:3,networkRequired:false}));
