'use strict';
const $ = s => document.getElementById(s);
const ctx = $('sprites').getContext('2d');
const roots = ['../artifacts/animal-pass/before/', '../assets/beasts/'];
let playing = true, phase = .6, last = 0, current = null, request = 0;
let signature = '', refreshing = false;

function movement(name) {
  return $('motion').value === 'walk' && name === 'hare' ? 'hop' : $('motion').value;
}
async function manifest(root) {
  const response = await fetch(root + 'manifest.json', {cache: 'no-store'});
  if (!response.ok) throw new Error('Manifest fehlt');
  const data = await response.json();
  return {data, stamp: response.headers.get('last-modified') + JSON.stringify(data)};
}
async function update() {
  const ticket = ++request;
  const name = $('species').value, move = movement(name), version = Date.now();
  $('status').textContent = 'Grafiken werden geladen …';
  try {
    // A live Blender render can replace an atlas while this page still holds
    // its previous manifest. Reload BOTH without cache, and swap only a fully
    // decoded, dimension-checked pair into the running animation.
    const manifests = await Promise.all(roots.map(manifest));
    const pair = await Promise.all(manifests.map(async ({data}, j) => {
      const info = data.beast[name][move];
      const image = new Image();
      image.src = roots[j] + info.sheet + '.png?v=' + version;
      await image.decode();
      if (image.naturalWidth !== info.cw*info.ss*info.cols ||
          image.naturalHeight !== info.ch*info.ss*info.rows) {
        throw new Error('Render wird noch aktualisiert. Bitte kurz warten.');
      }
      return {info, image};
    }));
    if (ticket !== request) return; // a newer species/motion selection won
    current = pair;
    signature = manifests.map(m => m.stamp).join('|');
    $('old').src = '../artifacts/animal-pass/before/'+name+'-study.png?v='+version;
    $('new').src = '../artifacts/animal-pass/after/'+name+'-study.png?v='+version;
    $('status').textContent = 'Alle Grafiken geladen';
    $('dimensions').textContent = pair.map(p=>p.info.cw+' × '+p.info.ch+' px').join(' → ');
  } catch (error) {
    if (ticket !== request) return;
    $('status').textContent = error.message;
    // Keep the previous complete animation visible during an asset rebuild.
    setTimeout(() => { if (ticket === request) update(); }, 1500);
  }
}
function frame(now) {
  // Schedule first: a transient draw/load error must never kill playback.
  requestAnimationFrame(frame);
  const dt = last ? Math.min(.25, (now-last)/1000) : 0;
  last = now;
  if (!current) return;
  if (playing) phase = (phase + dt/current[1].info.period)%1;
  $('phase').value = Math.floor(phase*999);
  ctx.fillStyle='#223227';ctx.fillRect(0,0,1200,470);
  ctx.strokeStyle='#43513b';ctx.beginPath();ctx.moveTo(600,24);ctx.lineTo(600,446);ctx.stroke();
  current.forEach(({info,image},j)=>{
    ctx.fillStyle='#d1d9bb';ctx.font='15px system-ui';
    ctx.fillText(j?'NACHHER':'VORHER',j*600+30,40);
    const col=Math.min(info.cols-1,Math.floor(phase*info.cols));
    const row=Math.max(0,info.facings.indexOf($('facing').value));
    for(const [z,baseline] of [[+$('zoom').value,345],[1,425]]){
      ctx.drawImage(image,col*info.cw*info.ss,row*info.ch*info.ss,
        info.cw*info.ss,info.ch*info.ss,j*600+300-info.ax*z,baseline-info.ay*z,info.cw*z,info.ch*z);
    }
  });
  const count=current[1].info.cols;
  $('frameInfo').textContent=count===1?'Statische Pose':
    (playing?'Läuft':'Pausiert')+' · Bild '+(Math.floor(phase*count)+1)+' / '+count;
}
for(const id of ['species','motion'])$(id).onchange=()=>{
  playing=true;last=0;$('pause').textContent='Pause';update();
};
$('pause').onclick=()=>{playing=!playing;last=0;$('pause').textContent=playing?'Pause':'Abspielen';};
$('phase').oninput=e=>{playing=false;phase=+e.target.value/1000;$('pause').textContent='Abspielen';};
$('reload').onclick=update;
async function refreshIfChanged(){
  if(refreshing||document.hidden)return;
  refreshing=true;
  try{
    const manifests=await Promise.all(roots.map(manifest));
    if(manifests.map(m=>m.stamp).join('|')!==signature)await update();
  }catch(e){/* update() displays errors; a temporary server restart is harmless */}
  finally{refreshing=false;}
}
document.addEventListener('visibilitychange',()=>{last=0;if(!document.hidden)refreshIfChanged();});
setInterval(refreshIfChanged,5000);
requestAnimationFrame(frame);
update();
