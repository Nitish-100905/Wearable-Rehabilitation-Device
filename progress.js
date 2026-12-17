function buildTrends(host){
 const data=JSON.parse(host.dataset.rows)
 if(!data.length){host.textContent='Complete a session with reliable readings to see your progress.';return}
 const section=host.closest('.workspace')
 host.innerHTML='<div class="trendTop"><h3>Cross-session trends</h3><label>Exercise history<select></select></label><label>Measure<select></select></label></div><div class="trendSummary"></div><div class="plotWrap"></div><p class="chartNote"></p><div class="detailPoint" aria-live="polite"></div>'
 const [group,metric]=host.querySelectorAll('select')
 const patient=!!document.querySelector('.accountBar.patient')
 if(patient){
  host.querySelector('h3').textContent='Your progress over time'
  host.querySelector('.trendTop').insertAdjacentHTML('afterend','<p>Each dot is one session. The dashed line shows the goal for that day. Closer to the line means closer to your goal, even when your plan changes.</p>')
 }
 const groups=new Map()
 for(const row of data){
   const context=JSON.stringify(row.context)
   for(const [k,label] of [[context,'All exercises'],[context+row.key,row.name],[context+'#'+row.rx,row.name+' · Plan '+row.rx]]){
    if(!groups.has(k))groups.set(k,{label,rows:[]})
    groups.get(k).rows.push(row)
   }
 }
 const choices=[...groups.entries()].filter(([k,g])=>!k.includes(']#')||groups.get(JSON.stringify(g.rows[0].context)+g.rows[0].key).rows.length!==g.rows.length)
 for(const [key,g] of choices)group.add(new Option(g.label+' ('+g.rows.length+')',key))
 group.value=JSON.stringify(data.at(-1).context)
 const metrics={rangePct:['Movement vs target','%',1],pacePct:['Time vs target','%',1],completion:['Reps vs target','%',0],span:['Movement span','°',2],duration:['Cycle duration',' s',2],reps:['Repetitions','',0],sd:['Span standard deviation','°',3],chest:['Chest speed','°/s',2]}
 if(patient){
  for(const key of Object.keys(metrics))if(!['rangePct','pacePct','completion'].includes(key))delete metrics[key]
  metrics.rangePct[0]='How far you moved'
  metrics.pacePct[0]='Time for each repetition'
  metrics.completion[0]='Repetitions completed'
  if(data.at(-1).key==='palm')metrics.rangePct[0]='Palm pressure'
 }
 function options(){
  const prev=metric.value,rows=groups.get(group.value).rows
  const same=rows.every(r=>r.key===rows[0].key),one=rows.every(r=>r.rx===rows[0].rx)
  metric.replaceChildren()
  for(const [key,[label]] of Object.entries(metrics)){
   if(!same&&['span','sd'].includes(key)||!one&&key==='dtw')continue
   metric.add(new Option(label,key))
  }
  if([...metric.options].some(o=>o.value===prev))metric.value=prev
  render()
 }
 function render(){
  const all=groups.get(group.value).rows,k=metric.value,rows=all.filter(r=>Number.isFinite(r[k]))
  const [label,u,digits]=metrics[k],unit=rows[0]?.key==='palm'&&u==='°'?' rel.':u
  const summary=host.querySelector('.trendSummary'),plot=host.querySelector('.plotWrap'),note=host.querySelector('.chartNote'),detail=host.querySelector('.detailPoint')
  plot.replaceChildren();detail.replaceChildren();note.textContent=''
  if(!rows.length){summary.textContent='No reliable readings for this measure.';return}
  const fmt=v=>v.toFixed(digits)+unit,values=rows.map(r=>r[k]),n=values.length,latest=values.at(-1),delta=latest-values[0]
  summary.textContent='Latest '+fmt(latest)+'   ·   '+(n===1?'Baseline · Record another set to compare':n+' sessions   ·   '+(delta.toFixed(digits)==0?'No change at this precision':(delta>0?'+':'')+delta.toFixed(digits)+(unit==='%'?' percentage points':unit)+' since '+rows[0].visit))
  if(k==='rangePct'&&n>=3&&rows.slice(-3).every(r=>r.rx===rows.at(-1).rx)){
   const [a,b,c]=values.slice(-3).map(v=>Math.abs(v-100))
   if(b-a>3&&c-b>3)summary.textContent='Farther from target in two consecutive sets · Latest '+fmt(latest)+' · Previous '+fmt(values.at(-2))
   if(a-b>3&&b-c>3)summary.textContent='Closer to target in two consecutive sets · Latest '+fmt(latest)+' · Previous '+fmt(values.at(-2))
  }
  const goal=unit==='%'?100:null
  const lo=Math.min(...values,goal??Infinity),hi=Math.max(...values,goal??-Infinity),pad=Math.max((hi-lo)*.18,Math.abs(hi)*.02,10**-digits)
  const min=Math.max(0,lo-pad),max=hi+pad,w=Math.max(620,130+82*n),y=v=>175-(v-min)/(max-min)*142,x=i=>n===1?w/2:82+(w-130)*i/(n-1)
  let svg='<svg role="group" aria-label="'+label+' by session" viewBox="0 0 '+w+' 240" style="min-width:'+w+'px">'
  for(let i=0;i<=3;i++){
   const v=min+(max-min)*i/3
   svg+='<path d="M72 '+y(v)+'H'+(w-20)+'" stroke="#d8e5ec"/><text x="62" y="'+(y(v)+4)+'" text-anchor="end">'+v.toFixed(Math.max(1,digits))+'</text>'
  }
  if(goal!==null)svg+='<path d="M72 '+y(goal)+'H'+(w-20)+'" stroke="#b86814" stroke-dasharray="6 4" stroke-width="2"/>'
  const points=values.map((v,i)=>x(i)+','+y(v)).join(' ')
  svg+='<polyline points="'+points+'" fill="none" stroke="#00877e" stroke-width="3" stroke-linejoin="round"/>'
  rows.forEach((r,i)=>{
   svg+='<g tabindex="0" role="button" aria-label="'+r.visit+' '+fmt(r[k])+'"><rect x="'+(x(i)-30)+'" y="2" width="60" height="215" fill="transparent"/><circle cx="'+x(i)+'" cy="'+y(r[k])+'" r="7"/><text x="'+x(i)+'" y="'+(y(r[k])-14)+'">'+fmt(r[k])+'</text><text x="'+x(i)+'" y="203">'+r.visit.slice(0,6)+'</text><text x="'+x(i)+'" y="220">'+r.visit.slice(-8)+'</text></g>'
  })
  plot.innerHTML=svg+'</svg>'
  note.textContent=(goal===null?'':'Dashed line = prescribed target (100%). ')+(group.value.endsWith(']')?'Each session uses its own exercise plan. ':'')+(rows.some(r=>r.key==='reach')&&['rangePct','span','sd'].includes(k)?'Reach and grasp uses elbow span. ':'')+'Select a point for details.'+(n<all.length?' Missing readings omitted.':'')
  if(patient)note.textContent=({rangePct:'Below the line means less movement or pressure than planned. Above means more.',pacePct:'Below the line means you moved faster than planned. Above means you moved more slowly.',completion:'Below the line means fewer repetitions than planned. Above means extra repetitions.'})[k]+' Select a dot to review that session.'
  const marks=plot.querySelectorAll('g')
  function pick(i){
   marks.forEach((g,j)=>g.classList.toggle('picked',i===j))
   const row=rows[i]
   detail.textContent=row.visit+' · '+row.name+' · Plan '+row.rx+' · '+fmt(row[k])+' '
   const btn=document.createElement('button');btn.textContent='Review session'
   btn.onclick=()=>{const menu=section.querySelector('.reviewTitle select');menu.value=String(row.id);menu.onchange();section.querySelector('.reviewTitle').scrollIntoView()}
   detail.append(btn)
  }
  marks.forEach((g,i)=>{g.onclick=()=>pick(i);g.onfocus=()=>pick(i);g.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();pick(i)}}})
  pick(n-1);plot.scrollLeft=plot.scrollWidth
 }
 group.onchange=options;metric.onchange=render;options()
}
document.querySelectorAll('.trendHost').forEach(buildTrends)
