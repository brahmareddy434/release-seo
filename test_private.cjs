// QA only. Install Playwright and its Chromium browser, then run node test_private.cjs.
// Uses temporary data and an ephemeral loopback port. No live AI credentials required.
const {spawn}=require('node:child_process')
const {once}=require('node:events')
const os=require('node:os'),path=require('node:path')
const {chromium}=require('playwright'), assert=require('node:assert/strict'),fs=require('node:fs')
async function run(mock,base){
const b=await chromium.launch({executablePath:process.env.TEST_CHROMIUM||undefined,headless:true})
try{
const p=await b.newPage(); p.setDefaultTimeout(4000)
const errors=[],requests=[]
p.on('pageerror',e=>errors.push(e.message))

const btn=name=>p.getByRole('button',{name,exact:true})
if(!mock)await p.addInitScript(()=>Object.defineProperty(window,'LanguageModel',{value:undefined}))
if(mock)await p.addInitScript(()=>Object.defineProperty(window,'LanguageModel',{value:{availability:async()=>'available',create:async()=>({prompt:async prompt=>prompt.includes('CONFIDENTIAL')?'leak':'MOCK ANALYSIS',destroy(){}})}}))
await p.goto(base)
await btn('Create account or join a team').click()
await p.locator('#company').fill('Case Study')
await p.locator('#email').fill(Date.now()+'@example.test')
await p.locator('#password').fill('test-only-1234567')
await p.locator('#sign').click()
await btn('Private audit').waitFor()
p.on('request',r=>requests.push(r.url()))
await btn('Private audit').click()
const f=p.locator('#view form')
const fields=f.locator('.grid input')
for(const [i,v] of ['Booking','Customers','Get appointment','book','India'].entries())await fields.nth(i).fill(v)
await f.locator('input[type=checkbox]').first().check()
if(mock)await f.locator('input[type=checkbox]').last().check()
const run=()=>btn('Analyze private app').click()
const upload=async list=>f.locator('input[type=file]').setInputFiles(list.map((s,i)=>({name:'private'+i+'.html',mimeType:'text/html',buffer:Buffer.from(s)})))
await upload(['bad']);await run()
await p.getByText(/Could not review/).waitFor()
const html='<title>CONFIDENTIAL</title><main><h1>Book</h1><img src="/image"><script>fetch("/bad")</script><input value="CONFIDENTIAL"></main>'
await upload([html,html,'<div id="root"></div>'])
await f.locator('input[type=number]').fill('2');await run();await p.getByText(/total must include/).waitFor()
await f.locator('input[type=number]').fill('5');await run()
await p.getByText('Local checks complete.').waitFor()
if(mock)await p.getByText('MOCK ANALYSIS').waitFor()
assert.equal(await p.locator('#view details').count(),3);assert((await p.locator('#view').innerText()).includes('2 of 2 labeled screens'))
assert((await p.locator('#view').innerText()).includes('Keep content internal'))
const d=p.waitForEvent('download');await btn('Export checks without names or answers').click()
const raw=fs.readFileSync(await (await d).path(),'utf8')
assert(!/CONFIDENTIAL|private0|Get appointment|Customers/.test(raw))
const report=JSON.parse(raw);assert.equal(report.expected,5);assert.equal(report.pages.length,3)
assert(report.issues.some(g=>g.label==='Distinct title'&&g.pages.length===2))
assert(report.issues.some(g=>g.label==='Form labels'))
assert(report.issues.some(g=>g.label==='Image alternatives'))
await f.locator('select').selectOption('public')
await f.getByPlaceholder('Describe capabilities cleared for public use').fill('Booking allowed')
await run();await p.getByText(/Plan a separate/).waitFor()
await p.setViewportSize({width:390,height:844})
assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
await p.setViewportSize({width:1300,height:800})
await btn('Overview').click();await btn('Private audit').click()
assert.equal(await p.locator('#view details').count(),0)
assert.deepEqual(requests,[]);assert.deepEqual(errors,[])
console.log('PASS private workflow, privacy, export, coverage, mobile, clear on leave, AI mock:',!!mock)
}finally{await b.close()}
}

async function main(){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'release-seo-test-'))
 const windows=process.platform==='win32'
 const server=spawn(windows?'py':'python3',[...(windows?['-3']:[]),'-c',
   'import seo,sys;seo.DATA=seo.Path(sys.argv[1]);import portal;sys.argv=["seo.py","--port","0"];portal.main()',dir],
   {cwd:__dirname,stdio:['ignore','pipe','inherit']})
 try{
 const [chunk]=await Promise.race([once(server.stdout,'data'),once(server,'exit').then(()=>{throw Error('Test server stopped')})])
 const base=chunk.toString().match(/http:\/\/127\.0\.0\.1:[0-9]+/)[0]
 await run(false,base)
 await run(true,base)
 }finally{
 if(server.pid&&server.exitCode===null&&server.signalCode===null){
 const done=once(server,'exit')
 server.kill()
 await done
 }
 fs.rmSync(dir,{recursive:true,force:true})
 }
}
main().catch(e=>{console.error(e);process.exitCode=1})
