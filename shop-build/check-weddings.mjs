import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {mkdir} from 'node:fs/promises';
const browser = await chromium.launch({channel:'chrome'});
try {
  await mkdir('review-images',{recursive:true});
  for (const [width,height] of [[390,844],[834,1112],[1440,900]]) {
    const page = await browser.newPage({viewport:{width,height}, reducedMotion:'reduce'});
    await page.goto((process.argv[2] || 'http://127.0.0.1:4173')+'/weddings/');
    await page.evaluate(async()=>{
      await document.fonts.ready;
      await Promise.all([...document.querySelectorAll('#weddings img')].map(img=>{img.loading='eager';return img.decode()}));
    });
    await page.screenshot({path:'review-images/wedding-'+width+'.jpg',fullPage:true,quality:82});
    const expanded=await page.locator('main[data-page="weddings"]').count();
    assert.equal(await page.locator('#weddings img').count(),expanded?30:14);
    assert.equal(await page.locator('#inquiry').count(),1);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    assert.ok(await page.locator('#weddings .frame, #weddings picture, #weddings img').evaluateAll(nodes=>nodes.every(el=>{
      const s=getComputedStyle(el);
      return s.clipPath==='none' && s.maskImage==='none' && s.borderRadius==='0px';
    })));
    const photos=page.locator('#weddings [data-album] img');
    assert.equal(await photos.count(),expanded?28:12);
    assert.ok(await photos.evaluateAll(images=>images.every(img=>img.width>0 && Math.abs(img.width/img.height-img.naturalWidth/img.naturalHeight)<.02)));
    await photos.first().press('Enter');
    await page.locator('dialog[open]').waitFor({timeout:4000});
    await page.keyboard.press('ArrowRight');
    await page.keyboard.press('Escape');
    await page.locator('dialog[open]').waitFor({state:'hidden',timeout:4000});
    await page.locator('#weddings .hero-copy a.button').click();
    assert.ok(page.url().endsWith('#inquiry'));
    console.log('wedding layout passed',width);
    await page.close();
  }
} finally {await browser.close()}
