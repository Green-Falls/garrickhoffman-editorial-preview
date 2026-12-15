import {readFileSync,writeFileSync,mkdirSync,readdirSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
function build(){
 const root=process.argv[2]||'dist',base=process.argv[3]||'';
 const products=JSON.parse(readFileSync(process.argv[4]||'store.json','utf8'),(k,v)=>typeof v==='string'?v.replaceAll('&#8220;','“').replaceAll('&#8221;','”').replace(/ +, /g,', '):v);
 const site='https://www.garrickhoffman.com';
 const cart=site+'/shop/cart/';
 const shell=readFileSync(join(root,'shop/index.html'),'utf8');
 const esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;').replaceAll('>','&gt;');
 const money=v=>'$'+(v/100).toFixed(v%100?2:0);
 const url=p=>'/product/'+p.slug+'/';
 const categories=[['','All products'],['canvas-prints','Canvas prints'],['framed-photos','Framed photos'],['accessories','Accessories'],['stock-photos','Stock photos']];
 const cat=k=>k?'/product-category/'+k+'/':'/shop/products/';
 function subject(p){
  const name=p.slug;
  if(/light-|lighthouse|light$|nubble|harpswell|buoy|boat-yard|cape-|coast|dinghy|sea-|fishermans-rope|lobster|pemaquid|fort-williams|camden|georgetown|newagen|portland-head/.test(name))return 'Coast';
  if(/ridge|mount|katahdin|baxter|tetons|presidential|grafton|bond-|k-a-t-a|canyon|delicate-arch/.test(name))return 'Mountains';
  if(/androscoggin|pond|shawnee|kennebec|winter-wonder/.test(name))return 'Lakes and rivers';
  if(/cow|farm|barn|birch/.test(name))return 'Fields and farms';
  return '';
 }
 function options(p){
  return p.options.length?p.options.filter(v=>v.available).map(v=>{
    const parts=v.label.split(' / ');
    return [parts.find(s=>/\d/.test(s))||'',parts.find(s=>!/\d/.test(s))||'',v.price];
  }):[['','',p.price]]
 }
 function filters(items,key){
  const sets=items.flatMap(options);
  function field(name,label,values){
    return `<label>${label}<select name="${name}"><option value="">Any</option>${[...new Set(values.filter(Boolean))].map(v=>`<option value="${esc(v)}">${esc(v)}</option>`).join('')}</select></label>`
  }
  return `<div class="refine">${!key?field('format','Format',categories.slice(1).map(x=>x[1])):''}${items.some(subject)?field('scene','Collection',items.map(subject)):''}${sets.some(x=>x[0])?field('size','Size',sets.map(x=>x[0]).sort((a,b)=>a.localeCompare(b,'en',{numeric:true}))):''}${sets.some(x=>x[1])?field('finish','Frame color',sets.map(x=>x[1])):''}<label>Max price<select name="limit"><option value="">Any</option>${[50,75,100,150,200,250,300].map(v=>`<option value="${v}">$${v}</option>`).join('')}</select></label><button type="button" class="clear">Reset</button></div>`
 }
 function relatives(p){
   if(!['canvas-prints','framed-photos'].includes(p.categories[0]))return '';
   const name=q=>q.name.split(' (')[0].trim().toLowerCase();
   const match=products.filter(q=>['canvas-prints','framed-photos'].includes(q.categories[0])&&name(q)===name(p));
   if(match.length<2)return '';
   const label=q=>q.orientation||(/vertical/i.test(q.name)?'Portrait':/horizontal/i.test(q.name)?'Landscape':/mat\b|matte/i.test(q.name)?'Framed with mat':q.categories[0]==='canvas-prints'?'Canvas':'Framed');
   if(new Set(match.map(label)).size!==match.length)return '';
   return `<nav class="formats" aria-label="Available versions">${match.map(q=>`<a href="${base+url(q)}"${q.id===p.id?' aria-current="page"':''}>${label(q)}</a>`).join('')}</nav>`
 }
 function details(p){
   const lines=p.details||[p.description];
   const byline=lines[0]||'';
   return `<div class="s-description"><p>${esc(byline)}</p>${lines.length>1?`<details><summary>${p.categories.includes('stock-photos')?'File details':'Materials and product details'}</summary><ul>${lines.slice(1).map(line=>`<li>${esc(line)}</li>`).join('')}</ul></details>`:''}${p.categories.includes('stock-photos')?`<a class="s-link" href="${base}/license/">Read the download terms</a>`:`<details><summary>Shipping and returns</summary><p>Made to order. Allow 3 to 7 days before shipping. If it arrives damaged or incorrect, email <a href="mailto:info@garrickhoffman.com">info@garrickhoffman.com</a> within a week with photos and your order number.</p><a class="s-link" href="${base}/shop/terms-and-conditions/">See the full policy →</a></details>`}</div>`
 }
 const range=p=>{
   const values=p.options.length?p.options.map(o=>o.price):[p.price];
   return [Math.min(...values),Math.max(...values)];
 };
 const cost=p=>{const [low,high]=range(p);return low===high?money(low):money(low)+' to '+money(high)};
 const nav=key=>`<nav class="s-nav shell" aria-label="Shop"><div>${categories.map(([k,label])=>`<a href="${base+cat(k)}"${k===key?' aria-current="page"':''}>${label}</a>`).join('')}</div><a class="s-cart" href="${cart}" aria-label="View cart in Garrick’s live store"><svg width="21" height="23" viewBox="0 0 22 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M3 7h16l1 15H2zM7 10V6a4 4 0 0 1 8 0v4"/></svg>Cart</a></nav>`;
 const foot=`<aside class="s-foot"><div class="shell"><div><h2>From the printer to you</h2><p>My prints are made to order. Allow 3 to 7 days for fulfillment before shipping. You’ll get tracking by email when your order ships.</p><a class="s-link" href="${base}/shop/terms-and-conditions/">Shipping and returns</a><a class="s-link" href="${base}/license/">Stock photo license</a></div><div><h2>Questions about an order?</h2><p>Email me with your order number. If something arrived damaged, include photos of the packaging and the item within a week of delivery.</p><a class="s-link" href="mailto:info@garrickhoffman.com">info@garrickhoffman.com</a><a class="s-link" href="${site}/shop/checkout/">Live checkout →</a></div></div></aside>`;
 const assets=join(root,'shop');
 const css=readFileSync(new URL('./store.css',import.meta.url),'utf8');
 const js=readFileSync(new URL('./store.js',import.meta.url),'utf8');
 const id=createHash('sha256').update(css+js).digest('hex').slice(0,10);
 writeFileSync(join(assets,`store-${id}.css`),css);
 writeFileSync(join(assets,`store-${id}.js`),js);
 let pages=0;
 function save(path,title,desc,html,schema){
   const canonical=site+path;
   const data=JSON.stringify({'@context':'https://schema.org',...schema,url:canonical}).replaceAll('<','\\u003c');
   const tags=`<title>${esc(title)} | Garrick Hoffman Photography</title><meta name="description" content="${esc(desc)}"><link rel="canonical" href="${canonical}"><meta property="og:title" content="${esc(title)}"><meta property="og:type" content="${schema['@type']==='Product'?'product':'website'}"><meta property="og:description" content="${esc(desc)}"><meta property="og:url" content="${canonical}">${schema.image?`<meta property="og:image" content="${esc(schema.image[0])}">`:''}<script type="application/ld+json">${data}</script>`;
   let doc=shell.replace(/<title>[\s\S]*?<\/title>|<meta (?:name="description"|property="og:[^"]+"|name="twitter:[^"]+")[^>]*>|<link rel="canonical"[^>]*>|<script type="application\/ld\+json">[\s\S]*?<\/script>/g,'')
     .replace('</head>',()=>tags+`<link rel="stylesheet" href="${base}/shop/store-${id}.css"><script defer src="${base}/shop/store-${id}.js"></script></head>`)
     .replace(/<main\b[^>]*>[\s\S]*?<\/main>/,()=>`<main id="main"><div id="print-shop">${html}${foot}</div></main>`);
   assert.ok(doc.includes('id="print-shop"')&&doc.includes('<h1'));
   const dir=join(root,path);
   mkdirSync(dir,{recursive:true});writeFileSync(join(dir,'index.html'),doc);
   pages++;
 }
 function card(p,i){
   return `<a class="s-card" data-format="${esc(categories.find(([k])=>k===p.categories[0])?.[1])}" data-scene="${esc(subject(p))}" data-options="${esc(JSON.stringify(options(p)))}" data-rank="${i}" data-price="${range(p)[0]}" href="${base+url(p)}"><span class="s-art"><img src="${esc(p.thumb)}" alt="" loading="${i<3?'eager':'lazy'}" decoding="async" width="480" height="480"></span><h3>${esc(p.name)}</h3><small>${p.available?cost(p):'Out of stock'}</small></a>`;
 }
 const grid=(list,feature=false)=>`<div class="s-grid${feature?' s-feature':''}">${list.map(card).join('')}</div>`;
 const collection=(list,title)=>({'@type':'CollectionPage',name:title,mainEntity:{'@type':'ItemList',itemListElement:list.map((p,i)=>({'@type':'ListItem',position:i+1,url:site+url(p),name:p.name}))}});
 const recent=new Set(products.slice(0,4).map(p=>p.name.split(' (')[0]));
 const other=products.filter(p=>!recent.has(p.name.split(' (')[0])&&p.available&&p.categories.includes('canvas-prints'));
 const hero=other.find(p=>p.slug==='maine-mood-at-pemaquid-point')||other[0];
 assert.ok(hero,'Select a distinct featured print');
 const opening=`<section class="s-hero scenery"><img src="${base}/images/katahdin-stars.webp" width="1200" height="1800" alt="The Milky Way above a glowing tent at Katahdin." fetchpriority="high"><div class="shell"><div><h1>Prints from<br>the trail</h1><p>Some of my favorite days in Maine and the White Mountains, ready for a spot on your wall.</p><a class="s-action" href="${base}/shop/products/">Shop all products <span aria-hidden="true">→</span></a></div></div></section>`;
 const themes=['Coast','Mountains','Lakes and rivers','Fields and farms'].filter(v=>products.some(p=>subject(p)===v));
 const editorial=`<nav class="scenes" aria-label="Shop by landscape"><div class="shell"><h2>Shop by landscape</h2>${themes.map(v=>`<a href="${base}/shop/products/?scene=${encodeURIComponent(v)}">${v} <span aria-hidden="true">→</span></a>`).join('')}</div></nav>`;
 const feature=`<section class="s-featured"><div class="shell"><a class="s-art" href="${base+url(hero)}"><img src="${esc(hero.pictures[0])}" alt="${esc(hero.name)}" loading="lazy"></a><div><h2>${esc(hero.name.split(' (')[0])}</h2><p>${hero.slug==='maine-mood-at-pemaquid-point'?'Pemaquid Point Lighthouse, Bristol, Maine. Choose a canvas or a framed photograph to bring a little of the coast home.':esc(hero.name)}</p><a class="s-action" href="${base+url(hero)}">View this print →</a></div></div></section>`;
 save('/shop/','Shop prints and photographs','Browse Garrick Hoffman’s framed photographs, canvas prints, accessories and licensed stock photos.',nav(null)+opening+editorial+`<section class="s-list shell"><div class="s-top"><h2>Recently added</h2><a class="s-link" href="${base}/shop/products/">All ${products.length} products →</a></div>${grid(products.slice(0,4),true)}</section>`+feature,collection(products.slice(0,4),'Shop'));
 for(const [key,title] of categories){
   const list=products.filter(p=>!key||p.categories.includes(key));
   assert.ok(list.length,title);
   const desc=key==='stock-photos'?'Choose a digital photograph and review the license before ordering.':'Browse the collection and choose a photograph to see available options and prices.';
   save(cat(key),title,desc,nav(key)+`<section class="s-list shell"><h1>${title}</h1>${key==='stock-photos'?`<a href="${base}/license/" class="s-link">Read the license →</a>`:''}<form role="search" class="s-controls"><label>Search ${title.toLowerCase()}<input name="q" type="search" placeholder="Search by name" autocomplete="off"></label><label>Sort by<select name="sort"><option value="new">Recently added</option><option value="name">Name, A to Z</option><option value="low">Price, low to high</option><option value="high">Price, high to low</option></select></label>${filters(list,key)}</form><p role="status" class="s-count">${list.length} products</p>${grid(list)}</section>`,collection(list,title))
 }
 for(const p of products){
   const key=p.categories[0],title=categories.find(([k])=>k===key)?.[1]||'All products';
   const stock=key==='stock-photos',accessory=key==='accessories';
   const [low,high]=range(p),choices=p.options;
   const desc=p.description;
   const src=site+url(p);
   const [first]=p.pictures;
   const canBuy=p.available&&(p.type==='simple'||choices.some(v=>v.available));
   const offer=choices.length?{'@type':'AggregateOffer',lowPrice:low/100,highPrice:high/100,offerCount:choices.length}:{'@type':'Offer',price:low/100};
   const schema={'@type':'Product',name:p.name,image:p.pictures,description:desc||p.name,offers:{...offer,priceCurrency:'USD',url:src,availability:'https://schema.org/'+(canBuy?'InStock':'OutOfStock')}};
   const select=choices.length?`<label>${accessory?'Option':choices.some(v=>v.label.includes('/'))?'Size and finish':'Size'}<select name="add-to-cart" required><option value="">Choose an option</option>${choices.map(v=>`<option value="${v.id}" data-price="${v.price}" data-photo="${esc(v.photo||first)}"${v.available?'':' disabled'}>${esc(v.label)} · ${money(v.price)}${v.available?'':' (sold out)'}</option>`).join('')}</select></label>`:`<input type="hidden" name="add-to-cart" value="${p.id}" data-price="${p.price}">`;
   const order=canBuy?`<form class="s-buy" action="${cart}" method="get"><div class="s-choices">${select}<label>Quantity<input type="number" name="quantity" required min="1" step="1" value="1" ${p.single||stock?'readonly':''}></label></div><div class="buy-button"><button class="s-action" type="submit">Add to cart →</button></div><p class="s-note">This opens Garrick’s live cart. Confirm availability and the final price there before you pay.</p></form>`:`<p>Currently unavailable</p>`;
   const photos=`<div><div class="s-art"><button class="zoom" type="button" aria-label="Enlarge photograph"><img class="s-main" src="${esc(first)}" alt="${esc(p.name)}" fetchpriority="high"><span>Enlarge ↗</span></button></div><dialog aria-label="Enlarged product photograph"><button type="button">Close ×</button><img alt="${esc(p.name)}"></dialog>${p.pictures.length>1?`<div class="s-thumbs">${p.pictures.map((pic,i)=>`<button type="button" data-src="${esc(pic)}" aria-label="View image ${i+1}" aria-pressed="${!i}"><img src="${esc(pic)}" loading="lazy" alt=""></button>`).join('')}</div>`:''}</div>`;
   const info=`<div class="s-info"><a class="s-link" href="${base+cat(key)}">← ${title}</a><h1>${esc(p.name)}</h1>${relatives(p)}<p class="s-price" aria-live="polite">${cost(p)}</p>${stock?`<a class="s-link" href="${base}/license/">Digital download and license terms</a>`:''}${order}${details(p)}<a class="s-link" href="${esc(src)}">Full details in the live store →</a></div>`;
   const more=products.filter(q=>q.id!==p.id&&q.categories.includes(key)).sort((a,b)=>Number(subject(b)===subject(p))-Number(subject(a)===subject(p))).slice(0,3);
   save(url(p),p.name,(desc||p.name).slice(0,155),nav(key)+`<section class="s-item shell">${photos}${info}</section>`+(more.length?`<section class="s-list shell"><div class="s-top"><h2>More ${title.toLowerCase()}</h2></div>${grid(more)}</section>`:''),schema)
 }
 // Refuse to publish a partial catalog, lost option or missing product detail.
 const archive=readFileSync(join(root,'shop/products/index.html'),'utf8');
 assert.equal(pages,products.length+categories.length+1);
 assert.equal(new Set(products.map(p=>p.slug)).size,products.length);
 for(const p of products){
   const doc=readFileSync(join(root,url(p),'index.html'),'utf8');
   assert.ok(archive.includes('href="'+base+url(p)+'"'),p.slug);
   for(const detail of p.details)assert.ok(doc.includes(esc(detail)),p.slug);
   for(const picture of p.pictures)assert.ok(doc.includes(esc(picture)),p.slug);
   for(const v of p.options)assert.ok(doc.includes('value="'+v.id+'" data-price="'+v.price+'"'),p.slug);
   if(p.available)assert.ok(doc.includes('action="'+cart+'"'),p.slug);
 }
 console.log('Verified product links, descriptions, images and variant prices for all products');
 for(const route of ['cart','checkout']){
   if(!base && process.env.PUBLIC_PREVIEW!=="true")continue;
   const target=site+'/shop/'+route+'/';
   const dir=join(root,'shop',route);mkdirSync(dir,{recursive:true});
   writeFileSync(join(dir,'index.html'),`<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex, nofollow"><title>Redirecting to ${route}</title><link rel="canonical" href="${target}"><meta http-equiv="refresh" content="0;url=${target}"></head><body><a href="${target}">Open the live ${route}</a></body></html>`)
 }
 const leads=new Map();
 for(const file of readdirSync(root,{recursive:true}).filter(f=>f.endsWith('index.html')&&!/^(product|product-category|shop\/products)\//.test(f))){
   const main=readFileSync(join(root,file),'utf8').split('<main')[1]?.split('</main>')[0];
   const photo=main?.match(/<img\b[^>]*\ssrc="([^"]+)"/)?.[1];
   if(!photo||photo.includes('/brand/')||photo.includes('/logos/'))continue;
   const key=photo.split('/').pop().split('.')[0];
   assert.ok(!leads.has(key),`Repeated lead image ${key} in ${file} and ${leads.get(key)}`);
   leads.set(key,file)
 }
 assert.equal(leads.get('katahdin-stars'),'shop/index.html');
 assert.equal(leads.get('wrong-lanes-190'),'acting/index.html');
 console.log('Unique opening photos:',leads.size);
 console.log('Shop routes:',pages,'Products:',products.length,'Options:',products.reduce((n,p)=>n+p.options.length,0));
}
build();
