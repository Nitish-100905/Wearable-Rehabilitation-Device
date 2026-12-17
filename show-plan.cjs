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
 console.log('Roster',await c.locator('#roster option').allTextContents())
 console.log('Patient',await p.locator('.planCard').innerText())
 for(const id of [12,4,1]){
  await c.selectOption('#roster','Patient '+id)
  await c.locator('.workspace[data-person="Patient '+id+'"]').waitFor()
  await c.locator('.assign').click()
  console.log(id,await c.locator('[name=primary] option').allTextContents(),await c.locator('[name=target]').inputValue())
 }
 await c.locator('#manage summary').first().click()
 await c.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}))
 await p.screenshot({path:'patient-dashboard.png'})
 await c.screenshot({path:'clinician-dashboard.png'})
})().catch(e=>console.error(e))
