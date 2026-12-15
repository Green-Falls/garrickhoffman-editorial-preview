(function client(){
 const root=document.querySelector('#print-shop');
 const form=root.querySelector('.s-controls');
 if(form){
 const list=root.querySelector('.s-grid'),result=root.querySelector('.s-count');
 const fields=[...form.querySelectorAll('input,select')];
 const query=new URLSearchParams(location.search);
 for(const field of fields)if(query.has(field.name)){
   const value=query.get(field.name);
   if(!field.options||[...field.options].some(o=>o.value===value))field.value=value;
 }
 const rows=[...list.children].map(card=>({card,original:card.querySelector('small').textContent,options:JSON.parse(card.dataset.options)}));
 const norm=v=>v.toLowerCase().replace(/[’']/g,'').trim();
 const dollars=n=>'$'+(n/100).toFixed(n%100?2:0);
 function filter(){
   const {q,sort,scene,format,size,finish,limit}=Object.fromEntries(new FormData(form));
   const words=norm(q).split(/\s+/);
   const page=new URL(location.href);
   for(const field of fields){
     page.searchParams.delete(field.name);
     if(field.value&&field.value!=='new')page.searchParams.set(field.name,field.value)
   }
   if(page.href!==location.href)history.replaceState(null,'',page);
   let count=0;
   for(const row of rows){
     const {card,options}=row,d=card.dataset;
     const matches=options.filter(([s,c,n])=>(!size||size===s)&&(!finish||finish===c)&&(!limit||n<=100*Number(limit)));
     const prices=matches.map(t=>t[2]),low=Math.min(...prices),high=Math.max(...prices);
     const selected=size||limit||finish;
     row.price=selected?low:Number(d.price);
     const txt=norm(card.querySelector('h3').textContent+' '+d.format+' '+d.scene);
     card.hidden=!words.every(w=>txt.includes(w))||!!(format&&format!==d.format)||!!(scene&&scene!==d.scene)||!!(selected&&!matches.length);
     if(!card.hidden){
       count++;
       card.querySelector('small').textContent=selected?dollars(low)+(low===high?'':' to '+dollars(high)):row.original;
       const link=new URL(card.href);
       link.search='';
       if(size)link.searchParams.set('size',size);
       if(finish)link.searchParams.set('finish',finish);
       if(limit)link.searchParams.set('limit',limit);
       card.href=link.href;
     }
   }
   const ordered=rows.slice().sort((a,b)=>sort==='new'?a.card.dataset.rank-b.card.dataset.rank:sort==='name'?a.card.textContent.localeCompare(b.card.textContent):(sort==='low'?1:-1)*(a.price-b.price));
   for(const [i,row] of ordered.entries())if(list.children[i]!==row.card)list.insertBefore(row.card,list.children[i]);
   result.textContent=count?count+(count===1?' product':' products'):'No matches. Reset filters or try a different search.';
 }
 form.addEventListener('input',filter);
 form.addEventListener('change',filter);
 form.addEventListener('submit',e=>{e.preventDefault();filter()});
 form.querySelector('.clear').addEventListener('click',()=>{form.reset();filter();form.querySelector('input').focus()});
 filter();
 }
 const zoom=root.querySelector('.zoom'),modal=root.querySelector('dialog');
 if(zoom&&modal){
   zoom.addEventListener('click',()=>{
     modal.querySelector('img').src=zoom.querySelector('img').src;
     modal.showModal();
   });
   modal.querySelector('button').addEventListener('click',()=>modal.close());
   modal.addEventListener('click',e=>{if(e.target===modal) modal.close()});
   modal.addEventListener('close',()=>zoom.focus({preventScroll:true}));
 }
 const order=root.querySelector('.s-buy');
 if(order){
   const choices=order.querySelector('select'),qty=order.querySelector('[name=quantity]'),image=root.querySelector('.s-main'),thumbs=[...root.querySelectorAll('.s-thumbs button')];
   function pick(url){
     if(!url)return;
     image.src=url;
     for(const button of thumbs)button.setAttribute('aria-pressed',String(button.dataset.src===url));
   }
   thumbs.forEach(button=>button.addEventListener('click',()=>pick(button.dataset.src)));
   const price=root.querySelector('.s-price'),initial=price.textContent;
   function update(){
     const option=choices?choices.selectedOptions[0]:order.querySelector('[name="add-to-cart"]');
     const n=Number(qty.value);
     price.textContent=option?.dataset.price&&qty.validity.valid&&n>=1?new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'}).format(Number(option.dataset.price)*n/100)+(n>1?' subtotal':''):initial;
   }
   choices?.addEventListener('change',()=>{update();pick(choices.selectedOptions[0]?.dataset.photo)});
 if(choices){
   const prefs=new URLSearchParams(location.search);
   const size=prefs.get('size'),finish=prefs.get('finish'),limit=prefs.get('limit');
   const all=[...choices.options].filter(o=>o.value&&!o.disabled);
   const allowed=all.filter(o=>{
     const labels=o.textContent.split(' · ')[0].split(' / ');
     return (!size||labels.includes(size))&&(!finish||labels.includes(finish))&&(!limit||Number(o.dataset.price)<=100*Number(limit));
   });
   if((size||finish||limit)&&allowed.length===1){
     choices.value=allowed[0].value;
     pick(allowed[0].dataset.photo);
   }
   if(all.length>1&&all.length<=12){
     const grid=document.createElement('div');
     grid.className='quick-size';
     grid.setAttribute('role','group');
     grid.setAttribute('aria-label','Quick options');
     for(const o of all){
       const b=document.createElement('button');
       b.type='button';b.textContent=o.textContent.split(' · ')[0];b.dataset.value=o.value;
       b.setAttribute('aria-label',o.textContent);
       if(/Black|White/.test(b.textContent))b.dataset.swatch=b.textContent.includes('Black')?'black':'white';
       b.addEventListener('click',()=>{choices.value=o.value;choices.dispatchEvent(new Event('change'))});
       grid.append(b);
     }
     const sync=()=>{for(const b of grid.children)b.setAttribute('aria-pressed',String(b.dataset.value===choices.value))};
     sync();choices.addEventListener('change',sync);
     order.prepend(grid);
   }
 }
   qty.addEventListener('input',update);
   update();
 }
})();