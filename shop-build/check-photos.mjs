import { chromium } from 'playwright';
import { readdirSync, readFileSync } from 'node:fs';
import assert from 'node:assert/strict';

const root = process.argv[2] || 'dist';
const origin = process.argv[3] || 'http://127.0.0.1:4173';
const routes = readdirSync(root, {recursive:true}).filter(file =>
  file.endsWith('.html') && /<(?:img|picture|video|image)\b/i.test(readFileSync(root+'/'+file,'utf8')));
assert.ok(routes.includes('index.html') && routes.includes('weddings/index.html'));
const browser = await chromium.launch({channel:'chrome'});
let checked = 0;
try {
  const page = await browser.newPage({reducedMotion:'reduce'});
  // This pass checks computed geometry. Dedicated gallery and store tests load the images.
  await page.route('**/*', route => {
    const req = route.request();
    if (req.url().startsWith('http://127.0.0.1:4173/') &&
        ['document','stylesheet','script','font'].includes(req.resourceType())) return route.continue();
    return route.abort();
  });
  for (const route of routes) {
    const response = await page.goto(origin+'/'+route,{waitUntil:'load'});
    assert.ok(response.ok(),route);
    for (const width of [390,834,1440]) {
      await page.setViewportSize({width,height:900});
      const result = await page.evaluate(() => {
        const problems = [];
        const footer=document.querySelector('.footer-email');
        if (footer && (footer.querySelector('button') || !footer.querySelector('a[href^="mailto:"]'))) problems.push('Footer should contain a direct email link only');
        const hero=document.querySelector('.gh-cover[aria-labelledby="home-title"]');
        if (hero) {
          const edge=getComputedStyle(hero,'::after');
          const lower=getComputedStyle(document.querySelector('.gh-outdoor .gh-edge'));
          if (!edge.clipPath.startsWith('polygon(') || edge.content==='none' || edge.clipPath!==lower.clipPath ||
              edge.backgroundColor!==getComputedStyle(document.querySelector('.gh-clients')).backgroundColor ||
              lower.backgroundColor!==getComputedStyle(document.querySelector('.gh-wedding')).backgroundColor)
            problems.push('Homepage ridgelines do not match the adjoining sections');
        }
        const photos = [...document.querySelectorAll('img,video,svg image')];
        const seen = new Set();
        const edges = [...document.querySelectorAll('.gh-edge')].map(el=>el.getBoundingClientRect());
        for (const photo of photos) {
          const rect = photo.getBoundingClientRect();
          if (rect.width && rect.height && edges.some(e=>e.left<rect.right && e.right>rect.left && e.top<rect.bottom && e.bottom>rect.top))
            problems.push('divider over '+photo.outerHTML.slice(0,85));
          for (let el=photo; el && !seen.has(el); el=el.parentElement) {
            seen.add(el);
            const css=getComputedStyle(el);
            const rounded=['TopLeft','TopRight','BottomLeft','BottomRight'].some(c=>parseFloat(css['border'+c+'Radius'])>0);
            if (css.maskImage!=='none' || css.clipPath!=='none' || (rounded && (el===photo || css.overflow!=='visible')))
              problems.push(el.outerHTML.slice(0,100)+' '+[css.maskImage,css.clipPath,css.borderRadius].join(' '));
          }
        }
        return {count:photos.length,problems};
      });
      assert.deepEqual(result.problems,[],route+' at '+width+'px '+result.problems.slice(0,3).join(', '));
      checked+=result.count;
    }
  }
  console.log('Photo edges passed',routes.length,'pages at 390, 834, 1440px;',checked,'element checks');
} finally {await browser.close()}
