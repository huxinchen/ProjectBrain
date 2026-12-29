'use strict';
Object.assign(glyph,{
 home:'<path d="m3 10 9-8 9 8v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z"/>',
 images:glyph.image,
 assistant:'<path d="M7 18 3 21V6a3 3 0 0 1 3-3h12a3 3 0 0 1 3 3v9a3 3 0 0 1-3 3Z M12 6q0 4 4 4-4 0-4 4 0-4-4-4 4 0 4-4Z"/>',
 delivery:'<path d="M8 5H4v16h16V5h-4M8 3h8v4H8zM8 14l3 3 5-6"/>',
 compare:'<path d="M2 7h18l-4-4m6 14H4l4 4M10 3v8m4 2v8"/>'
});
const auditNames=()=>({docs:t('使用说明','Docs'),english:t('英文资料','English docs'),tests:t('测试文件','Tests'),build:t('交付包','Package'),video:t('演示视频','Video'),shots:t('截图','Screenshot'),license:t('开源许可','License')});
const gitLabels=()=>({staged:t('已暂存','Staged'),modified:t('工作区变更','Worktree changes'),untracked:t('未跟踪候选','Possibly untracked'),unknown:t('未核实','Unchecked')});
const found=p=>Object.keys(auditNames()).filter(x=>p.audit[x]?.length);
const gitText=p=>Object.keys(gitLabels()).filter(k=>p.changes[k]).map(k=>gitLabels()[k]+' '+p.changes[k]).join(' · ')||t('检查范围内无变更','No changes in checked files');
const vLink=(k,s)=>`<button class="vlink" data-act="nav" data-id="${k}">${s}${icon('next',14)}</button>`;
function dashboard(){
 const ps=info.projects, photo=info.images||0;
 const repos=ps.filter(p=>p.changes?.state==='checked'), dirty=repos.filter(p=>p.changes.modified||p.changes.staged);
 const dest=t('上次更新 ','Last scan · ')+date(info.updated);
 let html=heading(names().home,'',`<span class="meta">${dest}</span>`+btn('scan','refresh',t('更新索引','Rescan')));
 if(!info.files&&!info.roots.length)return html+(state.job.running?waitText():empty('folder',t('从一个文件夹开始','Start with a folder'),t('选取项目或资料目录，在本机建立可搜索的索引。','Choose a folder to build your local search index.'),add()));
 const stats=[
  ['projects',ps.length,t('已识别项目','Projects'),t('关联 GitHub ','GitHub · ')+ps.filter(p=>p.git.remote).length],
  ['files',info.files,t('已索引文件','Indexed files'),bytes(info.size)],
  ['images',photo,t('已分析图片','Images analyzed'),t('识别到文字 ','With OCR · ')+(info.ocr||0)],
  ['dups',info.duplicates,t('重复文件组','Duplicate groups'),t('重复占用 ','Redundant · ')+bytes(info.redundant)]];
 const colors=['#7863ed','#2aa28d','#5393e9','#efa24f','#e5789b','#a9b2c7'];
 let start=0;
 const counts=Object.entries(info.counts).sort((a,b)=>b[1]-a[1]);
 const arcs=counts.map(([,n],i)=>{const a=start;start+=100*n/Math.max(1,info.files);return colors[i]+' '+a+'% '+start+'%'}).join(',');
 const tools=`<section class="panel overview"><h3>${t('文件分布','File types')}${vLink('files',t('查看','Open'))}</h3><div class="distribution"><div class="ring" style="background:conic-gradient(${arcs||'#edeff6 0% 100%'})"><div><b>${bytes(info.size)}</b><small>${t('索引文件','Source files')}</small></div></div><div class="legend">${counts.map(([k,n],i)=>`<button data-act="v2-kind" data-id="${k}"><i style="background:${colors[i]}"></i>${kinds()[k]}<b>${num(n)}</b></button>`).join('')}</div></div></section>`;
 const checks=`<section class="panel overview"><h3>${t('交付前检查','Before delivery')}${vLink('delivery',t('逐项核对','Checklist'))}</h3>${['docs','tests','build','video'].map(k=>{
  const n=ps.filter(p=>p.audit[k].length).length;
  return `<button class="track" data-act="nav" data-id="delivery"><span>${auditNames()[k]}</span><i><b style="width:${n*100/Math.max(1,ps.length)}%"></b></i><small>${n} / ${ps.length}</small></button>`
 }).join('')}<small class="footnote">${t('按文件名统计发现相应材料的项目数量。','Projects with matching file names.')}</small></section>`;
 return html+`<div class="stats">${stats.map(([k,n,label,note])=>`<button data-act="nav" data-id="${k}"><i>${icon(k,21)}</i><span>${label}</span><b>${num(n)}</b><small>${note}</small></button>`).join('')}</div>
 ${folderPanel()}
 <div class="dashgrid"><div>
 <div class="sub">${t('最近更新','Recent projects')}${vLink('projects',t('全部项目','All projects'))}</div>
 ${ps.length?`<div class="panel recent">${ps.slice(0,5).map(p=>`<button class="rec" data-act="project" data-id="${p.id}">${art(p)}<span><b>${esc(title(p))}</b><small>${esc(desc(p))}</small></span><small>${date(p.mtime)}</small>${icon('next',15)}</button>`).join('')}</div>`:empty('files',t('已索引普通文件','Files indexed'),t('可直接搜索文件或图片。','Search your files and images.'),btn('nav','files',names().files,'','files'))}
 <div class="sub">${t('本地 Git 状态','Local Git status')}<span>${t('已检查 ','Reviewed · ')}${repos.length}</span></div>
 <div class="panel gitline">${dirty.length?dirty.slice(0,5).map(p=>`<button data-act="project" data-id="${p.id}"><b>${esc(title(p))}</b>${gitText(p)}</button>`).join(''):repos.length?t('已检查的仓库中没有发现暂存或工作区变更。','No staged or worktree changes detected in checked repositories.'):t('尚无可检查的本地仓库。添加包含 .git 的项目可查看修改记录。','Add a local repository with a .git directory to inspect changes.')}</div>
 </div><div>
 <div class="sub">${t('索引概览','Index overview')}${info.demo?`<button class="samplemark" data-act="library">${t('示例数据','Sample data')}</button>`:''}</div>
 ${tools}${checks}
 </div></div>`
}
function checklist(p){
 return `<div class="checkrows">${Object.entries(auditNames()).map(([k,v])=>{
  const fs=p.audit[k];return `<div><span class="${fs.length?'yes':''}">${icon(fs.length?'check':'info',16)}${v}</span>${fs.length?fs.map(f=>`<button data-act="file" data-id="${f.fid}">${esc(f.name)}</button>`).join(''):`<small>${t('未检出','Not found')}</small>`}</div>`
 }).join('')}</div>`
}
const auditNote=()=>t('从已索引的文件名判断。未检出时，请核实资料位置和命名。已找到的文件仍需人工验收。','Checks indexed filenames only. Verify files, locations and quality before delivery.');
function deliveryPage(){
 const ps=info.projects;
 return heading(names().delivery,ps.length,btn('scan','refresh',t('重新检查','Recheck')))+`<p class="lead">${auditNote()}</p>`+
 (ps.length?ps.map((p,i)=>`<details class="panel" ${i===0?'open':''}><summary>${icon('delivery')}<b>${esc(title(p))}</b><span class="tag">${found(p).length} / 7</span>${icon('more',16)}</summary>${checklist(p)}<div class="auditbar">${btn('project','book',t('项目详情','Details'),'',p.id)}${btn('v2-askproject','assistant',t('问这个项目','Ask about project'),'',p.id)}</div></details>`).join(''):empty('delivery',t('尚未识别出项目','No projects yet'),'',add()))
}
function projectInsights(p){
 const ch=p.changes, show=ch?.state==='checked';
 const changes=show?`<div class="gitstatus"><b>${gitText(p)}</b><p>${t('对照本地索引和 HEAD。未跟踪候选可能包含忽略项，远端状态以手动同步后为准。','Local index and HEAD only. Candidates may include ignored files. Remote state is cached.')}</p>${ch.files.map(f=>`<button data-act="${f.fid?'file':'noop'}" data-id="${f.fid}"><small>${gitLabels()[f.kind]}</small>${esc(f.name)}</button>`).join('')}</div>`:ch.state==='unavailable'?`<p class="muted">${t('此仓库暂时无法核对修改状态。','Could not read changes for this repository.')}</p>`:'';
 const history=p.history.length?`<div class="gitstatus">${p.history.map(h=>`<div><small>${date(h.date)}</small><code>${esc(h.tag||h.commit.slice(0,7))}</code> ${esc(h.msg)}</div>`).join('')}</div>`:'';
 return `${changes||history?`<details class="panel inspect" open><summary>${icon('git')}<b>${t('本地变更与提交','Local changes and commits')}</b>${icon('more',16)}</summary>${changes}${history}</details>`:''}
 ${p.parsed||p.parse_failed?`<details class="panel inspect" open><summary>${icon('code')}<b>${t('代码结构','Source outline')}</b><span class="tag">${p.parsed} ${t('份已解析','parsed')}</span>${icon('more',16)}</summary>
 <div class="outline"><div class="tags">${p.deps.map(d=>`<span class="tag">${esc(d)}</span>`).join('')}</div>
 ${p.symbols.map(f=>`<button data-act="file" data-id="${f.fid}"><b>${esc(f.name)} · ${f.total}</b><small>${f.items.map(([n,s])=>esc(s)+' L'+n).join('　')}</small></button>`).join('')}
 <small>${t('仅做静态解析，每项最多展示 20 个模块。解析失败 ','Static analysis of up to 20 displayed modules. Parse failures · ')}${p.parse_failed}</small></div></details>`:''}
 ${p.negative.length?`<p class="warning">${t('资料中提到限制或尚未支持的功能 · ','Limitations mentioned · ')}${esc(sentence(topicList(p.negative)))}</p>`:''}
 <details class="panel inspect"><summary>${icon('delivery')}<b>${names().delivery}</b><span class="tag">${found(p).length} / 7</span>${icon('more',16)}</summary>${checklist(p)}<div class="auditbar">${auditNote()}</div></details>`
}

