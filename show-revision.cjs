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
 const reply="Thanks for telling me. Your last three bends got shorter, and the last set was faster with more chest movement. For the next practice set, I’m changing the goal to a smaller bend and a slower pace. We’ll review how it went after three repetitions."
 const note="Bend and straighten your elbow slowly. Take three seconds for each repetition and keep your chest steady. Stop after three bends."
 const align=async(t,sel)=>t.locator(sel).first().evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}))
 for(const t of [p,c]){
  await t.locator('.messages summary').click()
  await align(t,'.messages')
 }
 if(await c.inputValue('#roster')!=='Patient 1')throw Error('wrong patient')
 if(!await c.locator('.thread').getByText('My elbow bend got shorter',{exact:false}).count()) throw Error('missing request')
 if(!await c.locator('.thread').getByText(reply,{exact:true}).count()){
  if(await c.locator('.planCard').getAttribute('data-version')!=='7')throw Error('changed plan')
  await c.locator('.messages textarea').pressSequentially(reply,{delay:21})
  await c.locator('.messages [type=submit]').click()
 }
 await p.locator('.thread').getByText(reply,{exact:true}).waitFor()
 console.log('Patient received clinician reply',await p.locator('.messages .badge').innerText())
 await p.locator('.messages').screenshot({path:'revision-reply.png'})
 await c.locator('.revise').click()
 await align(c,'.rxForm')
 await align(p,'.workspace')
 if(await c.locator('.planCard').getAttribute('data-version')==='7'){
  for(const [key,value] of [['target','35'],['reps','3'],['tempo','3'],['instructions',note]]){
   await c.locator('.rxForm [name='+key+']').fill(value)
   await c.waitForTimeout(700)
  }
  await c.locator('.rxForm button').scrollIntoViewIfNeeded()
  await c.locator('.rxForm button').click()
  await c.locator('.rxStatus').filter({hasText:'Sent to Patient 1'}).waitFor()
 }
 await p.locator('.planCard').getByText(note,{exact:true}).waitFor()
 const version=await p.locator('.planCard').getAttribute('data-version')
 if(await p.inputValue('[name=version]')!==version)throw Error('wrong version')
 console.log('Patient received plan',version,await p.locator('.planCard').innerText())
 await p.locator('.messages summary').click()
 await align(p,'.workspace')
 await p.screenshot({path:'revision-plan.png'})
 await p.waitForTimeout(3500)
 const live='.studio[data-live="1"]'
 if(!await p.locator(live).count()&&await p.locator('.sessionRecord').count()===9)await p.locator('.beginPlan').click()
 if(await p.locator(live).count()){
  const id=await p.locator(live).getAttribute('data-session')
  await refresh(c)
  await Promise.all([p,c].map(async(t,j)=>{
   await t.waitForSelector(live)
   await t.addStyleTag({content:'html{scroll-behavior:auto!important}.studio .studioGrid{grid-template-columns:1.2fr 1fr!important}.studio .studioGrid>div{padding:8px}.studio[data-live="1"] header:before{content:"'+(j?'Clinician · Patient 1':'Patient 1')+'   /   ";color:#183b4b}'})
   await align(t,'.currentPlan')
  }))
  console.log('Live on both',id)
  await p.waitForFunction(()=>document.querySelector('.studio[data-live="1"] .numbers')?.innerText.includes('1 / 3'))
  await p.waitForTimeout(1240)
  console.log(await p.locator(live+' .numbers').innerText())
  await Promise.all([p,c].map((t,j)=>t.locator(live).screenshot({path:'revision-live-'+j+'.png'})))
  await p.waitForSelector('.sessionRecord[data-sid="'+id+'"][open]',{timeout:30000})
 }
 await refresh(c)
 await align(p,'.sessionRecord[open] .coach')
 await align(c,'.sessionRecord[open] .modelInfo')
 console.log('Result',await p.locator('.sessionRecord[open] .coach').innerText(),await c.locator('.sessionRecord[open] table').allInnerTexts())
 await p.locator('.sessionRecord[open] .coach').screenshot({path:'revision-result.png'})
 console.log('Complete')
})().catch(console.error)
