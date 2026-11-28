const cards=[...document.querySelectorAll('section.card')],bar=document.querySelector('.track i'),where=document.getElementById('where'),step=document.getElementById('step');
const jumps=[...document.querySelectorAll('.jump button')];let at=Math.min(cards.length-1,Math.max(0,+location.hash.slice(1)||0));
jumps.forEach(j=>{const n=cards.filter(c=>c.dataset.section===j.dataset.section).length;j.querySelector('em').textContent=n});
function show(){cards.forEach((c,i)=>c.classList.toggle('on',i===at));const c=cards[at];where.textContent=c.dataset.section;step.textContent=c.dataset.step||'';
bar.style.width=((at+1)/cards.length*100)+'%';document.getElementById('count').textContent=(at+1)+' / '+cards.length;
jumps.forEach(j=>j.setAttribute('aria-current',j.dataset.section===c.dataset.section));
document.getElementById('prev').disabled=at===0;document.getElementById('next').disabled=at===cards.length-1;history.replaceState(null,'','#'+at);scrollTo(0,0)}
document.getElementById('prev').onclick=()=>{at--;show()};document.getElementById('next').onclick=()=>{at++;show()};
jumps.forEach(j=>j.onclick=()=>{at=cards.findIndex(c=>c.dataset.section===j.dataset.section);show()});
addEventListener('keydown',e=>{if(e.target.tagName==='TEXTAREA')return;if(e.key==='ArrowRight'&&at<cards.length-1){at++;show()}if(e.key==='ArrowLeft'&&at>0){at--;show()}});
document.querySelectorAll('.chips').forEach(group=>group.querySelectorAll('button').forEach(b=>b.onclick=()=>{
group.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',x===b));
group.parentElement.querySelectorAll('.word').forEach(w=>w.classList.toggle('on',w.dataset.i===b.dataset.i))}));
document.querySelectorAll('button.more').forEach(b=>b.onclick=()=>{const next=b.parentElement.querySelector('.reveal:not(.on)');if(next)next.classList.add('on');
if(!b.parentElement.querySelector('.reveal:not(.on)'))b.remove()});
document.querySelectorAll('textarea').forEach(t=>{const key='bnoc:'+location.pathname+':'+t.id;try{t.value=localStorage.getItem(key)||''}catch(e){}
t.oninput=()=>{try{localStorage.setItem(key,t.value)}catch(e){}}});
const shades=['auto','light','dark'],names={auto:'화면 자동',light:'밝은 화면',dark:'어두운 화면'},root=document.documentElement;
function shade(){const now=root.dataset.theme||'auto';document.querySelectorAll('button.shade').forEach(b=>b.textContent=names[now])}
document.querySelectorAll('button.shade').forEach(b=>b.onclick=()=>{const next=shades[(shades.indexOf(root.dataset.theme||'auto')+1)%3];
if(next==='auto')delete root.dataset.theme;else root.dataset.theme=next;try{localStorage.setItem('bnoc:theme',next)}catch(e){}shade()});
shade();show();
