const {chromium}=require('playwright'),{execFileSync}=require('child_process')
;(async()=>{
const browser=await chromium.launch({channel:'chrome',headless:false,ignoreDefaultArgs:['--mute-audio'],args:['--start-maximized','--autoplay-policy=no-user-gesture-required','--disable-background-timer-throttling']})
const p=await browser.newPage({viewport:null})
const url='http://127.0.0.1:8765/'
const token=execFileSync('.venv/Scripts/python.exe',['-c',`import sqlite3,time,secrets,hashlib
with sqlite3.connect('sessions.sqlite3') as db:
 assert db.execute("select max(id) from sessions where patient='Patient 8'").fetchone()[0]==128
 raw=secrets.token_urlsafe(32)
 db.execute("insert into tokens values(?,?,?)",(hashlib.sha256(raw.encode()).hexdigest(),'Patient 8',time.time()+1800))
 print(raw)`]).toString().trim()
await p.context().addCookies([{url,name:'session',value:token,httpOnly:true,sameSite:'Strict'}])
p.on('console',m=>console.log(m.text()))
p.on('pageerror',e=>console.log(e.message))
await p.addInitScript(()=>{
 const Native=window.Audio
 window.Audio=function(){const a=new Native();for(const type of ['playing','ended'])a.addEventListener(type,()=>console.log(type,a.src,a.currentTime,a.duration),true);return a}
 document.addEventListener('DOMContentLoaded',()=>{
 const s=document.createElement('style');s.textContent='html{zoom:.78;scroll-behavior:auto!important}.studioGrid{grid-template-columns:1.15fr 1fr!important}.arm{max-height:62vh;object-fit:contain}.cueBox p{font-size:23px!important}';document.head.append(s)
 })
})
await p.goto(url)
await p.locator('.startPlan summary').click()
await p.locator('.startPlan').evaluate(f=>{for(const [k,v] of Object.entries({scenario:'correct',amplitude:64,speed:150,compensation:0})){f.elements[k].value=v;f.elements[k].dispatchEvent(new Event('input'))}})
await p.bringToFront()
await p.waitForTimeout(2200)
await p.click('.beginPlan')
await p.waitForSelector('.studio[data-live="1"]')
const sid=await p.locator('.studio[data-live="1"]').getAttribute('data-session')
console.log('Recording',sid)
const sel='.sessionRecord[open] .studio[data-session="'+sid+'"]'
await p.waitForSelector(sel,{timeout:50000})
await p.locator(sel).evaluate(el=>el.scrollIntoView({block:'start'}))
const audio=p.locator(sel+' audio')
await audio.waitFor({timeout:40000})
await p.waitForTimeout(1000)
console.log('Summary',await p.locator(sel+' .cueBox p').innerText())
console.log('Ended',await audio.evaluate(a=>new Promise((resolve,reject)=>{a.onended=()=>resolve([a.currentTime,a.duration]);a.play().catch(reject)})))
console.log('Complete')
})().catch(e=>console.error(e.message))