function compareButton(vs){
 const groups=new Map();
 for(const file of vs){
  if(!file.fid||!['variant','filename'].includes(file.source))continue;
  const key=file.name.toLowerCase().replace(file.v.toLowerCase(),'').replace(/[ _-]+/g,'');
  if(!groups.has(key))groups.set(key,[]);
  const group=groups.get(key);
  if(!group.some(x=>x.fid===file.fid||x.v===file.v))group.push(file)
 }
 const valid=[...groups.values()].filter(g=>g.length>1);
 return valid.map(pairs=>diffControls(pairs)).join('')
}
function diffControls(pairs){
 if(pairs[0].source==='variant')pairs.sort((a,b)=>b.time-a.time||b.v.localeCompare(a.v,lang(),{numeric:true}));
 return `<div class="diffpair"><select aria-label="${t('之前','Before')}">${pairOptions(pairs,1)}</select> → <select aria-label="${t('之后','After')}">${pairOptions(pairs,0)}</select>${btn('v2-diff','compare',t('对比','Compare'))}</div>`
}
function pairOptions(vs,pick){
 return vs.map((v,i)=>`<option value="${v.fid}" ${i===pick?'selected':''}>${esc(v.name)}</option>`).join('')
}
async function diffDialog(el){
 const [a,b]=[...el.closest('.diffpair').querySelectorAll('select')].map(s=>s.value);
 if(a===b)return toast(t('请选两个不同的文件。','Select two different files.'));
 const r=await api('compare',{a,b});if(!el.isConnected)return;
 if(r.changed)return toast(messages().gone);
 const side=(f,id)=>`<button data-act="file" data-id="${id}"><b>${esc(f.name)}</b><small>${bytes(f.size)} · ${date(f.modified)}</small></button>`;
 const lines=r.lines.map(x=>`<div class="${x.startsWith('+')?'added':x.startsWith('-')?'removed':''}">${esc(x)}</div>`).join('');
 popup(t('版本对比','Version comparison'),`<div class="diffmeta">${side(r.left,a)} → ${side(r.right,b)}</div>
 <p class="muted">${r.binary?t('缺少可比文本，仅显示大小和修改时间。','No comparable text. Showing size and modification time.'):t('比较已提取的文字，绿色为新增，红色为删除。最多比较前 3 万字、650 段，显示前 180 行。','Extracted text only. Additions in green, deletions in red. First 30,000 characters and 650 segments. Up to 180 diff lines.')}</p>
 ${!r.binary?`<div class="diff">${lines||t('比较范围内未发现文本变化。','No changes in the compared excerpts.')}</div>`:''}
 ${r.truncated?`<p class="warning">${t('仅显示了部分内容。','Showing partial results.')}</p>`:''}`,true)
}
let searchPhoto={q:'',id:'',data:'',name:''};
function resetPhotos(){searchPhoto={q:'',id:'',data:'',name:''}}
async function fillThumbs(root,large=false){
 const list=Array.from(root.querySelectorAll('[data-thumb]'));
 const take=async()=>{while(list.length&&root.isConnected){
  const img=list.shift();if(!img.isConnected)continue;
  try{const src=await api('preview',{id:img.dataset.thumb,large});if(img.isConnected)img.src=src}
  catch{img.alt=t('图片暂不可用','Preview unavailable');if(large)img.hidden=true}
 }};
 await Promise.all([take(),take(),take()])
}
async function imagesPage(id,here){
 const ref=searchPhoto.name;
 here.innerHTML=heading(names().images,info.images||0,btn('v2-upload','image',t('选择参考图','Choose reference')))+
 `<p class="lead">${t('按画面、文件名或图中文字查找。参考图只在本机处理，最大 8 MB。','Search content, filenames and OCR. Reference images stay local, up to 8 MB.')}</p>
 <div class="photosearch"><input type="file" id="photoFile" accept="image/png,image/jpeg,image/webp,image/bmp,image/gif,image/tiff" hidden>
 <input type="search" id="photoQ" maxlength="160" value="${esc(searchPhoto.q)}" aria-label="${names().images}" placeholder="${t('试试“红色的鞋子”或图片上的型号','Try “blue sneaker” or a model number')}">${btn('v2-search','search',t('搜索图片','Search'),'primary')}</div>
 <div class="samples">${ref?`<span>${t('相似图片 · ','Similar to · ')}${esc(ref)}</span>`:info.demo?['红色的鞋子','blue sneaker','iPhone 15'].map((s,i)=>btn('v2-preset','',en&&i===0?'red sneakers':s,'',en&&i===0?'red sneakers':s)).join(''):''}${ref||searchPhoto.q?btn('v2-reset','close',t('清除','Clear')):''}</div><div id="photos">${waitText()}</div>`;
 const root=$('#photos');
 try{
  const data=await api('images',{q:searchPhoto.q,id:searchPhoto.id,data:searchPhoto.data,page:offset,expand:!!searchPhoto.expand});
  if(id!==epoch)return;
  root.innerHTML=(ref||searchPhoto.q?'<div class="photoMode">'+(searchPhoto.expand?t('已放宽筛选，可能包含弱相关结果','Broader results may include weak matches'):t('优先显示直接命中和高相关图片','Showing direct and close matches'))+btn('new-expand','search',searchPhoto.expand?t('收紧筛选','Strict results'):t('放宽筛选','Broaden search'))+'</div>':'')+(data.length?`<div class="photos">${data.map(f=>`<div class="photo"><button data-act="file" data-id="${f.id}"><img alt="${esc(f.name)}" data-thumb="${f.id}"><b>${esc(f.name)}</b></button><small>${esc(f.text||bytes(f.size))}</small>
  <div class="photobar">${f.similar?btn('v2-similar','images',t('找相似','Find similar'),'plain',f.id):''}${ico('reveal','folder',t('定位文件','Show file'),'',f.id)}</div></div>`).join('')}</div>`:empty('images',t('未找到可靠的图片匹配','No confident image matches'),t('试试其他描述，或扫描含图片的目录。','Try different words or scan a folder with pictures.')))+pager(data.length===24);
  fillThumbs(root)
 }catch(e){if(id===epoch)root.innerHTML=empty('info',messages()[e.message]||messages().failed)}
}
let scope='',chatLog=[],chatBusy=false,chatDraft='',chatSeq=0;
function resetChat(){chatSeq++;chatLog=[];chatDraft='';chatBusy=false;scope=''}
function resetStudio(){resetChat();resetPhotos()}
function chatPage(){
 const items=info.projects.map(p=>`<option value="${p.id}" ${scope===p.id?'selected':''}>${esc(title(p))}</option>`).join('');
 return heading(names().assistant,'',btn('v2-forget','refresh',t('清空对话','Clear chat')))+
 (!state.chat?empty('assistant',messages().nomodel):`<div class="talk panel">
 <div class="scope">${icon('assistant',21)} <strong>${state.runtime==='custom'?t('自选 GGUF','Custom GGUF'):'Qwen3-VL · 2B'} · ${modeName(state.runtime)}</strong><select id="scope" aria-label="${t('选择项目','Choose project')}" ${chatBusy?'disabled':''}><option value="">${t('整个项目库','Whole library')}</option>${items}</select></div>
 <div id="stream"></div>
 <div class="composer"><textarea id="ask" rows="2" maxlength="500" aria-label="${names().assistant}" placeholder="${t('输入问题，按 Enter 发送，Shift + Enter 换行','Ask a question. Enter to send, Shift + Enter for a new line.')}">${esc(chatDraft)}</textarea><div id="sendbtn"></div></div></div>
 <p class="chatnote">${t('模型按需加载。只参考本地索引片段，回答可能出错，请打开来源核实。切换范围会清空对话。','Loaded on demand. Verify answers against the linked excerpts. Changing scope clears the conversation.')}</p>`)
}
function prompts(){
 return scope?[t('这个项目有什么用？','What does this project do?'),t('交付前还要准备哪些资料？','Which delivery materials are missing?'),t('帮我写一个项目介绍','Draft a project introduction')]:[
 t('我的项目库里有哪些项目？','What projects do I have?'),info.demo?t('哪个项目可以核对供应商的商品图片？','Which project checks supplier photos?'):t('最近的项目还缺哪些交付材料？','What materials are missing for my recent projects?'),
 t('帮我写一份客户需求确认清单','Draft a client requirements checklist')]
}
function paintChat(){
 const area=$('#stream');if(!area)return;
 const bottom=area.scrollTop+area.clientHeight>=area.scrollHeight-50;
 const status={research:t('查找本地资料…','Searching local files…'),loading:t('加载本地模型…','Loading the local model…'),writing:t('正在生成…','Writing…'),stopped:t('已停止','Stopped')};
 area.innerHTML=chatLog.length?chatLog.map(m=>`<div class="question">${txt(m.q)}</div><div class="response">
 <b>${icon('match',18)} ${m.verified?t('交付检查 · 直接读取索引','Checklist · From index'):'ProjectBrain'}</b><div>${txt(m.text||'')}</div>
 ${m.error?`<p class="warning">${messages()[m.error]||messages().failed}</p>`:m.running||m.phase==='stopped'?`<small>${status[m.phase]||''}</small>`:''}
 ${m.truncated?`<small>${t('达到本轮输出上限，可以继续追问。','Output limit reached. Ask a follow-up.')}</small>`:''}
 ${m.sources?.length?`<details class="citations"><summary>${t('参考资料','Indexed context')} · ${m.sources.length}</summary>${m.sources.map((s,i)=>btn(s.project?'project':'file',s.project?'projects':'doc','['+(i+1)+'] '+s.name,'plain',s.id)).join('')}</details>`:''}</div>`).join(''):`<div class="chatintro"><img src="/logo.svg" width="52" alt=""><h2>${t('想了解哪些项目或文件？','What would you like to explore?')}</h2>${prompts().map((v,i)=>btn('v2-prompt','',v,'',i)).join('')}</div>`;
 $('#sendbtn').innerHTML=chatBusy?btn('v2-stop','close',t('停止','Stop')):btn('v2-send','next',t('发送','Send'),'primary');
 $('#scope').disabled=chatBusy;
 if(bottom||!chatLog.length)area.scrollTop=area.scrollHeight
}
async function submitChat(text){
 if(chatBusy||!text.trim())return;
 const seq=++chatSeq;
 const item={q:text.trim(),running:true,phase:'research'};
 chatLog.push(item);if(chatLog.length>24)chatLog.shift();
 chatDraft='';$('#ask').value='';chatBusy=true;paintChat();$('#stream').scrollTop=$('#stream').scrollHeight;
 try{
  let res=await api('ask',{q:item.q,pid:scope,en});
  while(seq===chatSeq){
   if(item.turn&&item.turn!==res.turn){resetChat();break}
   Object.assign(item,res);paintChat();
   if(!res.running)break;
   await new Promise(r=>setTimeout(r,300));res=await api('answer')
  }
 }catch(e){item.error=e.message;item.running=false}
 finally{if(seq===chatSeq){chatBusy=false;paintChat();$('#ask')?.focus()}}
}
async function changeScope(pid){
 await api('stopchat',{reset:true});
 resetChat();scope=pid;go('assistant')
}
async function studioAct(x,el){
 const id=el.dataset.id;
 if(x==='v2-kind')go('files',{kind:id});
 if(x==='v2-diff')return diffDialog(el);
 if(x==='v2-upload')$('#photoFile').click();
 if(['v2-preset','v2-reset','v2-search','v2-similar'].includes(x)){
  resetPhotos();offset=0;
  if(x==='v2-similar'){searchPhoto.id=id;searchPhoto.name=el.closest('.photo').querySelector('b').textContent}
  if(x==='v2-preset')searchPhoto.q=id;
  if(x==='v2-search')searchPhoto.q=$('#photoQ').value.trim();
  render()
 }
 if(x==='v2-askproject')return changeScope(id);
 if(x==='v2-forget')return changeScope(scope);
 if(x==='v2-send')return submitChat($('#ask').value);
 if(x==='v2-prompt')return submitChat(prompts()[Number(id)]);
 if(x==='v2-stop'){const r=await api('stopchat');if(chatLog.length){chatSeq++;Object.assign(chatLog.at(-1),r);chatBusy=false;paintChat()}}
}
document.addEventListener('input',e=>{if(e.target.id==='ask')chatDraft=e.target.value});
document.addEventListener('change',e=>{
 if(e.target.id==='scope')changeScope(e.target.value).catch(error);
 if(e.target.id==='photoFile'){
  const file=e.target.files[0];if(!file)return;
  if(file.size>8*1024*1024||!file.size)return toast(messages().badimage);
  const read=new FileReader();
  read.onload=()=>{if(e.target.isConnected){resetPhotos();searchPhoto.name=file.name;searchPhoto.data=read.result.split(',')[1];offset=0;render()}};
  read.onerror=()=>toast(messages().badimage);read.readAsDataURL(file)
 }
});
document.addEventListener('keydown',e=>{
 if(e.isComposing||modal.open||e.key!=='Enter'||e.shiftKey)return;
 if(e.target.id==='ask'){e.preventDefault();submitChat(e.target.value).catch(error)}
 if(e.target.id==='photoQ'){e.preventDefault();studioAct('v2-search',e.target).catch(error)}
});
