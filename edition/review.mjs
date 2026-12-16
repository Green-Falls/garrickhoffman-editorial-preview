import { chromium } from 'playwright';
import assert from 'node:assert/strict';
import { mkdir } from 'node:fs/promises';
const base=process.argv[2]||'http://127.0.0.1:4173';
const browser=await chromium.launch({channel:'chrome'});
try{
 await mkdir('edition-review',{recursive:true});
 const page=await browser.newPage({hasTouch:true,reducedMotion:'reduce'});
 const errors=[];
 page.on('pageerror',e=>errors.push(String(e)));
 await page.route('**/*',r=>(r.request().url().startsWith('http://127.0.0.1:4173/') || (r.request().resourceType()==='image' && r.request().url().startsWith('https://www.garrickhoffman.com/wp-content/uploads/')))?r.continue():r.abort());
 for(const route of ['','portraits','commercial','outdoor-lifestyle','contact','portfolio','weddings','maine-wedding-photographer','product/the-ridge-framed-print-vertical','about','journal','events','editorial','video','acting','shop']){
  await page.goto(base+'/'+(route?route+'/':''));
  await page.evaluate(async()=>{
    await document.fonts.ready;
    await Promise.all([...document.querySelectorAll('main img')].filter(i=>i.src.includes('127.0.0.1')).map(i=>{i.loading='eager';return i.decode()}));
  });
  assert.equal(await page.locator('h1').count(),1,route);
  const minimum={weddings:30,commercial:25,events:36,portraits:25,editorial:20,'outdoor-lifestyle':20,video:4};
  if(minimum[route]){
    const count=await page.locator('main .frame img').count();
    console.log('Gallery review',route,count);
    assert.ok(count>=minimum[route],route+' failed photo minimum');
    const pics=page.locator('main .film img');
    if(await pics.count()){
      await pics.first().press('Enter');
      await page.locator('dialog.viewer[open]').waitFor({timeout:5000});
      await page.keyboard.press('ArrowRight');
      await page.keyboard.press('Escape');
    }
  }
  await page.evaluate(()=>{document.activeElement?.blur();window.scrollTo(0,0)});
  for(const width of [390,834,1440,320]){
   await page.setViewportSize({width,height:width===390?844:900});
   await page.evaluate(async()=>{
    await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
    await Promise.all([...document.querySelectorAll('main img')].filter(i=>i.src.includes('127.0.0.1')).map(i=>i.decode()));
   });
   const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
   if([390,1440].includes(width)||(['weddings','shop','product/the-ridge-framed-print-vertical'].includes(route)&&width===320))await page.screenshot({path:'edition-review/'+(route||'home').replaceAll('/','_')+width+'.jpg',fullPage:true,quality:78});
   if(overflow>1)errors.push(route+' overflow '+width+' by '+overflow);
  }
  if(route==='weddings'){
    await page.setViewportSize({width:390,height:844});
    await page.locator('.voice').scrollIntoViewIfNeeded();
    await page.screenshot({path:'edition-review/quote-phone.jpg'});
    await page.evaluate(()=>window.scrollTo(0,0));
  }
  if(route==='contact'||route==='weddings'){
    assert.ok(await page.locator('.inquiry-direct a').isVisible(),route+' direct email');
    const draft=page.locator('[data-delivery=draft]');
    if(await draft.count()){
      await draft.locator('[name=name]').fill('Preview');
      await draft.locator('[name=email]').fill('preview@example.org');
      await draft.locator('[name=message]').fill('Test message');
      await draft.locator('[data-copy-note]').click({timeout:5000});
      await page.waitForFunction(()=>document.querySelector('[data-note]').value.includes('Test message'));
      assert.equal(await page.evaluate(()=>document.querySelector('[data-note]').value.includes('preview@example.org')),true);
    }
  }
 }
 console.log('Layout errors',errors);
 page.setDefaultTimeout(5500);
 const go=async p=>page.goto(base+'/'+p+'/');
 await go('weddings');
 const tap=async s=>page.locator(s).first().tap();
 for(const width of [320,390,430,834]){
  await page.setViewportSize({width,height:width===320?640:844});
  await page.evaluate(()=>window.scrollTo(0,0));
  await tap('[data-nav-toggle]');
  await page.locator('[data-nav]').waitFor();
  await tap('[data-nav-toggle]');
  await page.locator('[data-nav]').waitFor({state:'hidden'});
  await tap('[data-grid]');
  assert.equal(await page.locator('.shot-link').count(),28);
  if(width===390)await page.screenshot({path:'edition-review/index-phone.jpg'});
  assert.ok(await page.locator('.shot-link').first().evaluate(el=>el.clientWidth>=44&&el.clientHeight>=44));
  await tap('.shot-link');
  await page.locator('dialog.viewer[open]').waitFor();
  assert.equal(await page.locator('.viewer-index').innerText(),'1 of 28');
  if(width===390){await page.locator('.viewer-stage img').evaluate(i=>i.decode());await page.screenshot({path:'edition-review/viewer-phone.jpg'})}
  await page.locator('.viewer-stage img').evaluate(el=>{
   const send=(kind,x)=>{const event=new Event(kind);Object.assign(event,{touches:kind==='touchend'?[]:[{clientX:x,clientY:200}],changedTouches:[{clientX:x,clientY:200}]});el.dispatchEvent(event)};
   send('touchstart',260);send('touchend',50);
  });
  assert.equal(await page.locator('.viewer-index').innerText(),'2 of 28');
  await tap('.back-index');await tap('.photo-panel .close-panel');
  await tap('.guide-request');
  assert.ok(await page.locator('.guide-choice input').isChecked());
  assert.match(await page.locator('[name=message]').inputValue(),/wedding guide/);
  await page.locator('[name=message]').fill('I am planning a winter wedding.');
  await tap('.guide-request');
  assert.equal(await page.locator('[name=message]').inputValue(),'I am planning a winter wedding.');
  await page.locator('[name=message]').fill('');
  await page.locator('.guide-choice input').uncheck();
  console.log('6.5 checks: touch controls, swipe handler, index and guide',width);
 }
 await page.setViewportSize({width:390,height:844});
 await go('contact');
 await tap('.guide-request');
 assert.equal(await page.locator('[name=Work]').inputValue(),'A wedding');
 await tap('.project-request');
 assert.equal(await page.locator('[name=Work]').inputValue(),'Commercial');
 await go('product/the-ridge-framed-print-vertical');
 await tap('.shop-browse');
 assert.ok(await page.locator('#print-categories').isVisible());
 await tap('.shop-browse');
 assert.ok(await page.locator('#print-categories').isHidden());
 await tap('.save-print');
 await go('shop');await tap('.saved-open');
 assert.equal(await page.locator('.pick').count(),1);
 await tap('.remove-print');
 assert.equal(await page.locator('.pick').count(),0);
 console.log('6.5 checks: contact type, save, revisit, remove',errors);
 assert.deepEqual(errors,[]);
}finally{await browser.close()}
