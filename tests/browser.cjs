const {chromium}=require('playwright-core');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),assert=require('node:assert/strict');
const {spawn,execFileSync}=require('node:child_process');
const base=fs.mkdtempSync(path.join(os.tmpdir(),'pbtest-')), work=path.join(base,'我的项目');
const capture=process.env.CAPTURE;
if(capture)fs.mkdirSync('.work',{recursive:true});
async function check(b,round){
 const headless=['--data',path.join(base,'index'),'--headless'];
 const sub=process.env.APP?spawn(process.env.APP,headless,{windowsHide:true}):
   spawn('.venv/Scripts/python.exe',['-X','utf8','app.py',...headless],{windowsHide:true});
 sub.stderr.on('data',x=>console.warn(x.toString().slice(0,450)));
 const p=await b.newPage({viewport:{width:1440,height:960},acceptDownloads:false});
 const errors=[],external=[];
 p.on('pageerror',e=>errors.push(e.message));
 p.on('request',r=>{if(!r.url().startsWith('http://127.0.0.1:'))external.push(r.url())});
 p.on('console',m=>{if(m.type()==='error')console.log(m.text().slice(0,180))});
 const wait=sel=>p.waitForSelector(sel,{timeout:20000});
 const click=sel=>p.locator(sel).first().click({timeout:5000});
 const act=(k,id='')=>'[data-act="'+k+'"]'+(id?'[data-id="'+id+'"]':'');
 const get=sel=>p.locator(sel).first().innerText();
 async function snap(s){
  if(capture)await p.screenshot({path:'.work/'+s+'.png',animations:'disabled'});
 }
 let url;
 try{
  url=await new Promise((res,rej)=>{
   let buf='';
   const timer=setTimeout(()=>rej(Error('startup timeout')),30000);
   sub.stdout.on('data',d=>{buf+=d.toString();if(buf.includes('\n')){clearTimeout(timer);res(buf.trim().split('\n')[0])}});
   sub.on('error',rej);sub.on('exit',code=>{clearTimeout(timer);rej(Error('startup error '+code))});
  });
  await p.goto(url,{timeout:20000});
  await wait('.recent .rec');
  await p.evaluate(()=>document.fonts.ready);
  if(round===1){
   await p.waitForTimeout(capture?3500:600);
   assert.match(await get('.engine'),/本地 AI 已就绪/);
   await snap('dashboard');
   assert.equal(await p.locator('.stats button').count(),4);
   for(const w of [1280,1040,390,320]){
    await p.setViewportSize({width:w,height:800});
    assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),w);
    if(w===390||w===1280)await snap('w'+w);
   }
   await p.setViewportSize({width:1336,height:860});
   await click(act('nav','images'));await wait('.photo img[src]');
   assert.equal(await p.locator('.photo').count(),5);await snap('gallery');
   await p.fill('#photoQ','自行车');await p.press('#photoQ','Enter');await wait('#photos .empty');
   await click(act('new-expand'));await wait('.photo img[src]');
   await click(act('v2-preset','红色的鞋子'));await wait('.photo img[src]');assert.match(await get('.photo b'),/1704/);
   await click(act('v2-similar'));await wait('.photo img[src]');assert.doesNotMatch(await get('.photo b'),/1704/);
   await p.setInputFiles('#photoFile','sample_media/shoe-blue.png');await wait('.samples span:has-text("shoe-blue")');await wait('.photo img[src]');
   assert.match(await get('.photo b'),/1703/);
   await click(act('v2-reset'));await wait('.photo img[src]');await click(act('v2-preset','iPhone 15'));await wait('.photo img[src]');
   assert.match(await get('.photo b'),/1701/);
   await click('.photo>button');await wait('.fullphoto[src]');await click(act('close'));
   await click(act('nav','assistant'));await wait('#ask');
   await click(act('v2-prompt','1'));
   await p.waitForSelector('.response .citations',{timeout:90000});
   await p.waitForSelector('[data-act="v2-send"]',{timeout:90000});
   assert.match(await get('.response'),/图核/);await snap('assistant');
   await p.fill('#ask','它可以检查什么？');await p.press('#ask','Enter');
   await p.waitForSelector('[data-act="v2-send"]',{timeout:90000});
   assert.equal(await p.locator('.response').count(),2);
   await click(act('v2-forget'));await wait('.chatintro');
   await p.fill('#ask','图核还缺哪些交付材料？');await p.press('#ask','Enter');
   await wait('.response .citations');assert.match(await get('.response'),/演示视频、截图、许可文件/);await snap('audit');
   await click(act('nav','delivery'));await wait('.checkrows');await snap('delivery');
   assert.equal(await p.locator('.checkrows').first().locator(':scope > div').count(),7);
   await click(act('nav','projects'));await wait('.cards .project');await snap('home');
   assert.equal(await p.locator('article').count(),6);
   await click('.pin');await click(act('tab','pinned'));assert.equal(await p.locator('article').count(),1);
   await click(act('new-portfolio'));assert.ok((await p.inputValue('#draft')).length>15);await click(act('close'));
   await click(act('list'));await click(act('grid'));
   await click('.project h3 button');
   await wait('#evidence .file');await snap('detail');
   await click('#evidence .file');await wait('.preview');await click(act('close'));
   await p.fill('#q','运动动作复盘');await p.press('#q','Enter');
   await wait('.file');assert.match(await get('article h3'),/羽迹/);
   await click(act('nav','match'));await click(act('question','0'));await wait('.result');
   assert.ok(await p.locator('#matched .file').count()>0);
   assert.match(await get('.result h3'),/图核/);await snap('match');
   await click(act('draft'));assert.match(await p.inputValue('#draft'),/图核/);await click(act('close'));
   await click(act('nav','dups'));await wait('details');assert.equal(await p.locator('details').count(),2);
   await click(act('nav','versions'));await wait('.version');assert.match(await get('#content'),/2.1.0-dev/);
   await click(act('v2-diff'));await wait('.diff .added');
   assert.match(await get('.diffmeta'),/tuhe-v2.0.1.md/);assert.match(await get('.diffmeta'),/tuhe-v2.1.0-dev.md/);
   await snap('diff');await click(act('close'));
   await click(act('lang'));assert.match(await get('h1'),/Versions/);
   await click(act('nav','projects'));await click(act('tab','repo'));assert.equal(await p.locator('article').count(),3);
   await click(act('tab','all'));await snap('en');
   await click(act('add'));await p.fill('#path',work);
   await click(act('start'));
   await wait('.rec:has-text("nebula")');
   await click('.rec');await wait('.outline');assert.match(await get('.outline'),/sayHello/);
   await wait('.gitstatus');assert.match(await get('.gitstatus'),/Worktree changes 1/);await snap('code');await click(act('close'));
   await click(act('nav','assistant'));await wait('.chatintro');assert.equal(await p.locator('.response').count(),0);
   await click(act('nav','filing'));await wait('.pickFile');
   await p.locator('.pickFile').first().check();await snap('filing');
   await click(act('new-review'));await wait('.moveReview');assert.ok(fs.existsSync(path.join(work,'loose.txt')));
   await click(act('new-execute'));await wait('[data-act="new-undo"]');
   assert.ok(!fs.existsSync(path.join(work,'loose.txt')));
   await click(act('new-undo'));await click(act('new-execute'));await wait('.pickFile');
   assert.equal(fs.readFileSync(path.join(work,'loose.txt'),'utf8'),'invoice no. 1024');
   await click(act('nav','files'));await wait('.file');await snap('files');
   assert.match(await get('#content'),/notes.md/);
   await p.fill('#q','销售回款');await p.press('#q','Enter');await wait('.file');assert.match(await get('.file'),/notes.md/);
   await p.fill('#q','CASE-99881');await p.press('#q','Enter');await wait('.file');await click('.file');await wait('.preview mark');
   assert.equal(await get('.preview mark'),'CASE-99881');await click(act('close'));
   await click(act('add'));await p.fill('#path',work+'归档_2');await click(act('start'));
   await wait('.indexedRoot:has-text("我的项目归档_2")');
   await click(act('nav','folders'));await wait('.rootStats:has-text("38 files")');
   assert.equal(await p.locator('.indexedRoot').count(),2);
   await click(act('lang'));await snap('folders');
   await click(act('folder-open','1'));await wait('.file');
   assert.equal(await p.locator('.file').count(),36);
   await click(act('next'));await wait('.file');assert.equal(await p.locator('.file').count(),2);
   await p.fill('#q','CASE-99881');await p.press('#q','Enter');await wait('.empty');
   await p.fill('#q','NOTE-18888');await p.press('#q','Enter');await wait('.file');
   assert.equal(await p.locator('.file').count(),1);
   await click(act('clearq'));await wait('.file');assert.match(await get('h1'),/我的项目归档_2/);
   await click(act('lang'));await click(act('nav','projects'));await click('.folderHint');await wait('.indexedRoot');
   await click(act('nav','settings'));assert.match(await get('.rootrow'),/我的项目/);await snap('settings');
   await p.locator('#autoindex').check();await wait('p:has-text("Watching 2 / 2")');
   await p.selectOption('#runtime','cpu');await click(act('new-mode'));await p.waitForSelector('#status:has-text("Runtime changed")');
  }else{
   assert.match(await get('.rec b'),/nebula/);assert.equal(await p.getAttribute('html','lang'),'en');
   await wait('.indexedRoot:has-text("38 files")');assert.equal(await p.locator('.indexedRoot').count(),2);
   await click(act('nav','settings'));assert.equal(await p.inputValue('#runtime'),'cpu');assert.equal(await p.isChecked('#autoindex'),true);await click(act('clear'));await click(act('confirm'));
   await wait('.empty');await click(act('library'));await click(act('switch','demo'));await wait('.rec');
  }
  assert.deepEqual(errors,[]);assert.deepEqual(external,[]);
  console.log('pass',round,'external requests',external.length);
 }catch(e){
  console.warn('Errors:',errors,'UI:',await p.locator('body').innerText().then(s=>s.slice(0,470)).catch(()=>'-'));
  await snap('fault');throw e
 }finally{
  if(url)await p.evaluate(async()=>fetch('/api/quit',{method:'POST',headers:{'Content-Type':'application/json','X-ProjectBrain':sessionStorage.getItem('access')},body:'{}'})).catch(()=>{});
  if(sub.exitCode===null)await new Promise(res=>{const tm=setTimeout(()=>{sub.kill();res()},5000);sub.once('exit',()=>{clearTimeout(tm);res()})});
  await p.close()
 }
}
(async()=>{
 fs.mkdirSync(path.join(work,'nebula'),{recursive:true});
 fs.mkdirSync(work+'归档_2');
 for(let i=0;i<38;i++)fs.writeFileSync(path.join(work+'归档_2','note-'+i+'.txt'),'NOTE-'+(18888+i));
 fs.writeFileSync(path.join(work,'loose.txt'),'invoice no. 1024');
 fs.writeFileSync(path.join(work,'nebula','package.json'),JSON.stringify({name:'nebula',version:'3.2.1',description:'Sales tracking'}));
 fs.writeFileSync(path.join(work,'nebula','notes.md'),'销售回款 test');
 fs.writeFileSync(path.join(work,'nebula','index.ts'),'export function sayHello(name: string){ return "hello " + name; }');
 const repo=path.join(work,'nebula');
 const git=(...args)=>execFileSync('git',['-C',repo,...args],{windowsHide:true,stdio:'pipe'});
 git('init','-q');git('add','.');
 git('-c','user.name=Fixture','-c','user.email=fixture@example.org','-c','commit.gpgSign=false','commit','-qm','First sample');
 fs.appendFileSync(path.join(repo,'notes.md'),'\nSample modification\n'+'older content '.repeat(3000)+'CASE-99881');
 const b=await chromium.launch({channel:'chrome',headless:true});
 try{await check(b,1);await check(b,2)}finally{await b.close()}
})().catch(e=>{console.error(e.message.slice(0,500));process.exitCode=1})
