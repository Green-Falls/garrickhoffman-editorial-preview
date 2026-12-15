(function client(){
 const root=document.querySelector('#print-shop');
 const form=root.querySelector('.s-controls');
 if(form){
   const search=form.querySelector('input'),sort=form.querySelector('select'),list=root.querySelector('.s-grid'),cards=[...list.children],result=root.querySelector('.s-count');
   function filter(){
     const phrase=search.value.trim().toLowerCase();
     const mode=sort.value;
     let count=0;
     const sorted=cards.slice().sort((a,b)=>mode==='new'?a.dataset.rank-b.dataset.rank:mode==='name'?a.textContent.localeCompare(b.textContent):(mode==='low'?1:-1)*(a.dataset.price-b.dataset.price));
     for(const card of sorted){
       card.hidden=!card.textContent.toLowerCase().includes(phrase);
       if(!card.hidden) count++;
       list.append(card);
     }
     result.textContent=count?count+(count===1?' product':' products'):'No matches. Try another name or choose All products.';
   }
   search.addEventListener('input',filter);
   sort.addEventListener('change',filter);
   form.addEventListener('submit',e=>{e.preventDefault();filter()});
   filter();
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
   qty.addEventListener('input',update);
   update();
 }
})();