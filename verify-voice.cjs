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
 await refresh(c)
 const sel='.sessionRecord[open] .studio'
 const align=async(t,selector)=>t.locator(selector).evaluate(el=>el.scrollIntoView({behavior:'instant',block:'start'}))
 for(const t of [p,c]){
  await t.locator(sel+' .play').waitFor()
  await align(t,sel)
  console.log(await t.locator(sel+' .cueBox').innerText())
 }
 await p.locator(sel+' audio').evaluate(el=>el.play())
 await p.waitForFunction(()=>document.querySelector('.sessionRecord[open] .spoken audio').currentTime>.6)
 console.log('Feedback WAV playing')
 await p.locator(sel+' .play').click()
 await p.waitForFunction(()=>document.querySelector('.sessionRecord[open] .cueBox').dataset.audio==='playing')
 console.log('Cue playing',await p.locator(sel+' .cueBox p').innerText())
 await p.waitForTimeout(870)
 await p.locator(sel).screenshot({path:'voice-dashboard.png'})
 await p.locator(sel+' .play').click()
 const standalone=await c.context().browser().newPage({viewport:null})
 standalone.on('pageerror',e=>console.log('Standalone error',e.message))
 await standalone.goto(require('url').pathToFileURL(require('path').resolve('exercise-progression.html')).href)
 await standalone.selectOption('#set','earlier')
 await standalone.locator('#restart').click()
 await standalone.waitForFunction(()=>voice.currentTime>.3&&!voice.paused)
 console.log('Corrective audio',await standalone.locator('#cue').innerText())
 await standalone.waitForFunction(()=>document.getElementById('cue').innerText.includes('quick'))
 await standalone.waitForFunction(()=>voice.src.includes('fast-cue')&&voice.currentTime>.3)
 console.log('Second cue playing',await standalone.locator('#cue').innerText())
 await standalone.selectOption('#set',{label:'50° target'})
 await standalone.locator('#restart').click()
 await align(standalone,'#feedback')
 await standalone.waitForFunction(()=>voice.src.includes('steady-cue')&&voice.currentTime>.2)
 await standalone.waitForTimeout(760)
 await standalone.locator('main>section').screenshot({path:'voice-hand.png'})
 console.log('Standalone',await standalone.locator('#cue').innerText())
 await standalone.locator('#play').click()
 await align(standalone,'#feedback')
 console.log('Ready')
})().catch(console.error)
