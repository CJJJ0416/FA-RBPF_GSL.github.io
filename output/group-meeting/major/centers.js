(() => {
  'use strict';
  const element=document.querySelector('[data-labs]');
  if (!element) return;
  const en=document.documentElement.lang==='en';
  const frame=element.querySelector('.labs-frame');
  const viewport=element.querySelector('.labs-viewport');
  const track=element.querySelector('.labs-track');
  const slides=Array.from(track.children);
  const buttons=Array.from(element.querySelectorAll('[data-page]'));
  const play=element.querySelector('.labs-play');
  const status=element.querySelector('.labs-status');
  const tooltip=element.querySelector('.lab-tooltip');
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  const language=document.querySelector('[data-language-switch]');
  const count=slides.length;
  const requested=Number(new URL(location.href).searchParams.get('centers'));
  const pinned=requested>=1 && requested<=count && Number.isInteger(requested);
  let index=pinned ? requested-1 : 1, stopped=reduced.matches;
  let hovered=false, onScreen=false, dragging=false, timer=0, tipTimer=0;
  let start=null, suppress=false;
  const wrap=n=>(n+count)%count;
  function schedule(){
    clearTimeout(timer);
    if(stopped || !onScreen || document.hidden || hovered || dragging || element.contains(document.activeElement)) return;
    timer=setTimeout(()=>go(index+1,false),6000);
  }
  function playLabel(){
    const label=stopped ? (en?'Start rotation':'开始轮播') : (en?'Pause rotation':'暂停轮播');
    play.setAttribute('aria-label',label);
    play.title=label;
    play.dataset.stopped=String(stopped);
  }
  function hideTip(){ clearTimeout(tipTimer);tooltip.hidden=true; }
  function tip(card,delay){
    hideTip();
    tipTimer=setTimeout(()=>{
      const r=card.getBoundingClientRect(), box=frame.getBoundingClientRect();
      tooltip.textContent=card.dataset.label;
      tooltip.hidden=false;
      tooltip.style.left=Math.max(6, Math.min(box.width-tooltip.offsetWidth-6, r.x-box.x+(r.width-tooltip.offsetWidth)/2))+'px';
      tooltip.style.top=Math.max(5,r.bottom-box.top-tooltip.offsetHeight-28)+'px';
    },delay);
  }
  function go(n,manual,skipMotion=false){
    hideTip();
    index=wrap(n);
    track.classList.toggle('instant',skipMotion);
    track.style.transform='translate3d('+(-100*index)+'%,0,0)';
    slides.forEach((el,i)=>{
      el.inert=i!==index;
      el.setAttribute('aria-hidden',String(i!==index));
      el.querySelectorAll('a').forEach(a=>a.tabIndex=i===index?0:-1);
      if(i===index || i===wrap(index+1)) el.querySelectorAll('img').forEach(img=>img.loading='eager');
    });
    buttons.forEach((b,i)=>b.setAttribute('aria-current',String(i===index)));
    if(manual) status.textContent=buttons[index].getAttribute('aria-label')+' · '+buttons[index].title;
    element.dataset.group=String(index+1);
    schedule();
  }
  // Preserve the current group without changing the user's position in the article.
  language.addEventListener('click',()=>{
    const next=new URL(language.href);
    next.searchParams.set('centers',index+1);
    if (onScreen && location.hash==='#centers') next.hash='centers';
    language.href=next.href;
  });
  element.querySelectorAll('.lab-card').forEach(a=>{
    a.dataset.label=a.title;
    a.removeAttribute('title');
    a.addEventListener('pointerenter',e=>{if(e.pointerType==='mouse')tip(a,475)});
    a.addEventListener('pointerleave',hideTip);
    a.addEventListener('focus',()=>{if(a.matches(':focus-visible'))tip(a,0)});
    a.addEventListener('blur',hideTip);
  });
  function move(delta,card){
    const next=wrap(index+delta);
    if (card) {
      go(next,true);
      slides[next].querySelector('a').focus({preventScroll:true});
    } else {
      go(next,true);
      buttons[next].focus({preventScroll:true});
    }
  }
  buttons.forEach((btn,i)=>btn.addEventListener('click',()=>go(i,true)));
  element.addEventListener('keydown',e=>{
    if(e.key==='Escape'){hideTip();return}
    if(e.altKey||e.metaKey||e.ctrlKey||e.shiftKey||e.target===play) return;
    const delta={ArrowLeft:-1,ArrowRight:1,Home:-index,End:count-1-index}[e.key];
    if(typeof delta!=='number')return;
    e.preventDefault();move(delta,!!e.target.closest('.lab-card'));
  });
  play.addEventListener('click',()=>{
    stopped=!stopped;
    playLabel();
    if(!stopped) {
      play.blur();
      if(hovered)go(index+1,true);
    }
    schedule();
  });
  frame.addEventListener('pointerenter',e=>{if(e.pointerType==='mouse'){hovered=true;schedule()}});
  frame.addEventListener('pointerleave',e=>{if(e.pointerType==='mouse'){hovered=false;hideTip();schedule()}});
  element.addEventListener('focusin',schedule);
  element.addEventListener('focusout',()=>queueMicrotask(schedule));
  document.addEventListener('visibilitychange',schedule);
  reduced.addEventListener('change',()=>{stopped=reduced.matches;playLabel();schedule()});
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(([entry])=>{onScreen=entry.isIntersecting&&entry.intersectionRatio>=.22;schedule()},{threshold:[0,.22]}).observe(element);
  } else onScreen=true;
  viewport.addEventListener('pointerdown',e=>{
    if(e.button!==0||!e.isPrimary)return;
    suppress=false;
    start={id:e.pointerId,x:e.clientX,y:e.clientY,dx:0};
  });
  viewport.addEventListener('pointermove',e=>{
    if (!start || start.id!==e.pointerId)return;
    const dx=e.clientX-start.x,dy=e.clientY-start.y;
    if(!dragging && Math.abs(dy)>Math.abs(dx) && Math.abs(dy)>9){start=null;return}
    if(!dragging && Math.abs(dx)<9)return;
    if(!dragging){
      viewport.setPointerCapture(e.pointerId);
      dragging=true;hideTip();schedule();
      track.classList.add('instant');
    }
    start.dx=dx;
    const shift=(index===0 && dx>0 || index===count-1 && dx<0) ? dx*.16 : dx;
    track.style.transform='translate3d(calc('+(-100*index)+'% + '+shift+'px),0,0)';
  });
  function end(e) {
    // Touch capture transfers from the card to the viewport when dragging starts.
    if (e.type==='lostpointercapture' && e.target!==viewport) return;
    if(!start || start.id!==e.pointerId)return;
    if(dragging) {
      const delta=e.type==='pointerup'&&Math.abs(start.dx)>Math.min(50,viewport.clientWidth*.11) ? -Math.sign(start.dx) : 0;
      dragging=false;suppress=true;setTimeout(()=>suppress=false,350);
      if (element.contains(document.activeElement)) document.activeElement.blur();
      go(index+delta,!!delta);
    }
    start=null;
  }
  for(const event of ['pointerup','pointercancel','lostpointercapture']) viewport.addEventListener(event,end);
  viewport.addEventListener('click',e=>{if(suppress){e.preventDefault();suppress=false}},true);
  element.classList.add('labs-ready');
  element.querySelector('.labs-controls').hidden=false;
  go(index,false,true);playLabel();
})();
