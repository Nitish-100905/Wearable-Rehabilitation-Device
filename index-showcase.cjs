const {chromium}=require('playwright')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:false,ignoreDefaultArgs:['--mute-audio'],args:['--window-size=780,910','--window-position=0,0','--autoplay-policy=no-user-gesture-required','--disable-background-timer-throttling']})
 const p=await b.newPage({viewport:null})
 const c=await (await b.newContext({viewport:null})).newPage()
 const client=await c.context().newCDPSession(c)
 const {windowId}=await client.send('Browser.getWindowForTarget')
 const {width,height}=await p.evaluate(()=>({width:screen.availWidth,height:screen.availHeight}))
 for(const [page,left] of [[p,0],[c,Math.floor(width/2)]]){
 const cd=await page.context().newCDPSession(page)
 const w=await cd.send('Browser.getWindowForTarget')
 await cd.send('Browser.setWindowBounds',{windowId:w.windowId,bounds:{left,top:0,width:Math.floor(width/2),height}})
 await page.goto('http://127.0.0.1:8765/')
 await page.fill('[name=name]',page===p?'Patient 8':'Clinician')
 await page.focus('[name=password]')
 page.on('pageerror',e=>console.log(e.message))
 }
 await p.bringToFront()
 console.log('Sign in ready')
 await p.addInitScript(()=>{
 const Native=window.Audio
 window.Audio=function(){const a=new Native();for(const type of ['playing','ended'])a.addEventListener(type,()=>console.log(type,a.src,a.currentTime,a.duration),true);return a}
 })
 p.on('console',m=>{if(/^(playing|ended)/.test(m.text()))console.log(m.text())})
 await p.waitForTimeout(2300)
 const {execFileSync}=require('child_process')
 const testSessions=JSON.parse(execFileSync('.venv/Scripts/python.exe',['-c',`import sqlite3,time,secrets,hashlib,json
with sqlite3.connect('sessions.sqlite3') as db:
 assert db.execute("select max(id),sum(report is null) from sessions").fetchone()==(129,0)
 assert db.execute("select owner from users where name='Patient 8'").fetchone()==('Clinician',)
 assert db.execute("select count(*) from sessions where patient='Patient 8' and source!='simulation'").fetchone()[0]==0
 sessions=[secrets.token_urlsafe(32) for _ in range(2)]
 for name,raw in zip(['Patient 8','Clinician'],sessions):
  db.execute('insert into tokens values(?,?,?)',(hashlib.sha256(raw.encode()).hexdigest(),name,time.time()+1800))
 print(json.dumps(sessions))`]).toString())
 await Promise.all([p,c].map(async (page,i)=>{
 await page.context().addCookies([{url:'http://127.0.0.1:8765/',name:'session',value:testSessions[i],httpOnly:true,sameSite:'Strict',expires:Math.floor(Date.now()/1000)+1800}])
 await page.reload()
 }))
 await p.waitForSelector('.accountBar.patient',{timeout:0})
 if(!(await p.locator('.accountBar').innerText()).includes('Patient 8'))throw Error('Expected Patient 8')
 console.log('Patient ready')
 await c.waitForSelector('.accountBar.clinician',{timeout:0})
 await c.goto('http://127.0.0.1:8765/?patient=Patient%208')
 console.log('Clinician ready')
 const focus=async(page,sel)=>{
 await page.waitForSelector(sel)
 await page.addStyleTag({content:'html{zoom:.78;scroll-behavior:auto!important}.rail{position:static!important}.studioGrid{grid-template-columns:1.15fr 1fr!important}.cueBox p{font-size:19px!important}.barCards{grid-template-columns:repeat(3,minmax(0,1fr))}.barCards>div{padding:10px}'})
 await page.locator(sel).first().evaluate(el=>el.scrollIntoView({block:'start'}))
 }
 await p.locator('.startPlan summary').click()
 await p.locator('.startPlan').evaluate(f=>{if(f.elements.version.value!=='54')throw Error('Plan changed');for(const [k,v] of Object.entries({scenario:'correct',amplitude:64,speed:150,compensation:0})){f.elements[k].value=v;f.elements[k].dispatchEvent(new Event('input'))}})
 await p.bringToFront()
 await p.waitForTimeout(2500)
 await p.click('.beginPlan')
 const live='.studio[data-live="1"]'
 await focus(p,live)
 const sid=await p.locator(live).getAttribute('data-session')
 console.log('Recording',sid)
 await c.reload()
 await focus(c,live)
 const sel='.sessionRecord[open] .studio[data-session="'+sid+'"]'
 await focus(p,sel)
 await c.reload()
 await focus(c,sel)
 await c.evaluate(async sel=>{const el=document.querySelector(sel);const m=await (await fetch('/signal/'+el.dataset.session+'?from=0')).json();await patientGraphs(el,m)},sel)
 await p.bringToFront()
 for(const [tab,role] of [[p,'Patient 8'],[c,'Clinician · Patient 8']]){
  await tab.locator(sel+' .barCards').waitFor()
  await tab.locator(sel).evaluate((el,role)=>{el.querySelector('header').prepend(role+' · ');el.scrollIntoView({block:'start'})},role)
 }
 const audio=p.locator(sel+' audio')
 await audio.waitFor({timeout:60000})
 console.log(await p.locator(sel+' .barCards').innerText(),await c.locator(sel+' .barCards').innerText())
 await Promise.all([p.screenshot({path:'patient-index-final.png'}),c.screenshot({path:'clinician-index-final.png'})])
 console.log('Summary ended',await audio.evaluate(a=>new Promise((resolve,reject)=>{a.onended=()=>resolve([a.currentTime,a.duration]);a.play().catch(reject)})))
})().catch(e=>console.error(e.message))
