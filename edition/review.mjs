import { chromium } from 'playwright';
import assert from 'node:assert/strict';
import { mkdir } from 'node:fs/promises';
const base=process.argv[2]||'http://127.0.0.1:4173';
const browser=await chromium.launch({channel:'chrome'});
try{
 await mkdir('edition-review',{recursive:true});
 const page=await browser.newPage({reducedMotion:'reduce'});
 const errors=[];
 page.on('pageerror',e=>errors.push(String(e)));
 await page.route('**/*',r=>r.request().url().startsWith('http://127.0.0.1:4173/')?r.continue():r.abort());
 for(const route of ['','portraits','commercial','outdoor-lifestyle','contact','portfolio','weddings','maine-wedding-photographer','about','journal','events','editorial','video','acting','shop']){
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
  for(const width of [390,834,1440,320]){
   await page.setViewportSize({width,height:width===390?844:900});
   await page.evaluate(async()=>{
    await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
    await Promise.all([...document.querySelectorAll('main img')].filter(i=>i.src.includes('127.0.0.1')).map(i=>i.decode()));
   });
   const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
   if([390,1440].includes(width))await page.screenshot({path:'edition-review/'+(route||'home')+width+'.jpg',fullPage:true,quality:78});
   if(overflow>1)errors.push(route+' overflow '+width+' by '+overflow);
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
 console.log('6.4 page checks',errors);
 assert.deepEqual(errors,[]);
}finally{await browser.close()}
