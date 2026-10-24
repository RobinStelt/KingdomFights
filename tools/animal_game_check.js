// A deterministic, paused screenshot fixture in the real built game client.
// This only changes the test browser's in-memory game; no save file is written.
const path=require('path');
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
(async()=>{
  const browser=await chromium.launch({headless:true,channel:'msedge'});
  const page=await browser.newPage({viewport:{width:1440,height:1000},deviceScaleFactor:1});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.on('response',r=>{if(r.status()>=400&&!r.url().endsWith('/favicon.ico'))errors.push(r.status()+' '+r.url());});
  await page.goto('http://127.0.0.1:8141/public/index.html');
  await page.evaluate(()=>{
    netLocal(0);closeMenu();
    startGame({size:96,seed:777,players:[{name:'Grafikpruefung',ai:null},{name:'Vergleich',ai:null}]});
    G.paused=true;G.revealAll=true;G.time=3;
    G.viewFog.explored.fill(1);G.viewFog.visible.fill(1);
    const hall=G.buildings.find(b=>b.type==='towncenter'&&b.owner===0);
    const x=hall.cx+5,y=hall.cy+5;
    const animals=['sheep','boar','deer','hare'].map((type,i)=>({
      ...G.nodes.find(n=>n.type===type),id:99000+i,type,x:x+i*2,y:y-i*2,
      amount:RESOURCE_NODES[type].amount,dead:false,moveUntil:0,facing:0,ox:0,oy:0
    }));
    // world.nodeAt stores indices into G.nodes: preserve the original array
    // order even in a screenshot fixture, otherwise terrain hover breaks.
    for(const n of G.nodes)if(Math.abs(n.x-x)<=10&&Math.abs(n.y-y)<=10)n.dead=true;
    G.nodes.push(...animals);
    centerOn(x+3,y-3);Cam.zoom=2;
  });
  await page.waitForTimeout(1800);
  await page.waitForFunction(()=>['sheep','boar','deer','hare'].every(n=>{
    const x=BeastSprites.manifest?.beast[n].graze;
    const i=x&&BeastSprites.img[x.sheet];return i&&i.complete&&i.naturalWidth;
  }));
  for(const zoom of [1,2,3.2]){
    await page.evaluate(z=>{Cam.zoom=z;render(0)},zoom);
    await page.waitForTimeout(200);
    await page.screenshot({path:path.resolve('artifacts/animal-pass/game-zoom-'+zoom+'.png')});
  }
  const state=await page.evaluate(()=>({drawFailures:DrawFail,loaded:Object.keys(BeastSprites.img),
    finiteCells:G.nodes.filter(n=>n.id>=99000).every(n=>{
      const p=animalPos(n),c=beastCell(n,toScreen(p.x,p.y),Cam.zoom,n.type);
      return c&&['sx','sy','x','y','w','h'].every(k=>Number.isFinite(c[k]));
    })}));
  console.log(JSON.stringify(state));
  await browser.close();
  if(errors.length||!state.finiteCells||Object.keys(state.drawFailures).length)throw new Error(errors.join('\n')||JSON.stringify(state));
  console.log('PASS: real game, all four animals at 1x / 2x / 3.2x zoom.');
})().catch(e=>{console.error(e);process.exit(1)});
