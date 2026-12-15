import {writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const origin='https://www.garrickhoffman.com';
async function request(path) {
  for(let i=0;i<3;i++){
    try {
      const r=await fetch(origin+'/wp-json/wc/store/v1/products?'+path,{signal:AbortSignal.timeout(65000)});
      if(!r.ok) throw Error('Store API '+r.status);
      const items=await r.json();
      const total=Number(r.headers.get('x-wp-total'));
      assert.ok(Array.isArray(items)&&total>0);
      return {items,total};
    } catch(e){if(i===2) throw e; await new Promise(done=>setTimeout(done,2000*(i+1)))}
  }
}
async function collect(type) {
  const read=n=>request((type?'type=variation&':'')+'per_page=100&page='+n);
  const {items,total}=await read(1);
  for(let i=2;i<=Math.ceil(total/100);i+=2){
    const pages=await Promise.all([i,i+1].filter(n=>n<=Math.ceil(total/100)).map(read));
    for(const page of pages) items.push(...page.items);
  }
  assert.equal(new Set(items.map(p=>p.id)).size,total);
  return items;
}
const products=await collect(false);
const variants=new Map((await collect(true)).map(v=>[v.id,v]));
const clean=s=>String(s||'').replace(/<[^>]*>/g,' ').replace(/&amp;/g,'&').replace(/&#0*38;/g,'&').replace(/&#(?:8211|8212);/g,', ').replace(/&quot;/g,'"').replace(/&#0*39;/g,"'").replace(/&times;/g,'×').replace(/&#8217;/g,'’').replace(/&nbsp;/g,' ').replace(/[\u2013\u2014]/g,', ').replace(/\s+/g,' ').trim();
function image(pic){
 if(!pic)return '';
 const u=new URL(pic.src);
 assert.equal(u.origin,origin);
 assert.ok(u.pathname.startsWith('/wp-content/uploads/'));
 return u.href;
}
const paragraphs=s=>String(s||'').split(/<br\s*\/?>|<\/(?:p|li|h[1-6])>|•/i).map(clean).filter(Boolean);
const catalog=products.map(p=>{
 assert.match(p.slug,/^[a-z0-9_-]+$/);
 assert.equal(p.prices.currency_code,'USD');
 assert.equal(p.prices.currency_minor_unit,2);
 const options=p.variations.map(v=>{
   const item=variants.get(v.id);
   if(!item||item.parent!==p.id)return null;
   const values=v.attributes.map(a=>{
     const attr=p.attributes.find(t=>t.name===a.name);
     const term=attr?.terms.find(t=>t.slug===a.value||t.name===a.value);
     return clean(term?.name||a.value);
   });
   return {id:v.id,label:values.join(' / '),price:Number(item.prices.price),available:item.is_in_stock&&item.is_purchasable,photo:image(item.images[0])};
 }).filter(Boolean);
 assert.ok(p.images.length&&options.length===p.variations.length,p.slug);
 const pictures=[...new Set(p.images.map(image))];
 const details=[...new Set([...paragraphs(p.short_description),...paragraphs(p.description)])];
 const orientation=/vertical/i.test(p.name)?'Portrait':/horizontal/i.test(p.name)?'Landscape':'';
 const popularity=p.average_rating&&+p.review_count>0?Number(p.average_rating):null;
 return {id:p.id,slug:p.slug,name:clean(p.name),type:p.type,categories:p.categories.map(c=>c.slug),pictures,thumb:p.images[0]?.thumbnail?image({src:p.images[0].thumbnail}):pictures[0],price:Number(p.prices.price),available:p.is_in_stock&&p.is_purchasable,options,expected:p.variations.length,single:p.sold_individually,details,orientation,popularity,description:details[0]||p.name};
});
console.log('Catalog',catalog.length,'variants',variants.size,'mapped',catalog.reduce((s,p)=>s+p.options.length,0));
console.log('Exceptions',catalog.filter(p=>p.options.length!==p.expected||!p.pictures.length).map(p=>p.slug));
writeFileSync(process.argv[2]||'store.json', JSON.stringify(catalog));
