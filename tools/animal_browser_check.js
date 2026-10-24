// Real Chromium canvas checks and screenshots for the animal comparison page.
const path = require('path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
(async () => {
  const browser = await chromium.launch({headless:true, channel:'msedge'});
  // Always release the isolated test browser, including failed assertions.
  const watchdog=setTimeout(()=>{browser.close();},120000);
  const page = await browser.newPage({viewport:{width:1280,height:1100},deviceScaleFactor:1});
  const errors=[];
  page.on('pageerror', e=>errors.push(e.message));
  page.on('response', r=>{if(r.status()>=400) errors.push(r.status()+' '+r.url());});
  await page.goto('http://127.0.0.1:8141/tools/animal_preview.html');
  await page.waitForFunction(()=>document.querySelector('#status').textContent==='Alle Grafiken geladen');
  for(const species of ['sheep','boar','deer','hare']) {
    await page.selectOption('#species',species);
    await page.waitForFunction(()=>document.querySelector('#status').textContent==='Alle Grafiken geladen');
    await page.locator('#phase').fill('600');
    await page.waitForFunction(()=>Array.from(document.querySelectorAll('.study img')).every(i=>i.complete&&i.naturalWidth));
    await page.screenshot({path:path.resolve('artifacts/animal-pass/'+species+'-browser.png'),fullPage:true});
    for(const motion of ['graze','walk','dead']) {
      await page.selectOption('#motion',motion);
      await page.waitForFunction(()=>document.querySelector('#status').textContent==='Alle Grafiken geladen');
      if(motion!=='dead'){
        // Verify the visible pixels move, not just that images load. The old
        // check paused every sample and therefore could not detect a dead loop.
        const pixels=()=>page.locator('#sprites').evaluate(c=>c.toDataURL());
        const before=await pixels();
        await page.waitForTimeout(motion==='graze'?650:170);
        if(await pixels()===before)throw new Error(species+' '+motion+' animation frozen');
        await page.click('#pause');
        const paused=await pixels();
        await page.waitForTimeout(130);
        if(await pixels()!==paused)throw new Error('Pause did not stop animation');
        await page.click('#pause');
      }
      for(const facing of ['e','se','s','sw','w','nw','n','ne']) {
        await page.selectOption('#facing',facing);
        await page.waitForTimeout(25);
      }
    }
    await page.selectOption('#motion','graze');
    await page.selectOption('#facing','e');
  }
  await browser.close();
  clearTimeout(watchdog);
  if(errors.length) throw new Error(errors.join('\n'));
  console.log('PASS: 4 species × 3 animations × 8 directions; moving canvas pixels, pause/resume, no browser errors.');
})().catch(e=>{console.error(e);process.exit(1)});
