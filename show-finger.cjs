const { chromium }=require('playwright')
async function refresh(page){
 for(let i=0;i<4;i++){
  try{await page.goto('http://127.0.0.1:8765/?patient=Patient%208',{waitUntil:'domcontentloaded'});await page.waitForSelector('.accountBar',{timeout:1500});return}
  catch(e){console.log('Retry dashboard',e.message);await page.waitForTimeout(300)}
 }
}
async function dashboard(role,x){
 const browser=await chromium.launch({channel:'chrome',headless:false,ignoreDefaultArgs:['--mute-audio'],args:['--window-size=768,864','--window-position='+x+',0','--autoplay-policy=no-user-gesture-required','--disable-background-timer-throttling']})
 const page=await browser.newPage({viewport:null})
 page.on('pageerror',e=>console.error(e.message))
 page.setDefaultTimeout(45000)
 await page.goto('http://'+(x?'127.0.0.1':'localhost')+':8765/')
 await page.fill('[name=name]',role==='patient'?(process.env.PATIENT_NAME||'Patient 8'):'Clinician')
 await page.fill('[name=password]',process.env[role.toUpperCase()+'_PASSWORD'])
 await page.locator('form[action="/login"] button').click()
 await page.waitForSelector('.accountBar')
 console.log(role,'signed in')
 return page
}
async function focus(page,sel){
 await page.waitForSelector(sel)
 await page.addStyleTag({content:'html{scroll-behavior:auto!important;zoom:.80} .rail{position:static!important} .studio .studioGrid{grid-template-columns:minmax(0,1.2fr) minmax(0,1fr)!important} .studioGrid>div{padding:7px!important} .cueBox p{font-size:19px!important} .reachReport{margin-top:0}'})
 await page.locator(sel).first().evaluate(el=>el.scrollIntoView({behavior:'instant',block:'start'}))
}
;(async()=>{
 const [p,c]=await Promise.all([dashboard('patient',0),dashboard('clinician',768)])
 const align=async(t,sel)=>t.locator(sel).first().evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}))
 const live='.studio[data-live="1"]'
 await refresh(c)
 await c.locator('.workspace[data-person="Patient 8"]').waitFor()
 if(await c.inputValue('#roster')!=='Patient 8')throw Error('Wrong person')
 for(let i=await p.locator('.sessionRecord').count()-6;i<3;i++){
  const goal=[37,44,50][i],amp=[101,102,103][i]
  const note='Bend your index finger toward the '+goal+'° goal. Keep your chest steady. Keep the other fingers relaxed. Repeat six times at a steady pace.'
  if(!await p.locator(live).count()){
   const current=await c.locator('.rxForm [name=target]').inputValue()
   if(Number(current)!==goal){
    if(Number(current)!==[50,37,44][i])throw Error('Plan changed')
    await c.locator('.assign').click()
    await align(c,'.rxForm')
    await align(p,'.workspace')
    await c.locator('.rxForm [name=target]').fill(String(goal))
    await c.locator('.rxForm [name=instructions]').fill(note)
    await c.waitForTimeout(1200)
    await c.locator('.rxForm button').click()
    await c.locator('.rxStatus').filter({hasText:'Sent to Patient 8'}).waitFor()
   }
   await p.locator('.planCard').getByText(note,{exact:true}).waitFor()
   console.log('Delivered',goal,await p.inputValue('[name=version]'))
   await p.waitForTimeout(1600)
   await p.locator('[name=amplitude]').evaluate((el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))},amp)
   await p.locator('[name=speed]').evaluate(el=>{el.value=92;el.dispatchEvent(new Event('input',{bubbles:true}))})
   await p.locator('.beginPlan').click()
  }
  await p.waitForSelector(live)
  const id=await p.locator(live).getAttribute('data-session')
  await refresh(c)
  await Promise.all([p,c].map(async(t,j)=>{
    await t.waitForSelector(live,{timeout:30000})
    await t.addStyleTag({content:'html{scroll-behavior:auto!important}.studio .studioGrid{grid-template-columns:1.2fr 1fr!important}.studio .studioGrid>div{padding:8px}.studio[data-live="1"] header:before{content:"'+(j?'Clinician · Patient 8':'Patient 8')+'   /   ";color:#183b4b}'})
    await align(t,live)
  }))
  console.log('Live on both',id)
  await p.waitForFunction(()=>document.querySelector('.studio[data-live="1"] .numbers')?.innerText.includes('1 / 6'))
  await p.waitForTimeout(980)
  console.log(await p.locator(live+' .numbers').innerText())
  await Promise.all([p,c].map((t,j)=>t.locator(live).screenshot({path:'finger-'+goal+'-'+j+'.png'})))
  await p.waitForSelector('.sessionRecord[data-sid="'+id+'"][open]',{timeout:25000})
  await refresh(c)
  const panel='.sessionRecord[open] .across'
  for(const t of [p,c])await align(t,panel)
  const r=await c.evaluate(async id=>(await fetch('/report/'+id)).json(),id)
  console.log('Saved',id,r.metrics.map(m=>[m.measured,m.target,m.status]),r.across_plans?.delta,r.across_plans?.steady)
  if(!r.across_plans?.improved || r.metrics[0].target!==goal)throw Error('Review before next progression')
  await c.locator(panel).screenshot({path:'finger-comparison-'+goal+'.png'})
  await p.waitForTimeout(3500)
 }
 await p.locator('.sessionRecord[open] .studio .play').click()
 await align(p,'.sessionRecord[open] .studio')
 console.log('Complete')
})().catch(console.error)
