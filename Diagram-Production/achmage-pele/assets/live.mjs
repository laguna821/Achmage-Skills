// Pele is injected by the caller; compatible with a pinned local ESM.
export function attachLive(root,{mount,source,options={}}){
 root.classList.add('pele-example');
 const host=root.querySelector('[data-live]'),input=root.querySelector('textarea'),status=root.querySelector('[data-live-status]');
 let live=null,disposed=false;const cleanups=[];
 function sync(){if(disposed||!live)return;if(live?.error){status.textContent='현재 입력 오류 · 이전 정상 그림은 참고용입니다: '+live.error.message;status.className='error';}else{status.textContent='현재 입력 렌더 성공';status.className='';}}
 const opts={fontFamily:'Pretendard',fontSize:18,links:false,images:false,zoom:{always:true,labels:{zoomIn:'확대',zoomOut:'축소',reset:'전체맞춤'}},...options,onError(error){status.textContent='현재 입력 오류 · 이전 정상 그림은 참고용입니다: '+error.message;status.className='error';},onRender(){queueMicrotask(sync);}};
 function init(){if(disposed)return;live=mount(host,input?input.value:source,opts);sync();}
 if(input)input.value=source;
 function listen(el,name,f){el?.addEventListener(name,f);cleanups.push(()=>el?.removeEventListener(name,f));}
 listen(root.querySelector('[data-update]'),'click',()=>live?.update(input.value));
 listen(root.querySelector('[data-bad]'),'click',()=>{input.value='flowchart TB\n A[닫히지 않은 입력';live?.update(input.value);});
 listen(root.querySelector('[data-recover]'),'click',()=>{input.value=source;live?.update(source);});
 listen(root.querySelector('[data-toggle]'),'click',()=>{host.hidden=!host.hidden;if(!host.hidden)live?.refresh();});
 listen(root.querySelector('[data-theme]'),'click',()=>root.classList.toggle('pele-night'));
 listen(window,'pagehide',()=>{live?.destroy();live=null;});
 listen(window,'pageshow',e=>{if(e.persisted&&!live)init();});
 init();return{get mounted(){return live;},destroy(){disposed=true;live?.destroy();live=null;for(const f of cleanups)f();}};
}
