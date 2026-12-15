import { chromium } from 'playwright';
import assert from 'node:assert/strict';
const browser=await chromium.launch({channel:'chrome'});
try{
 const page=await browser.newPage();
 const base=process.argv[2]||'http://127.0.0.1:4173';
 const errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 // Intercept ALL live cart traffic locally before it can leave the test browser.
 await page.route('https://www.garrickhoffman.com/shop/cart/**',r=>r.fulfill({contentType:'text/plain',body:'intercepted'}));
 const open=async path=>{
   const response=await page.goto(base+path,{waitUntil:'domcontentloaded'});
   assert.equal(response.status(),200,path);
   await page.locator('#print-shop').waitFor({timeout:9000});
 };
 for(const [route,photo] of [['/acting/','wrong-lanes-190'],['/about/','garrick-portrait'],['/shop/','katahdin-stars']]){
   await page.goto(base+route,{waitUntil:'domcontentloaded'});
   const img=page.locator('main img').first();
   assert.ok((await img.getAttribute('src')).includes(photo));
   await img.evaluate(el=>el.decode());
 }
 for(const path of ['/shop/','/shop/products/','/product-category/stock-photos/','/product/the-ridge-framed-print-vertical/']){
   await open(path);
   for(const width of [320,390,834,1440]){
     await page.setViewportSize({width,height:880});
     const excess=await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
     assert.ok(excess<=1,path+' overflows '+width+' by '+excess);
   }
   console.log('Widths passed',path);
   if(path==='/shop/'){
     await page.locator('.s-hero img').evaluate(i=>i.decode());
     assert.ok(await page.locator('.s-hero img').evaluate(i=>i.naturalWidth>0));
   }
   if(path==='/shop/products/'){
     const n=await page.locator('.s-card').count();
     console.log('Products',n);
     assert.ok(n>=144);
     await page.locator('[name=scene]').selectOption('Mountains');
     await page.locator('[name=size]').selectOption('12×16');
     await page.locator('[name=limit]').selectOption('100');
     const matched=page.locator('.s-card:visible');
     assert.ok(await matched.count()>0);
     assert.ok(await matched.evaluateAll(nodes=>nodes.every(n=>n.dataset.scene==='Mountains'&&JSON.parse(n.dataset.options).some(([s,c,p])=>s==='12×16'&&p<=10000))));
     await page.locator('.clear').click();
     assert.equal(await matched.count(),n);
     await page.locator('input[type=search]').fill('the ridge');
     await page.locator('select[name=sort]').selectOption('low');
     assert.ok(await page.locator('.s-card:visible').count()<n);
     assert.ok(await page.locator('.s-card:visible').count()>0);
   }
 }
 await page.locator('.zoom').click();
 assert.ok(await page.locator('#print-shop dialog').isVisible());
 await page.keyboard.press('Escape');
 await page.locator('#print-shop summary').first().click();
 assert.match(await page.locator('.s-description').innerText(),/Hanging hardware/i);
 await page.locator('.quick-size button').nth(1).click();
 assert.equal(await page.locator('.s-price').textContent(),new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'}).format(Number(await page.locator('.s-buy option:checked').getAttribute('data-price'))/100));
 assert.equal(await page.locator('.formats a').count(),2);
 console.log('Verified filters, reset, zoom, full specifications, quick size and format links');
 const sel=page.locator('select[name=add-to-cart]');
 const v=await sel.locator('option:not([disabled])').nth(1).evaluate(o=>[o.value,Number(o.dataset.price)]);
 await sel.selectOption(v[0]);
 await page.locator('[name=quantity]').fill('2');
 assert.equal(await page.locator('.s-price').textContent(),new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'}).format(v[1]*2/100)+' subtotal');
 const req=page.waitForRequest(r=>r.url().includes('/shop/cart/?'));
 await page.locator('.s-buy button[type=submit]').click();
 const dest=new URL((await req).url());
 assert.equal(dest.origin,'https://www.garrickhoffman.com');
 assert.equal(dest.searchParams.get('add-to-cart'),v[0]);
 assert.equal(dest.searchParams.get('quantity'),'2');
 assert.deepEqual(errors,[]);
 console.log('Search, sort, quantity, variation and intercepted cart passed');
} finally {await browser.close()}
