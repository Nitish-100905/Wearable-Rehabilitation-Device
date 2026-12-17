const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('fs')
;(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--autoplay-policy=no-user-gesture-required']})
 try{await Promise.all([false,true].map(async auto=>{
 const page=await browser.newPage()
 page.on('pageerror',console.error);let ended=[],posts=0,submittedAt
 await page.exposeFunction('finished',src=>ended.push(src.split('/').pop()))
 await page.addInitScript(()=>{const Native=window.Audio;window.Audio=function(){const a=new Native();a.onpause=()=>{};a.addEventListener('ended',()=>finished(a.src));return a}})
 await page.route('**/*',r=>{
 const path=new URL(r.request().url()).pathname
 if(path==='/stop'){posts++;submittedAt=ended.length;return r.fulfill({body:'saved'})}
 if(path==='/signal/1')return r.fulfill({json:{channels:['index'],primary:'index',samples:[[0,0],[1,10],[2,0]],target:50,ends:[1,2],reps:2,events:['short','fast'].map((code,i)=>({code,time:i+1,rep:i+1,text:code})),done:auto}})
 if(path.endsWith('.wav'))return r.fulfill({path:'audio'+path,contentType:'audio/wav'})
 if(path==='/studio.js')return r.fulfill({path:'studio.js',contentType:'application/javascript'})
 return r.fulfill({contentType:'text/html',body:'<section><article class="studio" data-live="1" data-session="1"><div class="cueBox"><p></p><button class="say"></button><button class="mute"></button></div><button class="play"></button><select></select><canvas class="arm"></canvas><canvas class="trace"></canvas><p class="numbers"></p></article><form method="post" action="/stop"><button>Stop</button></form></section><script>function pose(){}</script><script src="/studio.js"></script>'})
 })
 await page.goto('http://test.local/start')
 await page.waitForSelector('[data-audio=playing]',{timeout:5000})
 if(!auto)await page.click('form button')
 await page.waitForURL(u=>u.pathname!='/start',{timeout:17000})
 console.log({auto,posts,submittedAt,ended})
 assert.equal(posts,1);assert.deepEqual(ended,['short-cue.wav','fast-cue.wav'])
 }))}finally{await browser.close()}
})()


