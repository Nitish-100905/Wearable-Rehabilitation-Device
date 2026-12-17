const {chromium}=require('playwright'),{spawn}=require('child_process'),assert=require('assert')
const server=spawn('.venv/Scripts/python.exe',['check-review.py'])
const pass=require('crypto').randomUUID()
server.stdin.end(pass+'\n'+pass+'\n')
server.stderr.on('data',d=>{if(!String(d).startsWith('127.'))console.error(String(d))})
server.stdout.once('data',async port=>{
const b=await chromium.launch({channel:'chrome'})
try{
for(const name of ['Patient 8','Clinician']){
const p=await b.newPage({viewport:{width:1340,height:850}})
p.setDefaultTimeout(7000)
const errors=[]
p.on('pageerror',e=>{errors.push(e.message);console.error(e.message)})
const url='http://127.0.0.1:'+String(port).trim()+'/'
await p.goto(url)
await p.fill('[name=name]',name);await p.fill('[name=password]',pass);await p.click('.signSubmit')
await p.waitForSelector('.accountBar')
const clin=name==='Clinician'
if(clin)await p.goto(url+'?patient=Patient%208')
const r=p.locator('.sessionRecord[open]')
await r.locator('.barCards').waitFor()
console.log(name,await r.getAttribute('data-sid'),await r.locator('.numbers').innerText())
if(!clin)await r.locator('.signalDetails summary').click()
const graph=r.locator('.trace').first()
const pixels=await graph.evaluate(c=>{const a=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=0;i<a.length;i+=4)if(a[i]===0&&a[i+1]===139&&a[i+2]===121)n++;return n})
console.log('Teal pixels',pixels,await r.locator('.traceReading').innerText())
assert(pixels>100)
if(!clin){
await r.locator('.signalDetails').screenshot({path:'full-session-graph.png'})
await graph.press('End');console.log('Endpoint',await r.locator('.traceReading').innerText())
await graph.press('Home');await graph.press('ArrowRight')
await r.locator('.channel').selectOption('chest_gyro_y')
console.log('Other sensor',await r.locator('.traceReading').innerText())
await r.locator('.channel').selectOption('index')
await r.locator('.mute').click();await r.locator('.play').click();await p.waitForTimeout(750)
console.log('Replay',await r.locator('.numbers').innerText());await r.locator('.play').click()
}
if(clin){
const check=async()=>{
const text=await r.innerText()
console.log('Visible technical lines',text.split('\n').filter(l=>/CNN|DTW|Session rule|JSON/i.test(l)))
assert(!/CNN|DTW|Session rule|JSON/i.test(text))
await r.locator('.technicalButton').click()
const d=r.locator('dialog[open]')
await d.waitFor()
assert(/CNN/.test(await d.innerText())&&/DTW/.test(await d.innerText()))
console.log(await d.locator('.drawerVisit').innerText())
await p.keyboard.press('Escape')
}
await r.locator('.coach').screenshot({path:'review-clinician.png'})
await check()
await p.locator('.reviewTitle select').selectOption({index:1})
await r.locator('.barCards').waitFor();await check()
await p.goto(url+'?patient=Patient%2012')
await r.locator('.barCards').waitFor();await check()
}
assert.equal(errors.length,0)
}
}finally{server.kill();await b.close()}
})
