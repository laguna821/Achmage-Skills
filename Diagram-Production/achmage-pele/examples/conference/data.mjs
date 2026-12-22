// Transcribed from the 2025 QJE version; no synthetic observations.
export const paper={title:"Generative AI at Work",authors:"Brynjolfsson · Li · Raymond",year:2025,journal:"The Quarterly Journal of Economics 140(2), 889–942",doi:"https://doi.org/10.1093/qje/qjae044",appendix:"https://academic.oup.com/qje/article/140/2/889/7990658#supplementary-data",version:"Published 4 February 2025"};
export const metrics=[
{id:"rph",name:"Resolutions / hour",ko:"시간당 해결 건수",unit:"건/시간",dir:1,base:1.97,range:[-.1,.85],ticks:[0,.2,.4,.6,.8],explain:"성공적으로 해결한 문의 수를 작업시간으로 나눈 생산성 지표. 여러 채팅을 동시에 처리하는 효과와 해결 성공을 함께 반영한다.",limit:"15%는 논문의 도입 전 기준 약 1.97건에 대한 상대 변화다. Table II의 전체 회귀표본 DV mean 2.176으로 나눈 값과 구분한다."},
{id:"aht",name:"Average handle time",ko:"평균 처리시간",unit:"분",dir:-1,base:43,range:[-7,1],ticks:[-6,-4,-2,0],explain:"개별 채팅 한 건에 걸린 평균 시간. 음의 계수는 처리시간 감소를 뜻하며 이 지표에서만 감소가 효율 향상 방향이다.",limit:"동시에 처리하는 채팅 수를 직접 측정하지 않는다. 처리시간만으로 총생산성이나 서비스 품질을 판단할 수 없다."},
{id:"cph",name:"Chats / hour",ko:"시간당 처리 건수",unit:"건/시간",dir:1,base:2.4,range:[-.1,.65],ticks:[0,.2,.4,.6],explain:"시간당 다룬 전체 채팅 수. 성공 해결 여부와 무관한 처리량이며 동시 채팅을 포함한다.",limit:"해결되지 않은 채팅도 포함하므로 Resolutions/hour와 같은 성과 지표로 취급하지 않는다."},
{id:"rr",name:"Resolution rate",ko:"해결률",unit:"%p",dir:1,base:82,range:[-4,12],ticks:[-4,0,4,8,12],explain:"문의가 성공적으로 해결된 비율. 원표 계수는 0–1 비율 단위이며 이 화면은 계수와 표준오차 모두 ×100하여 퍼센트포인트로 표시한다.",limit:"95% 구간이 0을 포함하면 효과 없음이나 동등성을 입증한 것이 아니다. 비열등성 마진을 사전에 정의한 검정이 아니다."},
{id:"nps",name:"Customer satisfaction",ko:"고객 만족도",unit:"NPS 점수",dir:1,base:80,range:[-5,2],ticks:[-4,-2,0,2],explain:"고객 설문에서 추천 고객 비율과 비추천 고객 비율의 차이를 이용하는 Net Promoter Score. 일부 채팅에서 측정되는 설문 결과다.",limit:"전체 채팅 모두의 만족도를 관측한 것은 아니다. 표본과 결과 결측이 다른 지표와 달라 계수 크기를 직접 합산할 수 없다."}
];
const rows=(model,values,ses,ns,source)=>metrics.map((m,i)=>({id:model+"-"+m.id,model,metric:m.id,b:values[i]*(m.id==="rr"?100:1),se:ses[i]*(m.id==="rr"?100:1),n:ns[i],source,ciKind:"normal approximation"}));
export const effects=[
...rows("main",[.301,-3.746,.365,.0132,-.119],[.0329,.369,.0345,.00882,.524],[12295,21839,21839,12295,12541],"Table II (3); Table III (1–4)"),
...rows("weighted",[.252,-3.1,.295,.00325,-.119],[.0318,.315,.0263,.00725,.524],[12295,21839,21839,12295,12541],"Online Appendix Table A.IV"),
...rows("teamiv",[.550,-3.622,.412,.0740,-.518],[.0943,1.444,.0791,.0184,.946],[12295,21839,21839,12295,12541],"Online Appendix Table A.II (2–6)"),
...rows("pilot",[.202,-3.713,.105,.0169,-1.393],[.085,1.045,.0718,.0246,1.529],[6998,15100,15100,6998,7176],"Online Appendix Table A.I")
];
export const modelInfo={
main:{label:"Preferred TWFE",ko:"주모형",method:"개인·연월·근속 고정효과를 포함한 차분의 차분 추정. 상담원 단위로 표준오차를 군집화한다.",caveat:"단계적 도입은 전체 표본에서 무작위 배정이 아니다. 시간에 따라 변하는 미관측 교란, 처치효과 이질성, 표본 선택에 대한 가정이 필요하다."},
weighted:{label:"Chat-weighted",ko:"채팅 수 가중",method:"상담원-월별 채팅 수를 가중치로 사용한 차분의 차분 추정. 개인·연월·근속 고정효과와 상담원 군집 표준오차.",caveat:"주모형과 같은 가중 대상이 아니다. 채팅량이 많은 상담원-월에 더 큰 비중을 주므로 차이를 순수한 추정오차로 보지 않는다."},
teamiv:{label:"Team adoption IV",ko:"팀 도입일 도구변수",method:"팀에서 가장 이른 도입일로 개인 도입일을 도구화한 2SLS. 1단계 계수 0.311, SE 0.0163, F=365.7.",caveat:"도구의 배제 제약과 독립성은 높은 1단계 F값만으로 보장되지 않는다. 팀 정보가 없는 상담원은 하나의 missing 팀으로 묶인다."},
pilot:{label:"Pilot-treated comparison",ko:"파일럿 처치자 비교",method:"사전 파일럿에서 AI를 받은 상담원 22명과 이용 가능한 미처치 관측을 비교. 개인·연월·근속 고정효과.",caveat:"원래 무작위 실험의 특정 대조군 약 25명 정보가 없어 나머지 미처치 상담원과 비교했다. 온전한 무작위 실험 재분석으로 부르면 안 된다."}
};
export const hetero=[
...[[.527,.049],[.315,.056],[.302,.043],[.261,.055],[.015,.065]].map(([b,se],i)=>({id:"skill-"+(i+1),group:"skill",label:["Q1 · Lowest","Q2","Q3","Q4","Q5 · Highest"][i],b,se,n:12295,source:"Online Appendix Table A.VI (1)",metric:"rph"})),
...[[.707,.067],[.388,.042],[.361,.067],[.337,.054],[.028,.059]].map(([b,se],i)=>({id:"tenure-"+(i+1),group:"tenure",label:["< 1 month","1–2 months","3–6 months","7–12 months","> 12 months"][i],b,se,n:8148,source:"Online Appendix Table A.VI (2)",metric:"rph"}))
];
export const robust=[
{id:"did-twfe",label:"TWFE–OLS",b:.296,se:.032,lo:.233,hi:.360},
{id:"did-bjs",label:"Borusyak–Jaravel–Spiess",b:.576,se:.070,lo:.438,hi:.714},
{id:"did-cs",label:"Callaway–Sant’Anna",b:.489,se:.059,lo:.374,hi:.605},
{id:"did-dcdh",label:"de Chaisemartin–D’Haultfœuille",b:.219,se:.042,lo:.137,hi:.302},
{id:"did-sa",label:"Sun–Abraham",b:.521,se:.094,lo:.337,hi:.705}
].map(d=>({...d,metric:"rph",source:"Online Appendix Table A.V",ciKind:"reported 95% CI"}));
export const cluster=[
{id:"cl-agent",label:"Agent",b:.301,se:.0329},
{id:"cl-team",label:"Company / team",b:.301,se:.0455},
{id:"cl-location",label:"Location",b:.301,se:.0498}
].map(d=>({...d,n:12295,metric:"rph",source:"Online Appendix Table A.III",ciKind:"normal approximation"}));
export const specs=[
{id:"spec-location",label:"Time + location FE",b:.469,se:.0325,n:13192},
{id:"spec-agent",label:"+ Agent FE",b:.371,se:.0318,n:12295},
{id:"spec-tenure",label:"+ Tenure FE",b:.301,se:.0329,n:12295}
].map(d=>({...d,metric:"rph",source:"Table II (1–3)",ciKind:"normal approximation"}));
export const interval=d=>[d.lo??d.b-1.96*d.se,d.hi??d.b+1.96*d.se];
export const descriptors={
sample:{label:"관측 단위와 표본",value:"5,172 agents · 3,006,395 chats",source:"Table I; Section IV.B",meaning:"전체 상담원 5,172명·채팅 3,006,395건이다. AI 이용 이후 구간은 1,636명·1,180,446건이다. 표의 pre/post 인원은 서로 배타적인 집단이 아니며 더해서 총인원을 만들지 않는다.",method:"추정 자료는 상담원-월 단위다. 각 결과변수의 관측 수가 다르고, 전체 상담원 수와 회귀 N은 같은 분모가 아니다.",caveat:"기업 한 곳의 고객지원 환경이다. 특정 기관의 자체 연구나 사용자의 논문인 것처럼 표시하지 않는다."},
rollout:{label:"단계적 도입의 식별 논리",value:"Individual adoption · staggered timing",source:"Section IV.A–C; Equation (1)",meaning:"AI 사용 전후 변화와 아직 사용하지 않는 상담원의 변화를 비교한다. 교육 일정·예산·좌석 교체로 도입 시점이 나뉘었다.",method:"개인·연월·근속 고정효과로 수준 차이와 공통 시간 충격을 통제한다. 사건연구와 대안 DiD를 확인하는 이유는 처치 시점과 효과 이질성 때문이다.",caveat:"전체 자료가 무작위 실험이라고 말할 수 없다. 일정 제약이 있다는 설명과 외생성의 완전한 증명은 다르다."},
measure:{label:"측정의 경계",value:"Throughput ≠ quality",source:"Section III.B; Table III",meaning:"시간당 해결 건수는 핵심 생산성, 처리시간과 전체 채팅량은 처리 효율, 해결률과 NPS는 품질 측면이다. 서로 다른 단위의 효과를 한 축의 크기로 비교하거나 합산하지 않는다.",method:"해결률은 비율을 %p로 변환한다. NPS는 설문 표본으로 측정한다. 각 지표는 결과변수별 회귀 N을 유지한다.",caveat:"비유의한 품질 계수는 품질 동등성이나 안전성을 입증하지 않는다."},
scope:{label:"외적 타당성과 해석의 한계",value:"One firm · one work setting",source:"Sections III–IV; conclusion",meaning:"기술지원 상담이라는 구체적 업무에서 추정한 결과다. 생산성 향상이 모든 산업, 모든 AI 도구, 모든 숙련도에 그대로 적용된다고 일반화하지 않는다.",method:"본문·부록의 관측자료와 보고된 회귀계수를 재시각화했다. 비공개 원시자료를 재분석한 결과가 아니며, 원그림을 눈대중으로 숫자화하지 않았다.",caveat:"평균 효과를 개인에게 보장하지 않는다. 임금·총고용·장기 후생에 관한 효과로 바꾸지 않는다."},
limits:{label:"평균 뒤에 남는 질문",value:"Benefit · distribution · assumptions",source:"Tables II–III; Appendix A.V–VI",meaning:"평균 생산성 향상과 효과 분배는 별개의 판단이다. 낮은 초기 숙련도·짧은 근속에서 더 큰 점추정치가 관찰되지만 두 집단 계수 차이의 정식 검정 결과를 새로 만들지 않았다.",method:"표에 없는 집단별 인원, 공분산, 사건연구 좌표는 추정·보간하지 않는다. 표준오차에서 계산한 CI와 논문에 직접 보고된 CI를 구분한다.",caveat:"복잡한 인포그래픽은 근거가 없는 연결이나 유의성 별을 추가할 권한을 주지 않는다."}
};
export const allEffects=[...effects,...hetero,...robust,...cluster,...specs];
export function explain(d){
 if(descriptors[d])return descriptors[d];
 const x=allEffects.find(e=>e.id===d);if(!x)throw Error("unknown key "+d);
 const m=metrics.find(m=>m.id===x.metric),[lo,hi]=interval(x),cross=lo<=0&&hi>=0,group=x.group;
 let meaning=m.explain,method=modelInfo[x.model]?.method||"",caveat=m.limit;
 if(group){meaning=group==="skill"?"초기 숙련도 분위별 생산성 효과다. 순위는 처리속도·해결률·만족도를 결합하고 이전 3개월 평균으로 구성한다.":"AI 도입 시 근속기간별 생산성 효과다. 같은 근속에 따른 자연 학습과 AI 효과를 분리하려는 명세다.";method=group==="skill"?"개인·연월·근속 고정효과. 표의 N=12,295는 모형 전체 관측 수이며 각 분위별 N이 아니다.":"개인·연월·도입 시 숙련도 고정효과. 표의 N=8,148은 모형 전체 관측 수이며 각 근속집단 N이 아니다.";caveat="신뢰구간은 보고된 군집 표준오차 ×1.96으로 새로 계산한 정규근사다. 집단 차이의 유의성을 CI 겹침만으로 판단하지 않는다. 개별 집단의 원자료와 공분산은 제공되지 않았다.";}
 if(x.id.startsWith("did-")){meaning="단계적 도입에서 처치효과 이질성에 대응하는 추정법을 비교한다. 모두 양수이지만 효과의 크기는 같지 않다.";method="A.V에 보고된 계수·표준오차·95% CI를 그대로 사용했다. 표의 TWFE 0.296은 본문 Table II의 0.301과 다른 보고값이므로 하나로 덮어쓰지 않는다.";caveat="각 추정법은 가중 대상·비교집단·가정이 다를 수 있다. BJS와 dCDH는 사전 기간이 5개월로 제한된다. 최소·최대 점추정치 차이는 효과의 민감성이며 평균내서 새로운 효과를 만들지 않는다.";}
 if(x.id.startsWith("cl-")){meaning="점추정치는 고정하고 표준오차 군집 단위를 바꾼 비교다. 같은 0.301이라도 불확실성 폭은 달라진다.";method="Appendix A.III의 개인/회사-팀/지역 군집 SE를 이용해 동일한 95% 정규근사 구간을 계산했다.";caveat="모두 양수 구간이라고 모든 교란이 해소되는 것은 아니다. 군집 개수와 소표본 보정에 관한 추가 분석을 새로 수행하지 않았다.";}
 if(x.id.startsWith("spec-")){meaning="같은 생산성 지표에 통제를 추가할 때 계수가 어떻게 변하는지 비교한다. 앞 모형과 표본 N도 달라지므로 감소 전부를 통제변수 하나의 기여로 분해할 수 없다.";method="Table II의 3개 명세를 별도 ID로 유지. 최종 모형은 개인·연월·근속 고정효과를 포함하며 SE는 개인 군집.";caveat="계수 감소를 기계적인 매개효과나 설명력 기여도로 해석하지 않는다. 대조군과 가정의 타당성은 별도 문제다.";}
 const n=x.n?x.n.toLocaleString()+" agent-month observations":"이 표에 관측 N 미기재";
 return {label:(modelInfo[x.model]?.label||x.label)+" · "+m.ko,value:(x.b>=0?"+":"")+x.b.toFixed(m.id==="rr"||m.id==="nps"?2:3)+" "+m.unit,source:x.source,meaning,method,caveat:[modelInfo[x.model]?.caveat,caveat].filter(Boolean).join(" "),estimate:x.b,se:x.se,lo,hi,n,ci:x.ciKind==="reported 95% CI"?"논문 직접 보고 95% CI":"저자 보고 SE에서 β ± 1.96×SE로 계산한 pointwise 95% 정규근사 CI",verdict:cross?"95% 구간이 0을 포함 · 효과 없음/동등성의 증거는 아님":"95% 구간이 0을 포함하지 않음 · 식별 가정은 별도",unit:m.unit};
}

