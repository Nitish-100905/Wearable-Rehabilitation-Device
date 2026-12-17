const bilingual=!!document.querySelector('meta[name="audio-languages"]')
let spokenLanguage='en'
try{if(bilingual&&localStorage.getItem('rehabSpokenLanguage')==='ta')spokenLanguage='ta'}catch{}
function summarySource(sid){return '/audio/'+sid+(spokenLanguage==='ta'?'?lang=ta':'')}
function languageControl(container,before){
 if(!bilingual||container.querySelector('.languageChoice'))return
 const label=document.createElement('label')
 label.className='languageChoice'
 label.innerHTML='Audio language <select aria-label="Audio language"><option value="en">English</option><option value="ta" lang="ta">தமிழ் (Tamil)</option></select>'
 const input=label.querySelector('select')
 input.value=spokenLanguage
 input.onchange=()=>{
  spokenLanguage=input.value
  try{localStorage.setItem('rehabSpokenLanguage',spokenLanguage)}catch{}
  for(const other of document.querySelectorAll('.languageChoice select'))other.value=spokenLanguage
  for(const studio of document.querySelectorAll('.studio'))studio.dispatchEvent(new Event('languagechange'))
 }
 container.insertBefore(label,before)
}
const units=c=>c.includes('_gyro_')?'°/s':c.includes('_acc_')?'m/s²':c==='palm'?'relative':'°';
const readingText=v=>Number.isFinite(v)?String(Number(v.toFixed(2))):'Unavailable'
function plot(canvas,points,target,label,marker=null,bands=[]){
 const g=canvas.getContext('2d'),w=canvas.width,h=canvas.height;
 g.clearRect(0,0,w,h);const values=points.map(p=>p[1]).filter(Number.isFinite);
 if(!values.length){g.fillStyle='#365c61';g.font='16px system-ui';g.fillText('No readings for this sensor',30,50);return}
 let lo=Math.min(0,...values),hi=Math.max(lo+.1,...values,target??-Infinity);
 const x=t=>50+(w-67)*(t-points[0][0])/Math.max(.04,points.at(-1)[0]-points[0][0]);
 const y=v=>h-32-(h-62)*(v-lo)/(hi-lo);
 for(const [i,[start,end]] of bands.entries()){
  if(end<points[0][0]||start>points.at(-1)[0])continue
  const a=Math.max(50,x(start)),b=Math.min(w-17,x(end))
  g.fillStyle=i%2?'#e5edfc':'#d6f3ed';g.fillRect(a,30,b-a,h-62)
  g.fillStyle=i%2?'#4869a3':'#167166'
  g.fillRect(a,30,1,h-62);g.fillRect(b,30,1,h-62)
  g.textAlign='center';g.font='bold 17px system-ui'
  if(b-a>=17)g.fillText((b-a>52?'Rep ':'')+(i+1),(a+b)/2,20)
  g.textAlign='start'
 }
 g.font='14px system-ui';g.fillStyle='#365c61';
 for(let i=0;i<4;i++){let v=lo+(hi-lo)*i/3;g.fillText(v.toFixed(1).replace(/^-0\.0$/,"0.0"),1,y(v)+4);g.strokeStyle='#c9dad8';g.beginPath();g.moveTo(48,y(v));g.lineTo(w-12,y(v));g.stroke()}
 if(target!=null){g.setLineDash([5,4]);g.strokeStyle='#b26a22';g.beginPath();g.moveTo(50,y(target));g.lineTo(w-12,y(target));g.stroke();g.setLineDash([])}
 g.beginPath();let pen=false;for(const [t,v] of points){if(!Number.isFinite(v)){pen=false;continue}if(pen)g.lineTo(x(t),y(v));else g.moveTo(x(t),y(v));pen=true}
 g.strokeStyle='#008b79';g.lineWidth=2;g.stroke();
 if(marker!==null||values.length===1){
  const [t,v]=points[marker??points.findIndex(p=>Number.isFinite(p[1]))]
  g.strokeStyle='#173958';g.beginPath();g.moveTo(x(t),30);g.lineTo(x(t),h-32);g.stroke()
  if(Number.isFinite(v)){g.fillStyle='#173958';g.beginPath();g.arc(x(t),y(v),5,0,Math.PI*2);g.fill()}
 }
 g.lineWidth=1;if(!bands.length)g.fillText(label,50,16);g.fillText(points[0][0].toFixed(1)+' s',50,h-8);g.fillText(points.at(-1)[0].toFixed(1)+' s',w-60,h-8)
}
// The same media element follows the user's start tap through cues and summary.
function setup(el,options={}){

 let data=[],meta,idx=0,timer,loading=false,playing=false,last=0;
 const live=el.dataset.live==='1',select=el.querySelector('select'),button=el.querySelector('.play'),status=el.querySelector('.numbers');
 const box=el.querySelector('.cueBox'),voice=options.voice||new Audio();
 const announced=new Set(),queue=[];let speaking=false,lastUrl='/chest-cue.wav';
 let muted=!!document.querySelector('a[href="/new-patient"]')&&live,spoken=false,cueIndex=-1,checked=0,streak=0;
 const player=el.querySelector('.spoken audio'),say=box.querySelector('.say'),mute=box.querySelector('.mute'),intro=box.querySelector('p').textContent
 languageControl(box,say)
 el.addEventListener('languagechange',()=>{
  if(player){
   const resume=!player.paused
   player.pause()
   player.src=summarySource(el.dataset.session)
   if(resume)player.play().catch(()=>{})
  }
  if(speaking&&!voice.paused){
   sequence++;voice.pause();speaking=false
   queue.unshift({url:lastUrl,text:currentText});nextVoice()
  }
 })
 const stop=live&&el.closest('section')?.querySelector('form[action="/stop"]')
 let finishing=false,sequence=0,completedPage,absoluteChest=false
 const line=box.querySelector('p')
 const hint=document.createElement('small')
 hint.textContent='Each new correction is spoken once per set. Full feedback is available after the set.'
 line.after(hint)
 function stopVoice(){sequence++;voice.pause();queue.length=0;speaking=false;box.dataset.audio='idle';say.disabled=false}
 function playVoice(){
  const id=++sequence
  voice.play().then(()=>{
   if(id!==sequence)return
   box.dataset.audio='playing';say.textContent='Hear cue again'
  }).catch(err=>{
   if(id!==sequence)return
   speaking=false;box.dataset.audio='blocked';say.disabled=false;say.textContent='Play spoken cue';say.hidden=false
  })
 }
 function nextVoice(){
  if(muted||speaking||!queue.length){say.disabled=speaking;return}
  player?.pause()
  const item=queue.shift()
  currentText=line.textContent=item.text
  lastUrl=item.url
  speaking=true;say.disabled=true;voice.src=spokenLanguage==='ta'?item.url.replace('/','/ta-'):item.url
  playVoice()
 }
 voice.onended=()=>{speaking=false;box.dataset.audio='idle';nextVoice()}
 voice.onerror=()=>{speaking=false;box.dataset.audio='error';say.textContent='Retry spoken cue';nextVoice()}
 function speak(url){
  say.hidden=false
  if(muted){lastUrl=url;return}
  queue.push({url,text:line.textContent})
  if(speaking)line.textContent=currentText
  nextVoice()
 }
 let currentText=intro
 say.onclick=()=>{muted=false;mute.textContent='Mute cues';queue.unshift({url:lastUrl,text:line.textContent});nextVoice()}
 if(stop)stop.onsubmit=async event=>{
  event.preventDefault()
  if(finishing)return
  finishing=true;clearTimeout(timer)
  const submit=stop.querySelector('button')
  submit.disabled=true
  status.textContent='Saving your set…'
  try{
   // Freeze acquisition immediately, keep this document alive for the last cues.
   const response=await fetch(stop.action,{method:'POST',body:new URLSearchParams(new FormData(stop))})
   if(!response.ok)throw Error()
   if(el.closest('.workspace'))completedPage=new DOMParser().parseFromString(await response.text(),'text/html')
  }catch{
   finishing=false;submit.disabled=false;status.textContent='Could not confirm the save. Try Stop and assess again.'
   return
  }
  status.textContent='Set saved. Finishing spoken feedback…'
  while(speaking||queue.length&&box.dataset.audio!=='blocked')await new Promise(resolve=>setTimeout(resolve,100))
  if(!completedPage||!completedPage.querySelector('.sessionRecord[data-sid="'+el.dataset.session+'"]'))return location.replace('/')
  voice.onended=voice.onerror=null
  swapExercise(el.closest('.workspace'),completedPage,muted?{}:{summary:voice,sid:el.dataset.session})
 }
 mute.textContent=muted?'Enable spoken cues':'Mute cues'
 mute.onclick=()=>{muted=!muted;mute.textContent=muted?'Enable spoken cues':'Mute cues';if(muted){const latest=queue.at(-1);if(latest){line.textContent=latest.text;lastUrl=latest.url}stopVoice()}else if(!say.hidden)speak(lastUrl)}
 if(player){
  if(spokenLanguage==='ta')player.src=summarySource(el.dataset.session)
  const msg=player.nextElementSibling
  const autoSummary=options.summary===player
  function readSummary(){
   if(!autoSummary||!player.isConnected||el.closest('.sessionRecord')?.hidden)return
   player.play().catch(()=>{msg.textContent='Tap Play to hear this set’s feedback.'})
  }
  if(player.dataset.ready!=='0')readSummary()
  player.onplay=()=>{stopVoice();if(playing){playing=false;button.textContent='Resume replay'}}
  player.onerror=()=>{msg.textContent='Audio unavailable. Select Retry.';const retry=document.createElement('button');retry.textContent='Retry';retry.onclick=()=>{player.load();player.play().catch(()=>{});msg.textContent=''};msg.append(retry)}
  if(player.dataset.ready==='0'){
   player.hidden=true;msg.textContent='Preparing spoken feedback…'
   let attempts=0
   const check=async()=>{
    if(!el.isConnected)return
    try{const url=player.src;const res=await fetch(url);if(res.ok&&url===player.src){player.hidden=false;msg.textContent='';player.load();readSummary();return}}catch{}
    if(++attempts<25)setTimeout(check,1200);else{player.hidden=false;player.onerror()}
   }
   setTimeout(check,900)
  }
 }
 el.addEventListener('stopReplay',()=>{stopVoice();player?.pause();if(playing){playing=false;button.textContent='Resume replay'}})
 function inspect(){
   if(meta.primary!=='elbow'||meta.coordinated)return;
   const col=meta.channels.indexOf('chest_gyro_y')+1
   if(!col||cueIndex>=0)return
   if(meta.cue){
    for(;checked<data.length&&cueIndex<0;checked++){
     const v=data[checked][col];streak=Number.isFinite(v)&&Math.abs(v)>meta.cue.limit?streak+1:0
     if(streak>=8)cueIndex=checked
    }
   }
   // The comparison can be missing or elevated by earlier compensating sets.
   // Use the summary's absolute check at a completed rep, once per live set.
   if(!live||cueIndex>=0||!meta.ends.length)return
   for(const end of meta.ends){
    const speeds=data.slice(0,end+1).map(r=>r[col])
    if(speeds.length===end+1&&speeds.every(Number.isFinite)&&speeds.reduce((a,v)=>a+Math.abs(v),0)/speeds.length>5){
     cueIndex=end;absoluteChest=true;break
    }
   }
 }
 const trace=el.querySelector('.trace')
 const bandsBox=document.createElement('div')
 bandsBox.className='repBands'
 const description=document.createElement('p')
 description.className='traceHelp'
 const reading=document.createElement('div')
 reading.className='traceReading'
 trace.after(reading,description,bandsBox)
 let ranges=[],lastCount=-1
 // Older running servers supply only end indices. Recover starts using assessment.cycles.
 function updateRanges(){
  if(lastCount===meta.ends.length)return
  lastCount=meta.ends.length
  const col=meta.channels.indexOf(meta.primary)+1
  let smooth=null,start=null
  const starts=new Map()
  for(let i=0;i<data.length;i++){
   const v=data[i][col]
   if(!Number.isFinite(v)||(i&&data[i][0]-data[i-1][0]>.25)){smooth=start=null;continue}
   smooth=smooth===null?v:.8*v+.2*smooth
   if(smooth<=.06*meta.target){if(start!==null)starts.set(i,start);start=i}
  }
  ranges=(meta.cycles||meta.ends.map(b=>[starts.get(b),b])).filter(([a,b])=>data[a]&&data[b])
  bandsBox.replaceChildren()
  ranges.forEach(([a,b],i)=>{
   const item=document.createElement('div')
   item.innerHTML='<b>Rep '+(i+1)+'</b><span>'+data[a][0].toFixed(2)+'–'+data[b][0].toFixed(2)+' s</span><small>'+ (data[b][0]-data[a][0]).toFixed(2)+' s moving</small>'
   bandsBox.append(item)
  })
 }

 let cursor=null
 if(!live){
  trace.tabIndex=0
  trace.setAttribute('aria-label','Recorded readings. Use left and right arrows to inspect the graph.')
  trace.onpointermove=trace.onpointerdown=event=>{
   if(!data.length)return
   const bounds=trace.getBoundingClientRect()
   const ratio=Math.max(0,Math.min(1,((event.clientX-bounds.left)*trace.width/bounds.width-50)/(trace.width-67)))
   const t=data[0][0]+ratio*(data.at(-1)[0]-data[0][0])
   cursor=data.reduce((best,r,i)=>Math.abs(r[0]-t)<Math.abs(data[best][0]-t)?i:best,0)
   drawTrace()
  }
  trace.onpointerleave=trace.onblur=()=>{cursor=null;if(data.length)drawTrace()}
  trace.onkeydown=e=>{
   if(!data.length||!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return
   e.preventDefault()
   cursor=e.key==='Home'?0:e.key==='End'?data.length-1:Math.min(data.length-1,Math.max(0,(cursor??idx)+(e.key==='ArrowRight'?1:-1)))
   drawTrace()
  }
 }
 function drawTrace(){
  const c=select.value,col=meta.channels.indexOf(c)+1
  const points=(live?data.slice(Math.max(0,idx-249),idx+1):data).map(r=>[r[0],r[col]])
  const goal=c===meta.primary?meta.target:null
  const mark=live?points.length-1:cursor??(idx||playing?idx:null)
  const label=c.replaceAll('_',' ')+' ('+units(c)+')'
  updateRanges()
  plot(trace,points,goal,label,mark,ranges.map(([a,b])=>[data[a][0],data[b][0]]))
  const activeIndex=live?idx:mark
  const rep=activeIndex===null?-1:ranges.findIndex(([a,b])=>a<=activeIndex&&activeIndex<=b)
  Array.from(bandsBox.children).forEach((node,i)=>node.classList.toggle('currentRep',i===rep))
  if(description.dataset.channel!==c){
   description.dataset.channel=c
   description.textContent=(c==='elbow'?'The line rises as you bend your elbow and falls as you straighten it. ':c==='palm'?'The line rises as pressure on your palm increases. ':c.includes('_gyro_')?'This shows turning speed. Opposite directions appear above and below zero. ':c.includes('_acc_')?'This shows acceleration along the selected sensor axis. ':'The line shows how the angle changes as you move. ')+(goal!==null?'The dashed line is your goal. ':'')+'Each shaded band marks one completed repetition of the exercise. Gaps separate repetitions.'
  }
  const valid=points.map(p=>p[1]).filter(Number.isFinite)
  const peak=valid.reduce((a,v)=>Math.max(a,v),-Infinity)
  const value=v=>readingText(v)+(Number.isFinite(v)?' '+units(c):'')
  reading.textContent=valid.length?( (rep>=0?'Rep '+(rep+1)+' · ':'')+(mark===null?'Peak '+value(peak):points[mark][0].toFixed(2)+' s · '+value(points[mark][1]))+(goal===null?'':'   ·   Goal '+value(goal))):'No readings for this sensor.'
 }
 function draw(){
  if(!data.length)return;const row=data[idx],read=c=>row[meta.channels.indexOf(c)+1],c=select.value;
  const active=cueIndex>=0&&idx>=cueIndex;
  if(active&&!spoken){box.hidden=false;box.querySelector('p').textContent=meta.cue?.text||'Your upper body is turning as you bend your arm. Try keeping your chest steady and letting your elbow do the bending.';box.title=meta.cue&&!absoluteChest?'Compared with your earlier sets':'Chest movement during this set';spoken=true;speak('/chest-cue.wav')}
  if(!active&&spoken){stopVoice();box.querySelector('p').textContent=intro;spoken=false}
  if(idx===0)announced.clear();
  for(const event of meta.events||[]){
   if(event.time>row[0]||announced.has(event.code)||(event.code==='steady'&&active))continue;
   announced.add(event.code);box.hidden=false;box.querySelector('p').textContent=event.text;
   box.title='Rep '+event.rep+' at '+event.time.toFixed(2)+' seconds';speak('/'+event.code+'-cue.wav');
  }
  const reachActive=meta.coordinated&&announced.has('reach')&&Math.abs(read('chest_gyro_y'))>10;
  pose(el.querySelector('.arm'),read,reachActive||(active&&Math.abs(read('chest_gyro_y'))>(absoluteChest?5:meta.cue?.limit??5)),meta.coordinated?'reach':meta.primary,select.value);
  if(meta.coordinated){
   let lines=el.querySelector('.jointLines');
   if(!lines){
    lines=document.createElement('div');lines.className='jointLines';
    el.querySelector('.trace').after(lines);
    for(const [name,color] of [['Shoulder','#137b81'],['Elbow','#c15c28'],['Wrist','#7051a7'],['Fingers','#1864a1']]){
     const line=document.createElement('div');line.innerHTML='<strong>'+name+'</strong><canvas width="460" height="52"></canvas>';line.style.color=color;lines.append(line)
    }
   }
   const series=live?data.slice(Math.max(0,idx-274),idx+1):data;
   [...lines.children].forEach((line,i)=>{
    const ctx=line.querySelector('canvas').getContext('2d');
    ctx.clearRect(0,0,460,52);ctx.beginPath();ctx.lineWidth=3;ctx.strokeStyle=line.style.color;
    const cols=(i===3?['thumb','index','middle','ring','little']:[['shoulder','elbow','wrist'][i]]).map(k=>meta.channels.indexOf(k)+1);
    series.forEach((r,j)=>ctx.lineTo(j*459/Math.max(1,series.length-1),49-40*cols.reduce((a,c)=>a+r[c],0)/cols.length/([36,48,24,65][i]*meta.target/48)));ctx.stroke()
   })
  }
  drawTrace()
  status.textContent=!live&&!playing&&idx===0
   ?'Full recording · '+data.at(-1)[0].toFixed(2)+' s · '+meta.ends.length+' of '+meta.reps+' repetitions'
   :row[0].toFixed(2)+' s  ·  '+meta.ends.filter(i=>i<=idx).length+' / '+meta.reps+' reps  ·  '+c.replaceAll('_',' ')+' '+readingText(read(c))+' '+units(c)
 }
 async function load(attempt=0){
  if(loading||finishing)return;loading=true;
  try{const res=await fetch('/signal/'+el.dataset.session+'?from='+data.length);if(!res.ok)throw Error('Signal unavailable');meta=await res.json();if(finishing)return;
   if(!select.options.length){meta.channels.forEach(c=>select.add(new Option(c.replaceAll('_',' '),c)));select.value=meta.coordinated?'chest_gyro_y':meta.primary}
   data.push(...meta.samples);if(!data.length)status.textContent=meta.done?'No samples were recorded.':'Waiting for sensor readings…';inspect();idx=live?Math.max(0,data.length-1):0;draw();
   if(live&&!meta.done)timer=setTimeout(load,140);else if(live){status.textContent+=' · Capture complete';if(stop)stop.requestSubmit()}
   else{button.hidden=false;idx=0;draw();
    const patient=!!document.querySelector('.accountBar.patient')
    patientGraphs(el,meta)
    if(patient){
     const trace=el.querySelector('.trace')
     const details=document.createElement('details')
     details.className='signalDetails'
     details.innerHTML='<summary>Sensor graph</summary><p>Tap the green line to see the reading at that moment.</p>'
     const holder=trace.parentElement
     details.append(...holder.children)
     holder.append(details)
     select.addEventListener('change',()=>details.open=true)
    }
    if(data.length&&meta.events?.length){
     const timeline=document.createElement(patient?'details':'div')
     el.append(timeline)
     timeline.innerHTML=patient?'<summary>When you received feedback</summary><p>Each number marks when the app detected a movement to comment on. A spoken cue may start later if another is playing.</p>':'<h4>Cue timeline · '+meta.primary+'</h4>'
     const graph=document.createElement('canvas');graph.width=620;graph.height=215;graph.style.maxWidth='620px';graph.setAttribute('aria-label','Movement signal with numbered cue markers');timeline.append(graph);
     const col=meta.channels.indexOf(meta.primary)+1,points=data.map(r=>[r[0],r[col]]);
     plot(graph,points,meta.target,meta.primary+' ('+units(meta.primary)+')');const ctx=graph.getContext('2d');
     meta.events.forEach((e,i)=>{const x=50+(graph.width-67)*e.time/data.at(-1)[0];ctx.strokeStyle='#b45518';ctx.beginPath();ctx.moveTo(x,30);ctx.lineTo(x,graph.height-32);ctx.stroke();ctx.fillStyle='#883800';ctx.fillText(String(i+1),x+3,46+(i%2)*15);
      const p=document.createElement('p');p.textContent=(i+1)+'. '+e.time.toFixed(2)+' s · Rep '+e.rep+' · '+e.label+' — '+e.text;timeline.append(p)});
    }}
  }catch(err){
    if(attempt<3){status.textContent='Reconnecting to sensor recording…';setTimeout(()=>load(attempt+1),350*(attempt+1))}
    else{status.textContent='Signal unavailable. ';const retry=document.createElement('button');retry.type='button';retry.textContent='Retry';retry.onclick=()=>load();status.append(retry)}
   }finally{loading=false}
 }
 function tick(now){if(!playing)return;idx=Math.min(data.length-1,Math.max(0,Math.floor((now-last)/40)));draw();if(idx<data.length-1)requestAnimationFrame(tick);else{playing=false;button.textContent='Replay recording'}}
 button.onclick=()=>{if(!data.length)return;if(playing){playing=false;sequence++;voice.pause();button.textContent='Resume replay';return}
 if(idx===data.length-1||idx===0){stopVoice();idx=0;say.hidden=true;box.querySelector('p').textContent=intro;spoken=false;announced.clear()}
 else if(speaking&&!muted)playVoice()
 player?.pause();el.scrollIntoView({block:'start'});last=performance.now()-idx*40;playing=true;button.textContent='Pause replay';requestAnimationFrame(tick)};
 const watch=el.parentElement.querySelector('.watchChest');
 if(watch)watch.onclick=()=>{if(!data.length)return;select.value='chest_gyro_y';idx=0;draw();el.scrollIntoView({block:'center'});if(!playing)button.click();else last=performance.now()};
 const arm=el.querySelector('.arm');
 arm.onclick=e=>{
   const bounds=arm.getBoundingClientRect();
   const x=(e.clientX-bounds.left)*arm.width/bounds.width;
   const y=(e.clientY-bounds.top)*arm.height/bounds.height;
   const hit=arm.sensorPoints?.find(({p})=>Math.hypot(x-p[0],y-p[1])<15);
   if(hit){select.value=hit.channel;const details=el.querySelector('.signalDetails');if(details)details.open=true;draw()}
 };
 select.onchange=draw;const details=el.closest('details');if(!details||details.open)load();if(details)details.addEventListener('toggle',()=>{if(details.open&&!meta)load();if(!details.open)el.dispatchEvent(new Event('stopReplay'))})
}
document.querySelectorAll('.studio').forEach(setup);

function setupMenu(section){
 const records=[...section.querySelectorAll(':scope > .sessionRecord')];
 if(!records.length)return;
 if(document.querySelector('.accountBar.clinician'))records.forEach(prepareReview)
 const label=document.createElement('label');label.textContent='Recording ';
 const menu=document.createElement('select');label.append(menu);
 records.forEach(r=>menu.add(new Option(r.dataset.visit+' · '+r.dataset.name,r.dataset.sid)));
 section.querySelector('.reviewTitle').append(label);
 records.slice(1).forEach(r=>r.hidden=true);
 menu.onchange=()=>records.forEach(r=>{r.hidden=r.dataset.sid!==menu.value;if(r.hidden)r.querySelector('.studio')?.dispatchEvent(new Event('stopReplay'));r.open=!r.hidden});
}
document.querySelectorAll('.workspace').forEach(setupMenu);
const navLinks=[...document.querySelectorAll('.rail nav a')];
navLinks.forEach(link=>link.onclick=()=>{navLinks.forEach(a=>a.classList.toggle('current',a===link));const target=document.getElementById(link.hash.slice(1));if(target?.tagName==='DETAILS')target.open=true});
if(navLinks.length)navLinks[0].classList.add('current');

const rosterMenu=document.getElementById('roster')
if(rosterMenu)rosterMenu.onchange=()=>{location.href='/?patient='+encodeURIComponent(rosterMenu.value)}
let running=document.querySelector('.studio[data-live="1"]')
if(running)running.scrollIntoView({block:'start',behavior:'instant'})
const spaces=[...document.querySelectorAll('.workspace')]
const editor=document.querySelector('.rxForm')
function applyPlan(section,item){
 const version=Number(section.querySelector('.planCard')?.dataset.version||0)
 if(!editor&&item.count!=null)document.querySelector('main>.statGrid b').textContent=item.count
 if(item.version<=version)return
 section.querySelector('.currentPlan').innerHTML=item.card
 const start=section.querySelector('.startPlan')
 if(start){
  start.reset()
  start.elements.version.value=item.version
  start.querySelectorAll('input[type=range]').forEach(el=>el.dispatchEvent(new Event('input')))
  start.elements.demo?.onchange()
 }
 section.querySelector('.planNotice').textContent=editor?'Prescription sent · Plan #'+item.version:running?'New prescription received. Finish this set to start the new plan.':'New prescription received. Your next exercise is ready.'
}
if(editor){
 const f=editor.elements,move=f.primary,notice=editor.querySelector('.rxStatus')
 function preview(){
  const name=move.selectedOptions[0].textContent
  editor.querySelector('.preview').textContent=f.patient.value+'  ·  '+name+'  ·  '+f.reps.value+' reps  ·  '+f.tempo.value+' s each  ·  '+(move.value==='reach'?'Shoulder '+f.target.value*.75+'°, elbow '+f.target.value+'°, wrist '+f.target.value*.5+'°, fingers '+(f.target.value*65/48).toFixed(1)+'°':f.target.value+(move.value==='palm'?' relative pressure':'°'))
 }
 move.onchange=()=>{
  const palm=move.value==='palm',whole=move.value==='reach'
  f.name.value=move.selectedOptions[0].textContent;f.category.value=move.value
  f.target.value=move.selectedOptions[0].dataset.target
  f.target.min=palm?'0.01':'1';f.target.max=palm?'1':move.value==='rotation'||move.value==='shoulder'||move.value==='wrist'?'90':'180'
  if(whole)f.target.max='60'
  editor.querySelector('.targetLabel').textContent=whole?'Elbow target · linked joints':palm?'Relative pressure':'Target (degrees)'
  f.tempo.value=whole?'2.6':'2'
  preview()
 }
 editor.oninput=()=>{notice.textContent='';preview()}
 move.onchange()
 const defaults=JSON.parse(editor.dataset.defaults)
 for(const [k,v] of Object.entries(defaults))f[k].value=v
 preview()
 spaces.forEach(section=>section.querySelector('.assign').onclick=()=>{
  document.querySelector('#manage').open=true;f.patient.value=section.dataset.person
  notice.textContent='';preview();move.focus();editor.scrollIntoView({block:'center'})
 })
 editor.onsubmit=async ev=>{
  ev.preventDefault()
  const btn=editor.querySelector('button'),patient=f.patient.value
  btn.disabled=true;notice.textContent='Sending…'
  try{
   const res=await fetch('/prescribe',{method:'POST',body:new URLSearchParams(new FormData(editor)),headers:{Accept:'application/json'}})
   if(!res.ok)throw Error('Check the settings, exercise target and instructions.')
   const item=await res.json()
   applyPlan(spaces.find(s=>s.dataset.person===patient),item)
   notice.textContent='Sent to '+patient+' · Plan #'+item.version+' is ready on the patient dashboard.'
  }catch(err){notice.textContent='Delivery could not be confirmed. '+err.message}
  finally{btn.disabled=false}
 }
}
function bindStart(section){
 const start=section.querySelector('.startPlan')
 if(start)languageControl(start,start.querySelector('.beginPlan'))
 if(start)start.onsubmit=async event=>{
  event.preventDefault()
  const submit=start.querySelector('button')
  if(submit.disabled)return
  submit.disabled=true
  section.querySelectorAll('.studio').forEach(v=>v.dispatchEvent(new Event('stopReplay')))
  const voice=new Audio()
  voice.src=startTone()
  voice.play().catch(()=>{})
  try{
   const response=await fetch(start.action,{method:'POST',body:new URLSearchParams(new FormData(start))})
   if(!response.ok)throw Error()
   const doc=new DOMParser().parseFromString(await response.text(),'text/html')
   if(!doc.querySelector('.studio[data-live="1"]'))return location.replace('/')
   swapExercise(section,doc,{voice})
  }catch{
   submit.disabled=false
   section.querySelector('.planNotice').textContent='Could not confirm the start. Refresh to check the session before trying again.'
  }
 }
 if(start?.elements.demo)start.elements.demo.onchange=()=>{start.querySelector('button').textContent=start.elements.demo.value?'Start practice session':'Start prescribed exercise'}
}
spaces.forEach(bindStart)
function swapExercise(section,doc,options){
 const fresh=doc.querySelector('.workspace')
 if(!fresh)return location.replace('/')
 const conversation=section.querySelector('.messages')
 if(conversation)fresh.querySelector('.messages')?.replaceWith(conversation)
 section.replaceWith(fresh);spaces[spaces.indexOf(section)]=fresh
 document.querySelector('main>.statGrid').replaceWith(doc.querySelector('main>.statGrid'))
 running=fresh.querySelector('.studio[data-live="1"]')
 fresh.querySelectorAll('.studio').forEach(view=>{
  const audio=view.querySelector('.spoken audio')
  if(options.summary&&audio&&view.dataset.session===options.sid){
   for(const attr of audio.attributes)options.summary.setAttribute(attr.name,attr.value)
   audio.replaceWith(options.summary)
   setup(view,{summary:options.summary})
  }else setup(view,view===running?options:{})
 })
 setupMenu(fresh);buildTrends(fresh.querySelector('.trendHost'));bindStart(fresh)
 ;(running||fresh.querySelector('.sessionRecord[open] .studio'))?.scrollIntoView({block:'start',behavior:'instant'})
}
function startTone(){
 // A short audible chime, played directly in the Start gesture.
 const n=1600,bytes=new Uint8Array(44+n*2),v=new DataView(bytes.buffer)
 const tag=(i,s)=>bytes.set(new TextEncoder().encode(s),i)
 tag(0,'RIFF');v.setUint32(4,36+n*2,true);tag(8,'WAVEfmt ');v.setUint32(16,16,true)
 v.setUint16(20,1,true);v.setUint16(22,1,true);v.setUint32(24,8000,true);v.setUint32(28,16000,true)
 v.setUint16(32,2,true);v.setUint16(34,16,true);tag(36,'data');v.setUint32(40,n*2,true)
 for(let i=0;i<n;i++)v.setInt16(44+i*2,6800*Math.sin(2*Math.PI*660*i/8000)*Math.sin(Math.PI*i/n),true)
 return 'data:audio/wav;base64,'+btoa(String.fromCharCode(...bytes))
}
async function syncDashboard(){
 try{
  const res=await fetch('/updates'+location.search,{cache:'no-store'})
  if(!res.ok)return
  for(const item of await res.json()){
   const section=spaces.find(s=>s.dataset.person===item.patient)
   if(!section)continue
   applyPlan(section,item)
   showThread(item)
   const showingLive=Number(section.querySelector('.studio[data-live="1"]')?.dataset.session||0)
   const liveChanged=item.active!=null&&item.active!==showingLive
   if(editor&&(liveChanged||item.last>Number(section.querySelector('.sessionRecord')?.dataset.sid||0))){
    const response=await fetch('/'+location.search,{cache:'no-store'})
    if(!response.ok)continue
    const doc=new DOMParser().parseFromString(await response.text(),'text/html')
    const fresh=[...doc.querySelectorAll('.workspace')].find(s=>s.dataset.person===item.patient)
    if(!fresh)continue
    const conversation=section.querySelector('.messages')
    if(conversation)fresh.querySelector('.messages').replaceWith(conversation)
    section.querySelectorAll('.studio').forEach(view=>view.dispatchEvent(new Event('stopReplay')))
    section.replaceWith(fresh);spaces[spaces.indexOf(section)]=fresh
    document.querySelector('main>.statGrid').replaceWith(doc.querySelector('main>.statGrid'))
    fresh.querySelectorAll('.studio').forEach(setup)
    setupMenu(fresh);buildTrends(fresh.querySelector('.trendHost'))
    if(liveChanged&&!document.querySelector('#manage[open], .messages[open]')){
     fresh.querySelector('.studio[data-live="1"], .sessionRecord[open]')?.scrollIntoView({block:'start'})
    }
    fresh.querySelector('.assign').onclick=()=>{document.querySelector('#manage').open=true;editor.elements.patient.value=item.patient;editor.dispatchEvent(new Event('input'));editor.scrollIntoView()}
   }
  }
 }catch(e){console.warn('Dashboard refresh failed',e)}
 finally{setTimeout(syncDashboard,editor?1200:3000)}
}
if(spaces.length)syncDashboard()
function showThread(item){
 const panel=document.querySelector('.messages')
 if(!panel)return
 const thread=panel.querySelector('.thread')
 if(thread.dataset.snapshot!==item.thread){
  thread.innerHTML=item.thread
  thread.dataset.snapshot=item.thread
  thread.scrollTop=thread.scrollHeight
 }
 const current=panel.querySelector('[name=patient]').value
 const waiting=item.pending.includes(current)
 panel.querySelector('.badge').textContent=waiting?(editor?'Reply requested':'Awaiting reply'):thread.querySelector('.bubble')?(editor?'Replied':'Clinician replied'):''
 if(rosterMenu){
  for(const opt of rosterMenu.options){
   opt.dataset.original??=opt.textContent
   opt.textContent=opt.dataset.original+(item.pending.includes(opt.value)?' · Reply requested':'')
  }
  let inbox=document.querySelector('.inbox')
  if(!inbox){inbox=document.createElement('div');inbox.className='inbox';document.querySelector('.roster').after(inbox)}
  inbox.replaceChildren()
  for(const patient of item.pending){
   const link=document.createElement('a')
   link.href='/?patient='+encodeURIComponent(patient)+'#messages'
   link.textContent='Reply to '+patient
   inbox.append(link)
  }
 }
}
const chatPanel=document.querySelector('.messages')
if(chatPanel){
 if(location.hash==='#messages')chatPanel.open=true
 chatPanel.ontoggle=()=>{const log=chatPanel.querySelector('.thread');log.scrollTop=log.scrollHeight}
 const revise=chatPanel.querySelector('.revise')
 if(revise)revise.onclick=()=>document.querySelector('.assign').click()
 const form=chatPanel.querySelector('form')
 form.onsubmit=async e=>{
  e.preventDefault()
  const status=form.querySelector('output'),send=form.querySelector('[type=submit]'),body=form.elements.body
  if(!body.value.trim()){status.textContent='Enter a message first.';return}
  send.disabled=true;status.textContent='Sending…'
  const payload=new URLSearchParams(new FormData(form))
  try{
   const res=await fetch('/message',{method:'POST',body:payload})
   if(!res.ok)throw Error()
   showThread(await res.json())
   if(body.value===payload.get('body'))body.value=''
   status.textContent='Message sent'
  }catch{status.textContent='Could not confirm delivery. Check the conversation before trying again.'}
  finally{send.disabled=false}
 }
}

// Keep the server-rendered form and its normal submission and validation.
function styleSignIn(form){
 const shell=form.closest('.appShell'),main=form.closest('main')
 shell.classList.add('signInShell')
 document.title='Sign in · Rehab Monitor'
 const rail=shell.querySelector('.rail')
 rail.innerHTML=`<div class="welcomeBrand"><svg width="40" height="40" viewBox="0 0 40 40" aria-hidden="true"><rect width="40" height="40" rx="13" fill="#aceddc"/><path d="M6 21h7l4-10 6 18 4-8h7" fill="none" stroke="#11434a" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/></svg> Rehab Monitor</div>
 <div class="welcomeText"><h1>One movement<br>at a time.</h1><p>Guided exercises, spoken feedback and a clear view of your progress.</p></div>
 <svg class="welcomeArt" viewBox="0 0 520 330" aria-hidden="true">
 <circle cx="373" cy="135" r="125" fill="none" stroke="#86c4bc" opacity=".3"/><circle cx="373" cy="135" r="94" fill="none" stroke="#86c4bc" opacity=".5"/>
 <circle cx="373" cy="135" r="65" fill="#ffce88"/>
 <path d="M0 170 Q90 68 207 145 T520 110V330H0" fill="#559f99"/>
 <path d="M0 220 Q160 236 290 164 T520 200V330H0" fill="#247c79"/>
 <path d="M0 168 Q90 158 254 240 T520 193V330H0" fill="#10565c"/>
 <path d="M0 307 C170 322 216 226 307 238 S443 263 520 231V330H0" fill="#0d404c"/>
 <path d="M105 335 C370 215 90 248 266 190 S303 157 369 142" fill="none" stroke="#caf4df" stroke-width="4" stroke-linecap="round"/>
 <g fill="#f6ffef" stroke="#146863" stroke-width="4"><circle cx="209" cy="275" r="8"/><circle cx="223" cy="208" r="8"/><circle cx="369" cy="142" r="9"/></g></svg>`
 main.querySelector('h2').remove()
 form.insertAdjacentHTML('afterbegin','<h2>Welcome back</h2><p>Sign in to your patient or clinician dashboard.</p>')
 const user=form.elements.name,pass=form.elements.password
 user.autocomplete='username';user.autocapitalize='none';user.spellcheck=false
 pass.autocomplete='current-password'
 const wrap=document.createElement('div'),toggle=document.createElement('button')
 wrap.className='passField';pass.after(wrap);wrap.append(pass,toggle)
 toggle.type='button';toggle.textContent='Show';toggle.setAttribute('aria-label','Show password')
 toggle.onclick=()=>{
  pass.type=pass.type==='password'?'text':'password'
  toggle.textContent=pass.type==='text'?'Hide':'Show'
  toggle.setAttribute('aria-label',toggle.textContent+' password')
 }
 form.lastElementChild.className='signSubmit'
 form.addEventListener('submit',async event=>{
  event.preventDefault()
  const submit=form.querySelector('.signSubmit')
  if(submit.disabled)return
  submit.disabled=true;submit.textContent='Signing in…'
  form.querySelector('[role=alert]')?.remove()
  try{
   const response=await fetch(form.action,{method:'POST',body:new URLSearchParams(new FormData(form))})
   if(response.ok&&response.redirected){location.replace(response.url);return}
   if(response.status!==403)throw Error()
   submit.insertAdjacentHTML('beforebegin','<div role="alert">Check your username and password and try again.</div>')
   pass.focus();pass.select()
  }catch{submit.insertAdjacentHTML('beforebegin','<div role="alert">Could not connect. Please try again.</div>')}
  submit.disabled=false;submit.textContent='Sign in'
 })
}
const signInForm=document.querySelector('form[action="/login"]')
if(signInForm)styleSignIn(signInForm)

async function patientGraphs(el,meta){
 const record=el.closest('.sessionRecord')
 if(!record||record.querySelector('.plainGraphs'))return
 const panel=document.createElement('div')
 panel.className='plainGraphs'
 el.querySelector('.cueBox').after(panel)
 panel.textContent='Loading your session graphs…'
 try{
  const response=await fetch('/report/'+el.dataset.session)
  if(!response.ok)throw Error()
  const report=await response.json()
  const palm=meta.primary==='palm'
  const movement=palm?'Palm pressure':meta.coordinated?'Elbow movement during reach':'Movement range'
  const configs=[
   ['range',movement,palm?'Pressure was lighter than planned.':'Your movement stopped short of the goal.',palm?'Pressure was stronger than planned.':'Your movement went past the goal.',palm?'Pressure was in the goal range.':'You moved within the goal range.',palm?' relative units':'°'],
   ['tempo','Time per repetition','You moved too quickly.','You moved more slowly than planned.','Your pace matched the plan.',' sec'],
   ['count','Repetitions','You finished fewer repetitions than planned.','You completed extra repetitions.','You completed the full set.','']
  ]
  panel.innerHTML='<h3>How this set went</h3><p>The bars compare your average movement, time per repetition and total repetitions with the plan for this session.</p><div class="barLegend"><span>You</span><span>Goal</span></div><div class="barCards"></div>'
  for(const [key,title,low,high,met,unit] of configs){
   const m=report.metrics.find(item=>item.metric===key)
   const card=document.createElement('div')
   panel.lastElementChild.append(card)
   card.innerHTML='<h4>'+title+'</h4>'
   if(!m?.valid||!Number.isFinite(m.measured)||!(m.target>0)){
    card.insertAdjacentHTML('beforeend','<p>There weren’t enough reliable readings to compare this with your goal.</p>')
    continue
   }
   const max=Math.max(m.measured,m.target)
   for(const [label,value] of [['You',m.measured],['Goal',m.target]]){
    const amount=Number(value.toFixed(palm&&key==='range'?3:2))
    card.insertAdjacentHTML('beforeend','<div class="barRow"><span>'+label+'</span><b>'+amount+unit+'</b></div><div class="barTrack" aria-hidden="true"><i style="width:'+100*value/max+'%"></i></div>')
   }
   const ok=m.status==='met'
   card.insertAdjacentHTML('beforeend','<p class="'+(ok?'metGoal':'adjustGoal')+'">'+(ok?met:m.measured<m.target?low:high)+'</p>')
  }
  record.querySelectorAll(':scope > p').forEach(p=>{if(/^(Range versus target|Baseline comparison)/.test(p.textContent))p.hidden=true})
 }catch{panel.textContent='Session graphs could not load. ';const retry=document.createElement('button');retry.textContent='Try again';retry.onclick=()=>{panel.remove();patientGraphs(el,meta)};panel.append(retry)}
}

function prepareReview(record){
 const studio=record.querySelector('.studio')
 if(!studio||record.querySelector('.analysisDrawer'))return
 const drawer=document.createElement('dialog')
 drawer.className='analysisDrawer'
 drawer.setAttribute('aria-label','Technical assessment')
 drawer.innerHTML='<div class="drawerTop"><h3>Technical assessment</h3><button type="button">Close ×</button></div><p class="drawerVisit"></p>'
 drawer.querySelector('.drawerVisit').textContent=record.dataset.name+' · '+record.dataset.visit
 // The server places the technical report after the recording and plan comparison.
 const first=record.querySelector(':scope > .compare,:scope > .reachReport,:scope > .origin,:scope > .modelInfo')
 if(!first)return
 let node=first
 while(node){
  const next=node.nextElementSibling
  if(!node.matches('.across'))drawer.append(node)
  node=next
 }
 const toggle=document.createElement('button')
 toggle.type='button';toggle.className='technicalButton'
 toggle.innerHTML='<span aria-hidden="true">☰</span> Technical details'
 toggle.setAttribute('aria-haspopup','dialog')
 toggle.onclick=()=>{drawer.showModal();drawer.scrollTop=0}
 drawer.querySelector('button').onclick=()=>drawer.close()
 drawer.onclick=e=>{if(e.target===drawer&&e.clientX<drawer.getBoundingClientRect().left)drawer.close()}
 const coach=record.querySelector('.coach h3')
 if(coach){coach.textContent='Feedback shared with the patient';coach.append(toggle)}
 else studio.before(toggle)
 record.append(drawer)
}
