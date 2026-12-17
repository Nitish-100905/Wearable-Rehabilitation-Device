const { chromium }=require('playwright')
async function refresh(page){
 for(let i=0;i<4;i++){
  try{await page.goto('http://127.0.0.1:8765/',{waitUntil:'domcontentloaded'});await page.waitForSelector('.accountBar',{timeout:1500});return}
  catch(e){console.log('Retry dashboard',e.message);await page.waitForTimeout(300)}
 }
}
async function dashboard(role,x){
 const browser=await chromium.launch({channel:'chrome',headless:false,ignoreDefaultArgs:['--mute-audio'],args:['--window-size=768,864','--window-position='+x+',0','--autoplay-policy=no-user-gesture-required','--disable-background-timer-throttling']})
 const page=await browser.newPage({viewport:null})
 page.on('pageerror',e=>console.error(e.message))
 page.setDefaultTimeout(15000)
 await page.goto('http://'+(x?'127.0.0.1':'localhost')+':8765/')
 await page.fill('[name=name]',role==='patient'?(process.env.PATIENT_NAME||'Patient 1'):'Clinician')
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
 const live='.studio[data-live="1"]'
 const sets=[[104,92,0],[76,115,12],[52,151,72]]
 for(let i=await p.locator('.sessionRecord').count()-6;i<3;i++){
  if(!await p.locator(live).count()){
   await p.locator('.startPlan summary').click()
   for(const [k,v] of [['amplitude',sets[i][0]],['speed',sets[i][1]],['compensation',sets[i][2]]]){
    await p.locator('[name='+k+']').evaluate((el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))},v)
   }
   await p.locator('.beginPlan').click()
  }
  await p.waitForSelector(live)
  const id=await p.locator(live).getAttribute('data-session')
  await refresh(c)
  for(const [t,role] of [[p,'Patient 1 · Elbow flexion'],[c,'Clinician · Patient 1 · Elbow flexion']]){
   await t.waitForSelector(live)
   await t.addStyleTag({content:'html{scroll-behavior:auto!important} .rail{position:static!important}.studio .studioGrid{grid-template-columns:1.12fr 1fr!important} .studio .studioGrid>div{padding:8px} .cueBox p{font-size:17px;margin:5px 0}.studio header{padding:9px 0}.studio .sensorKey{gap:7px;font-size:13px}.studio[data-live="1"] header:before{content:"'+role+'   /   ";color:#123a4f}'})
   await t.locator(live).evaluate(el=>el.scrollIntoView({behavior:'instant'}))
  }
  console.log('Live on both',id)
  if(!i){await p.waitForTimeout(2850);await p.locator(live).screenshot({path:'decline-patient-1.png'})}
  if(i>0){
   await p.locator(live+' .cueBox:visible').waitFor({timeout:5500})
   await p.waitForTimeout(560)
   console.log(await p.locator(live+' .cueBox p').innerText(),await p.locator(live+' .cueBox').getAttribute('data-audio'))
   await Promise.all([p,c].map((t,j)=>t.locator(live).screenshot({path:'decline-'+(j?'clinician':'patient')+'-'+(i+1)+'.png'})))
  }
  await p.waitForSelector('.sessionRecord[data-sid="'+id+'"][open]',{timeout:35000})
  await refresh(c)
  console.log('Saved',id,await c.locator('.sessionRecord[open] .coach>p').first().innerText())
  await c.locator('.trendHost').evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
  await p.locator('.sessionRecord[open] .coach').evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}))
  console.log(await c.locator('.trendSummary').innerText())
  await p.waitForTimeout(2700)
 }

 await c.locator('.trendHost').screenshot({path:'decline-final.png'})
 await p.locator('.messages summary').click()
 const text='My elbow bend got shorter in each of my last three sets. In the last one I moved faster and my chest moved too. Could you review the three sets and let me know whether to change my exercise plan?'
 const field=p.locator('.messages textarea')
 await field.focus()
 await p.locator('.messages').evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
 if(!await p.locator('.thread').getByText(text).count()){
  await field.pressSequentially(text,{delay:24})
  await p.locator('.messages [type=submit]').click()
 }
 await c.locator('.inbox a').filter({hasText:'Reply to Patient 1'}).first().waitFor()
 await c.locator('.messages summary').click()
 await c.locator('.thread').getByText(text).waitFor()
 await c.locator('.messages').evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}))
 await c.locator('.messages').screenshot({path:'decline-inbox.png'})
 await p.locator('.messages').screenshot({path:'decline-sent.png'})
 await p.locator('.trendHost').evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
 console.log('Delivered',await c.locator('.messages .badge').textContent())
})().catch(e=>console.error(e))
