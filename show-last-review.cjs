const {chromium}=require('playwright'),{spawn}=require('child_process')
const server=spawn('.venv/Scripts/python.exe',['check-review.py'],{stdio:['pipe','pipe','ignore']})
const pass=require('crypto').randomUUID()
server.stdin.end(pass+'\n'+pass+'\n')
server.stdout.once('data',async port=>{
const url='http://127.0.0.1:'+String(port).trim()+'/'
const b=await chromium.launch({channel:'chrome',headless:false,ignoreDefaultArgs:['--mute-audio'],args:['--autoplay-policy=no-user-gesture-required','--disable-background-timer-throttling','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows']})
b.on('disconnected',()=>server.kill())
const pages=await Promise.all([0,1].map(()=>b.newPage({viewport:null})))
const [p,c]=pages
const {width,height}=await p.evaluate(()=>({width:screen.availWidth,height:screen.availHeight}))
const sel='.sessionRecord[open][data-sid="130"]'
await Promise.all(pages.map(async (page,i)=>{
 const cd=await page.context().newCDPSession(page)
 const w=await cd.send('Browser.getWindowForTarget')
 await cd.send('Browser.setWindowBounds',{windowId:w.windowId,bounds:{left:i*Math.floor(width/2),top:0,width:Math.floor(width/2),height}})
 page.on('pageerror',e=>console.error(e.stack))
 await page.addInitScript(()=>{const Native=window.Audio;window.endedClips=[];window.Audio=function(){const a=new Native();a.addEventListener('ended',()=>window.endedClips.push([a.src.split('/').pop(),a.currentTime,a.duration]),true);return a}})
 await page.goto(url)
 await page.fill('[name=name]',i?'Clinician':'Patient 8')
 await page.fill('[name=password]',pass)
 await page.click('.signSubmit')
 await page.waitForSelector('.accountBar')
 if(i)await page.goto(url+'?patient=Patient%208')
 const rec=page.locator(sel)
 await rec.locator('.barCards').waitFor()
 if(i)await rec.locator('.mute').click()
 else await rec.locator('.signalDetails').evaluate(d=>d.open=true)
 const zoom=await page.evaluate(()=>Math.min(1,innerWidth/850,innerHeight/740))
 await page.addStyleTag({content:`
 html{zoom:${zoom};scroll-behavior:auto!important}.rail{display:none!important}.appShell{display:block!important}
 main,.workspace,.sessionRecord{padding:5px!important;margin:auto!important;width:100%!important}
 .studio:has(.plainGraphs) .studioGrid{display:grid!important;grid-template-columns:46% 53%!important;gap:1%!important;align-items:center}
 .studio .studioGrid .arm,.studio .studioGrid .trace{width:100%!important;height:auto!important}
 .studio .signalDetails>p,.studio .studioGrid small,.studio .cueBox small{display:none}
 .studio .cueBox{padding:10px!important;margin:4px 0!important}.studio .cueBox p{font-size:18px!important;margin:3px 0!important}
 .studio header{padding:5px!important}.studio .sensorKey{font-size:12px!important}
 .studio .numbers{margin:4px!important}.studio .spoken{display:none!important}
 .studio .plainGraphs{margin:15px 0}
 `})
 await rec.evaluate((r,role)=>{
 const studio=r.querySelector('.studio')
 studio.querySelector('header').prepend(role+' · ')
 studio.querySelector('.studioGrid').after(studio.querySelector('.numbers'))
 studio.querySelector('.numbers').after(studio.querySelector('.plainGraphs'))
 const toggle=r.querySelector('.technicalButton')
 if(toggle)studio.querySelector('header').append(toggle)
 studio.scrollIntoView({block:'start'})
 },i?'Clinician · Patient 8':'Patient 8')
}))
await p.bringToFront()
console.log('Ready',width,height)
await p.waitForTimeout(2500)
await Promise.all(pages.map(page=>page.locator(sel+' .play').evaluate(button=>button.click())))
await p.waitForTimeout(3750)
for(const page of pages)console.log(await page.locator(sel+' .numbers').innerText())
await p.screenshot({path:'index-motion.png'})
await p.waitForFunction(()=>endedClips.length>=2,null,{timeout:15000}).catch(()=>{})
console.log('Audio',await p.evaluate(()=>endedClips))
await c.bringToFront()
await c.locator(sel+' .technicalButton').click()
await c.locator(sel+' dialog[open]').waitFor()
await c.evaluate(()=>{const d=document.querySelector('dialog[open]');d.style.width='min(730px,90vw)'})
console.log('Panel',await c.locator(sel+' .drawerVisit').innerText())
await c.screenshot({path:'index-technical.png'})
await Promise.all(pages.map(page=>page.addStyleTag({content:'.studio .cueBox .spoken{display:flex!important;flex-wrap:wrap}'})))
console.log('Done')
})
