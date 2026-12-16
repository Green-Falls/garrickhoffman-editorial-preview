(()=>{
const $=(s,el=document)=>el.querySelector(s), all=(s,el=document)=>Array.from(el.querySelectorAll(s));
const create=(type,cl,txt)=>{const el=document.createElement(type);el.className=cl;if(txt)el.textContent=txt;if(type==='button')el.type='button';return el};
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
function panel(title,cl){
 const node=create('dialog','folio-panel '+cl);
 node.setAttribute('aria-label',title);
 const bar=create('div','panel-bar'),close=create('button','close-panel','Close');
 close.setAttribute('autofocus','');
 close.addEventListener('click',()=>node.close());
 bar.append(create('h2','',title),close);
 const grid=create('div','panel-grid');
 node.append(bar,grid);document.body.append(node);
 return {node,grid,close};
}
function galleries(){
 const open=$('[data-grid]'), viewer=$('dialog.viewer');
 if(!viewer)return;
 const shot=$('.viewer-stage img',viewer);
 let start,returnToIndex=false;
 shot.addEventListener('touchstart',event=>{
  start=event.touches.length===1 ? event.touches[0]:null;
 },{passive:true});
 shot.addEventListener('touchmove',event=>{if(event.touches.length>1)start=null},{passive:true});
 shot.addEventListener('touchcancel',()=>start=null);
 shot.addEventListener('touchend',event=>{
  if(!start||event.touches.length||window.visualViewport?.scale>1.05)return;
  const dx=event.changedTouches[0].clientX-start.clientX,dy=event.changedTouches[0].clientY-start.clientY;
  start=null;
  if(Math.abs(dx)>50&&Math.abs(dx)>Math.abs(dy)*1.6)$(dx<0?'[data-viewer-next]':'[data-viewer-prev]',viewer).click();
 },{passive:true});
 if(!open)return;
 const photos=all('main img[aria-haspopup="dialog"]');
 if(!photos.length)return;
 const {node,grid}=panel('Photo index','photo-panel');
 const back=create('button','back-index','Index');
 back.hidden=true;back.addEventListener('click',()=>{returnToIndex=true;viewer.close()});
 $('.viewer-stage',viewer).append(back);
 const thumbs=[];
 let last;
 function showIndex(focus){
   if(!grid.children.length)photos.forEach((photo,i)=>{
    const button=create('button','shot-link'),img=new Image();
    img.alt='';img.loading='lazy';img.decoding='async';img.sizes='(max-width:700px) 31vw, 19vw';
    if(photo.srcset)img.srcset=photo.srcset;
    img.src=photo.src;
    button.setAttribute('aria-label','Open photograph '+(i+1)+'. '+photo.alt);
    button.addEventListener('click',()=>{last=i;node.close();photo.click()});
    button.append(img);thumbs.push(button);grid.append(button);
   });
   node.showModal();
   if(focus!==undefined)thumbs[focus]?.focus();
 }
 open.hidden=false;open.addEventListener('click',()=>showIndex());
 back.hidden=false;
 viewer.addEventListener('close',()=>{
    if(returnToIndex){returnToIndex=false;
      const i=photos.findIndex(p=>p.alt===shot.alt);
      requestAnimationFrame(()=>showIndex(i<0?last:i));
    }
 });
}
function inquiry(){
 const form=$('form[data-inquiry]');if(!form)return;
 const message=form.elements.message, choice=$('.guide-choice input',form),kind=$('[data-intent]',form);
 const guideText='Please send me your wedding guide and availability.';
 const toggle=()=>{
  if(choice.checked && !message.value.trim())message.value=guideText;
  if(!choice.checked && message.value===guideText)message.value='';
  message.dispatchEvent(new Event('input',{bubbles:true}));
 };
 choice?.addEventListener('change',toggle);
 all('.guide-request,.project-request,.other-request').forEach(link=>link.addEventListener('click',e=>{
  e.preventDefault();
  const guide=link.classList.contains('guide-request');
  if(kind){kind.value=guide?'A wedding':link.classList.contains('project-request')?'Commercial':'Something else';kind.dispatchEvent(new Event('change'))}
  if(guide&&choice){choice.checked=true;toggle()}
  $('#inquiry').scrollIntoView({block:'start',behavior:reduced.matches?'instant':'smooth'});
  $('#inquiry-title').tabIndex=-1;$('#inquiry-title').focus({preventScroll:true});
 }));
}
function shop(){
 const open=$('.saved-open');if(!open)return;
 const nav=open.closest('.s-nav'),categories=$('div',nav);
 const narrow=matchMedia('(max-width: 900px)');
 const browse=create('button','shop-browse','Browse');
 categories.id='print-categories';
 browse.setAttribute('aria-controls',categories.id);
 nav.prepend(browse);
 const expand=on=>{
   categories.hidden=narrow.matches&&!on;
   browse.hidden=!narrow.matches;
   browse.setAttribute('aria-expanded',String(on));
 };
 expand(false);
 browse.addEventListener('click',()=>expand(categories.hidden));
 narrow.addEventListener('change',()=>expand(false));
 nav.addEventListener('keydown',e=>{if(narrow.matches&&e.key==='Escape'){expand(false);browse.focus()}});
 const key='gh-saved-prints-v1',save=$('.save-print'),url=location.pathname;
 let collection=[];
 const {node,grid}=panel('Saved prints','print-panel');
 const read=()=>{try{const list=JSON.parse(localStorage.getItem(key)||'[]');
 if(Array.isArray(list))collection=list.filter(item=>typeof item?.name==='string'&&typeof item?.url==='string'&&/^\/(?:[a-z0-9.\-]+\/)*product\/[a-z0-9-]+\/$/i.test(item.url))
 }catch{}};
 const note=create('p','save-note','Saved in this browser. Open a print to see its current sizes and prices.');
 grid.before(note);
 function render(){
  open.textContent='Saved ('+collection.length+')';
  if(save){const active=collection.some(p=>p.url===url);save.textContent=active?'Remove from saved':'Save this print';save.setAttribute('aria-pressed',String(active))}
  grid.replaceChildren();
  if(!collection.length)grid.append(create('p','empty','Choose “Save this print” on a product page to keep it here.'));
  collection.forEach((item,i)=>{
    const wrap=create('div','pick'),a=create('a','pick-link'),remove=create('button','remove-print','Remove');
    a.href=item.url;
    if(/^https:\/\/(www\.)?garrickhoffman\.com\//.test(item.image)){
      const img=new Image();img.alt='';img.src=item.image;a.append(img);
    }
    a.append(create('span','',item.name));
    remove.setAttribute('aria-label','Remove '+item.name);
    remove.addEventListener('click',()=>{collection.splice(i,1);sync();(all('.remove-print',grid)[i]||$('.close-panel',node)).focus()});
    wrap.append(a,remove);grid.append(wrap);
  });
 }
 const sync=()=>{try{localStorage.setItem(key,JSON.stringify(collection))}catch{note.textContent='Browser storage is unavailable. This selection is temporary.'}render()};
 read();render();open.hidden=false;
 open.addEventListener('click',()=>{read();render();node.showModal()});
 if(save){
  save.hidden=false;
  save.addEventListener('click',()=>{
   read();const idx=collection.findIndex(p=>p.url===url);
   if(idx>=0)collection.splice(idx,1);
   else collection.push({url,name:$('#print-shop h1').textContent,image:$('#print-shop img')?.src||''});
   sync();
  });
 }
 window.addEventListener('pageshow',()=>{read();render()});
 window.addEventListener('storage',()=>{read();render()});
}
function init(){
 galleries();inquiry();shop();
 const bar=$('.jumpbar');
 if(bar){
  const links=all('a',bar),watch=()=>{
   const active=links.filter(a=>$(a.hash)?.getBoundingClientRect().top<innerHeight*.4).pop();
   links.forEach(a=>{if(a===active)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current')});
  };
  let raf=false;addEventListener('scroll',()=>{if(!raf){raf=true;requestAnimationFrame(()=>{watch();raf=false})}},{passive:true});watch();
 }
 if(!reduced.matches && 'IntersectionObserver' in window){
  const enter=new IntersectionObserver(items=>items.forEach(it=>{
    if(it.isIntersecting){enter.unobserve(it.target);it.target.classList.add('seen')}
  }),{threshold:.05});
  all('.doorway,.voice,.folio-spread,.film header,.night-end,.meet,.side-intro').forEach(el=>enter.observe(el));
 }
}
if(document.readyState==='complete')init();else addEventListener('DOMContentLoaded',init,{once:true});
})();