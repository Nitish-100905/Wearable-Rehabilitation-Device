const {chromium}=require('playwright')
;(async()=>{
 const browser=await chromium.launch({channel:'chrome'})
 try{
 async function login(user,pass){
  const t=await browser.newPage({viewport:{width:1100,height:920}})
  t.setDefaultTimeout(9000)
  t.on('pageerror',e=>console.log('Page error',e.message))
  await t.goto('http://127.0.0.1:'+process.argv[2]+'/')
  await t.fill('[name=name]',user);await t.fill('[name=password]',pass)
  await t.locator('button').click();await t.locator('.roleTitle').waitFor()
  return t
 }
 const c=await login('Test Clinician','isolated-clinician'),p=await login('Test 1','isolated-patient')
 await p.locator('.messages summary').click()
 await p.fill('[name=body]','Can you check my latest elbow bend?')
 await p.locator('.messages [type=submit]').click()
 await c.locator('.inbox a').click()
 await c.locator('.thread').getByText('Can you check my latest elbow bend?').waitFor()
 await c.fill('[name=body]','I can see your last set. I will update your plan.')
 await c.locator('.messages [type=submit]').click()
 await p.locator('.thread').getByText('I can see your last set.',{exact:false}).waitFor()
 await c.locator('.revise').click()
 await c.selectOption('[name=range_tol]','0.15')
 await c.selectOption('[name=tempo_tol]','0.25')
 await c.selectOption('[name=dtw_limit]','0.3')
 await c.fill('[name=instructions]','Updated plan for the browser test.')
 await c.locator('.rxForm button').click()
 await p.getByText('Updated plan for the browser test.').waitFor()
 console.log('Thread, reply, prescription, live delivery passed')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
