'use strict';
const topicList=arr=>arr.map(k=>topicNames()[k]||k);
const sentence=arr=>arr.join(t('、',', '));
function sampleQuestions(){return [
 t('客户想检测商品图的颜色和型号，并导出 Excel 报告','Review product photos for color and model mismatches and export Excel'),
 t('从一批 PDF 回单里提取单号和金额','Extract amounts and IDs from PDF receipts'),
 t('识别训练视频里的羽毛球挥拍动作','Analyze badminton swing technique from training videos')
]}
function matchPage(){
 return heading(names().match)+`<p class="lead">${t('粘贴客户需求，查找可复用的项目。需求仅在本次页面中处理。','Paste a client brief to find reusable work. The text stays in this session.')}</p>
 <div class="panel brief"><textarea id="brief" aria-label="${names().match}" maxlength="900" placeholder="${t('例如，需要对照商品表核对几千张供应商来图，标出颜色不符的商品…','Describe a task, the required tools and the expected deliverables…')}">${esc(brief)}</textarea>
 <div class="bottom"><small id="len">${brief.length} / 900</small>${btn('match','match',t('匹配项目','Find projects'),'primary')}</div></div>
 <div class="samples">${t('试一试','Try')}${sampleQuestions().map((x,i)=>btn('question','',[t('商品核图','Product QA'),t('回单识别','Receipt OCR'),t('运动分析','Sports video')][i],'',i)).join('')}</div>
 <div id="matched">${matchResults()}</div>`
}
function matchResults(){
 if(!matches)return '';
 const material=matches.files?.length?'<div class="sub">'+t('可能相关的文件','Related files')+'<span>'+t('仅供本地核对，分享前请脱敏。','Check for confidential data before sharing.')+'</span></div><div class="panel">'+matches.files.map(fileRow).join('')+'</div>':'';
 if(!matches.matches.length)return material+empty('match',t('没有找到可靠的匹配','No strong matches'),t('试试更具体的业务词，或添加相关项目目录。','Try a more specific description or add relevant folders.'));
 return `<div class="sub">${t('候选项目','Candidates')} · ${matches.matches.length}<span>${t('仅供筛选，请逐项核实','Check each claim before sharing')}</span></div>`+
 matches.matches.map((m,i)=>{
  const p=project(m.id);if(!p)return '';
  const hit=m.hit.length?topicList(m.hit):m.words;
  return `<section class="panel result"><div class="headline">${art(p)}<div><h3>${esc(title(p))}</h3><p>${esc(desc(p))}</p></div></div>
  <div class="clue"><b>${t('匹配线索','Signals')}</b><span>${esc(sentence(hit)||t('项目简介语义接近','Related description'))}</span></div>
  ${m.proof?.length?'<div class="clue"><b>'+t('资料摘录','Excerpts')+'</b><span>'+esc([...new Set(m.proof)].slice(0,2).join(' · '))+'</span></div>':''}
  <div class="clue"><b>${t('待核实','Verify')}</b><span>${esc(sentence(topicList(m.missing))||t('确认实际数据、验收标准和交付范围','Confirm data, acceptance criteria and scope'))}</span></div>
  <div class="actions">${btn('project','book',t('查看依据','Review evidence'),'',p.id)}${btn('draft','copy',t('生成介绍草稿','Draft introduction'),'',i)}</div></section>`
 }).join('')+material
}
function draft(i){
 const m=matches.matches[i],p=project(m.id),s=sentence(m.hit.length?topicList(m.hit):m.words);
 const cn=`相关案例 · ${title(p)}\n${desc(p)}\n${p.tech.length?'技术栈包括 '+sentence(p.tech)+ '。':''}\n${s?'与这次需求相关的方向有'+s+'。':''}建议先用一小批脱敏样本确认效果。${m.missing.length?'以下内容仍需单独验证：'+sentence(topicList(m.missing))+'。':''}`;
 const eng=`Related work · ${title(p)}\n${desc(p)}\n${p.tech.length?'Tools include '+sentence(p.tech)+'.':''}\n${s?'Relevant areas include '+s+'. ':''}I suggest a small, anonymized sample to check results. ${m.missing.length?'We still need to verify '+sentence(topicList(m.missing))+'.':''}`;
 popup(t('项目介绍草稿','Project introduction'),`<p class="muted">${t('由索引资料整理。请检查客户信息和能力描述，复制后自行使用。','Review this template for accuracy and sensitive data before use.')}</p><textarea id="draft">${esc((info.demo?t('【示例草稿】','[Sample] '):'')+(en?eng:cn))}</textarea><div class="actions">${btn('copydraft','copy',t('复制草稿','Copy draft'),'primary')}</div>`)
}
const metric=(a,b)=>`<div class="metric"><small>${a}</small><b>${b}</b></div>`;
function settingsPage(){
 return heading(names().settings,'',add())+
 `<div class="sub">${t('个人库目录','My folders')} <span>${t('仅索引选定目录','Selected folders only')}</span></div>
 <section class="panel">${state.folders.length?state.folders.map((p,i)=>`<div class="rootrow">${icon('folder')}<span>${esc(p)}</span>${btn('folder-open','files',t('浏览','Browse'),'',i)}${btn('remove','',t('移除','Remove'),'plain',i)}</div>`).join(''):`<p class="inset">${t('还没有添加目录。示例与个人文件分开保存。','No folders yet. Sample data stays separate.')}</p>`}</section>
 <div class="sub">${info.demo?t('示例库','My samples'):t('个人库','My library')}<span>${t('最后扫描','Last scan')} ${date(info.updated)}</span></div>
 <div class="panel inset"><div class="metrics">${metric(t('已索引文件','Files'),num(info.files))}${metric(t('文件总大小','Total size'),bytes(info.size))}${metric(t('提取文本','Text previews'),num(info.read))}${metric(t('语义向量','Embeddings'),num(info.embeddings))}</div>
 <p>${t('最近一次耗时','Last scan')} ${info.elapsed}s　·　${t('复用','Reused')} ${num(info.reused)}　·　${t('跳过','Excluded')} ${num(info.skipped)}　·　${t('读取受限','Read limits')} ${num(info.warnings)}</p>
 ${info.capped?'<p>'+t('已达到扫描上限，请选择更小的目录。','Index limit reached. Choose a smaller folder.')+'</p>':''}
 <div class="actions">${btn('library','layers',t('切换库','Change library'))}${btn('scan','refresh',t('重新扫描','Rescan'),'primary')}</div></div>
 ${devicePanel()}
 <div class="sub">${t('本地与隐私','Local data & privacy')}</div>
 <div class="panel inset policy"><p>${t('扫描只读。仅在确认整理或撤销时移动选中的文件。路径、文本片段、向量与整理记录未加密，保存在','Scanning is read-only. Confirmed filing and undo move files. Paths, text, embeddings and history are unencrypted at')} <code>${esc(state.home)}</code></p>
 <p>${t('单库最多 5 万个文件、1,500 个项目、16,000 份文本。每份最多 30 万字，全库正文上限约 1.1 亿字。PDF 最多 80 页，Office 与 PDF 限 24 MB。最多分析 600 张图片。','Limits per library · 50,000 files, 1,500 projects and 16,000 documents. Up to 300,000 characters per file and 110 million total. PDFs up to 80 pages. Office and PDF up to 24 MB. Up to 600 images.')}</p>
 <p>${t('文字问答在本机按需启动，省内存和 CPU 模式闲置 45 秒释放模型，常驻模式保留 5 分钟。切换库或重新扫描会清空当前对话。上传的参考图仅用于本次本地检索。','On-device chat loads on demand and unloads after 45 idle seconds or five minutes in performance mode. Switching libraries or scanning clears the conversation. Reference images are used only for local search.')}</p>
 <p>${t('语义检索覆盖前 500 个项目和优先选出的 2,400 个文件开头。其余内容可按关键词检索。排除常见密钥文件、依赖目录与链接，仍请避开敏感目录。文件变化后需手动更新。','Semantic indexing covers up to 500 projects and 2,400 prioritized file openings. Keyword search remains available. Common secret files, dependencies and links are skipped. Avoid sensitive folders. Rescan manually after changes.')}</p>
 <div class="actions">${state.folders.length?btn('clear','',t('清空个人索引','Clear my index'),'danger'):''}${btn('quit','exit',t('退出程序','Quit'))}</div></div>
 <footer>ProjectBrain · v${esc(state.version)} · ${t('本地运行','Running locally')}</footer>`
}
function switchDialog(){
 const one=(d,svg,name,note)=>`<button class="choice" data-act="switch" data-id="${d?'demo':'user'}">${icon(svg,23)}<span><b>${name}</b><small>${note}</small></span>${info.demo===d?icon('check'):icon('next')}</button>`;
 popup(t('选择项目库','Choose library'),one(false,'local',t('个人库','My library'),t('已添加 '+state.folders.length+' 个目录',state.folders.length+' indexed folders'))+one(true,'layers',t('示例库','Sample library'),t('六组模拟项目资料，独立于真实索引','Six sample projects, separate from your files'))+`<div class="actions">${add()}</div>`)
}
function addDialog(){
 popup(t('添加本地目录','Add a local folder'),`<p class="muted">${t('请选择一个项目或资料目录。首次可先试一个小文件夹。','Choose a project or document folder. Start with a small folder.')}</p>
 <label class="field">${t('文件夹路径','Folder path')}<span><input id="path" placeholder="D:\\Projects" autocomplete="off">${state.canPick?btn('browse','folder',t('浏览','Browse')):''}</span></label>
 <div class="policy"><p>${t('仅读取文件。路径、部分正文和向量将保存在本机，未加密。跳过常见依赖、密钥和链接，请避开敏感目录。','Only reads source files. File paths, excerpts and embeddings are saved locally without encryption. Avoid sensitive folders.')}</p><p>${t('单库上限 5 万个文件。更新时复用未变文本，保留上一份结果直到扫描成功。','Up to 50,000 files. Unchanged text is reused. The previous index is kept until the scan succeeds.')}</p></div>
 <div class="actions">${btn('close','',t('取消','Cancel'))}${btn('start','search',t('开始扫描','Start scan'),'primary')}</div>`);
 $('#path').focus()
}
function projectDialog(p){
 const g=p.git;
 const gitInfo=[g.branch,g.commit,g.linked?t('关联工作树','Linked worktree'):''].filter(Boolean).map(esc).join(' · ');
 const tracked=g.tracking?t('本地记录的 origin/'+g.branch+' · '+g.tracking,'Cached origin/'+g.branch+' · '+g.tracking)+(g.commit===g.tracking?t('　提交一致',' · Same commit'):t('　提交不同',' · Different commit')):'';
 const same=info.projects.filter(a=>a.id!==p.id&&g.remote&&g.remote===a.git.remote);
 popup(title(p),`<div class="detail">${art(p)}<div><p>${esc(desc(p))}</p><div class="tags">${p.tech.map(x=>'<span class="tag">'+esc(x)+'</span>').join('')}</div></div></div>
 <div class="info"><small>${t('项目路径','Folder')}</small><span>${esc(p.path)}</span>${ico('copydir','copy',t('复制路径','Copy path'),'',p.id)}</div>
 <div class="info"><small>${t('识别来源','Detected by')}</small><span>${esc(p.marker)}${p.alias&&!info.demo?'　·　'+esc(p.alias):''}　·　${projectFiles(p)}　·　${bytes(p.size)}</span></div>
 ${gitInfo?`<div class="info"><small>Git</small><span>${gitInfo}</span></div>`:''}
 ${tracked?'<div class="info"><small>origin</small><span>'+esc(tracked)+'</span></div>':''}
 ${same.length?`<p>${t('相同仓库','Same repository')} · ${same.map(x=>esc(x.path)).join(' / ')}</p>`:''}
 <div class="actions">${btn('v2-askproject','assistant',t('问这个项目','Ask about project'),'',p.id)}${github(p)}${btn('reveal','folder',t('定位目录','Show folder'),'',p.id)}${btn('projectfiles','files',t('浏览文件','Browse files'),'primary',p.id)}</div>
 ${projectInsights(p)}
 ${p.versions.length?`<div class="sub">${names().versions}</div>${evidence(p.versions)}`:''}
 <div class="sub">${t('项目资料','Project files')}</div><div id="evidence">${waitText()}</div>`,true);
 const id=++reqId;
 api('query',{pid:p.id}).then(res=>{
  if(id!==reqId||!$('#evidence'))return;
  const list=res.files.sort((a,b)=>Number(!/^readme/i.test(a.name))-Number(!/^readme/i.test(b.name)));
  $('#evidence').innerHTML=list.slice(0,6).map(fileRow).join('')||'—'
 }).catch(error)
}
let fileDetail=null;
function textPreview(f){
 const content=f.text||'';
 if(!content)return t('已索引文件名与路径。当前没有可读取的文本片段。','Name and path indexed. No text preview is available.');
 const needle=page==='search'?q.trim().replace(/^["“]|["”]$/g,''):'';
 const snippet=page==='search'?files.find(x=>x.id===f.id)?.snippet:'';
 const hit=needle?content.toLowerCase().indexOf(needle.toLowerCase()):-1;
 const pos=hit>=0?hit:snippet?content.indexOf(snippet):0;
 const start=Math.max(0,pos-90),end=start+32000;
 const slice=hit<0?esc(content.slice(start,end)):esc(content.slice(start,hit))+'<mark>'+esc(content.slice(hit,hit+needle.length))+'</mark>'+esc(content.slice(hit+needle.length,end));
 return (start?'…':'')+slice+(content.length>end?'…':'')
}
async function showFile(id){
 const rid=++reqId;
 const f=await api('file',{id});if(rid!==reqId)return;
 fileDetail=f;
 popup(f.name,`<p class="path">${esc(f.path)}</p><div class="meta">${esc(date(f.modified))} · ${bytes(f.size)} · ${kinds()[f.kind]}</div>
 ${!f.unchanged?`<p class="warning">${t('原文件已变化或不可用，以下为上次扫描结果。','Source changed or unavailable. This preview is from the previous scan.')}</p>`:''}
  ${f.kind==='image'&&f.unchanged?'<img class="fullphoto" data-thumb="'+id+'" alt="">':''}
 <div class="preview">${textPreview(f)}</div>
 <div class="actions">${f.pid?btn('project','back',t('所属项目','Project'),'',f.pid):''}${btn('copypath','copy',t('复制路径','Copy path'))}${btn('reveal','folder',t('定位文件','Show file'),'primary',id)}</div>`,true);
 if(f.kind==='image')fillThumbs(modal,true)
}
function progress(j){
 const area=$('#progress');if(!area)return;
 const label={repair:t('补建语义索引','Restoring semantic search'),visual:t('分析图片与文字','Reading images and text'),walk:t('扫描文件','Indexing files'),hash:t('核验重图与文件','Checking duplicates'),project:t('分析项目','Analyzing projects'),embed:t('生成语义索引','Embedding content'),save:t('正在保存','Saving')};
 area.innerHTML=`<div class="progress"><i class="spinner"></i><span>${j.sample?t('示例库 · ','Samples · '):''}${label[j.phase]||''}　${num(j.done||0)}${j.total?' / '+num(j.total):''}</span><small>${esc(j.note)}</small>${btn('cancel','',t('取消','Cancel'),'plain')}</div>`
}
async function watch(j){
 if(watching)return;
 watching=true;
 try{
  while(j.running){
    state.job=j;progress(j);
    await new Promise(r=>setTimeout(r,390));
    j=await api('status')
  }
  await load(false);
  if(j.error==='vectorfailed')toast(t('语义索引未能完成。仍可按文件名和正文搜索，稍后可更新索引重试。','Semantic indexing failed. Keyword search is available. Rescan to retry.'));
  else if(j.error)toast(messages()[j.error]||messages().failed);
  else if(j.repair)toast(t('语义索引已恢复','Semantic search restored'));
  else toast(info.capped?t('已到扫描上限，请缩小目录。','Index limit reached. Choose a smaller folder.'):t('索引完成 · '+num(info.files)+' 个文件','Indexed '+num(info.files)+' files'))
 }finally{watching=false}
}
async function load(first){
 state=await api('state');info=state.info;prefs=state.prefs||{};
 en=!!prefs.en;layout=prefs.layout||'grid';document.documentElement.lang=en?'en':'zh-CN';
 if(first||!state.job.error){matches=null;brief='';resetStudio();go('home')}
 else draw();
 if(state.job.running)watch(state.job).catch(error)
}
async function startScan(op,d={}){
 const job=await api(op,d);resetStudio();close();await watch(job)
}
function confirmAction(op,name,msg,d={}){
 pending={op,d};
 popup(name,`<p>${esc(msg)}</p><div class="actions">${btn('close','',t('取消','Cancel'))}${btn('confirm','',name,'primary')}</div>`)
}
async function copyText(str){await navigator.clipboard.writeText(str);toast(t('已复制','Copied'))}
async function act(x,el){
 const id=el.dataset.id;
 if(x.startsWith('new-'))return newAct(x,el);
 if(x.startsWith('v2-'))return studioAct(x,el);
 if(x==='close'){close();return}
 if(x==='folder-open')return openFolder(Number(id));
 if(x==='nav'||x==='settings'){go(x==='nav'?id:'settings');return}
 if(x==='lang'){prefs.en=en=!en;document.documentElement.lang=en?'en':'zh-CN';draw();await persist();return}
 if(x==='menu'||x==='hidenav'){document.body.classList.toggle('expanded',x==='menu');return}
 if(x==='library'){switchDialog();return}
 if(x==='switch'){await api('switch',{demo:id==='demo'});close();await load(true);return}
 if(x==='add'){addDialog();return}
 if(x==='browse'){el.disabled=true;try{const p=await api('choose');if(p&&$('#path'))$('#path').value=p}finally{el.disabled=false}return}
 if(x==='start'){if(!$('#path').value.trim()){toast(messages().folder);return}await startScan('add',{path:$('#path').value});return}
 if(x==='scan'){await startScan('scan');return}
 if(x==='cancel'){await api('cancel');return}
 if(x==='remove'||x==='clear'){
  const path=state.folders[Number(id)];
  confirmAction(x,x==='clear'?t('清空个人索引','Clear my index'):t('移除目录','Remove folder'),(path?path+'\n':'')+t('将移除对应索引和整理撤销记录，不会移动文件。如需撤销整理，请先到文件整理页面操作。','This also clears the corresponding undo history. Undo any filing first. No files are moved.'),path?{path}:{});return
 }
 if(x==='quit'){confirmAction('quit',t('退出程序','Quit'),t('结束本地服务，未完成的扫描将取消。','End the local service and cancel any pending scan.'));return}
 if(x==='confirm'){
  if(pending.op==='quit'){await api('quit');close();shell.innerHTML=empty('check',t('已退出','Workspace closed'),t('可关闭本页，使用 ProjectBrain 重新打开。','Close this tab and reopen via the launcher.'));return}
  await startScan(pending.op,pending.d);return
 }
 if(x==='clearq'){searchTarget('');$('#q').focus();return}
 if(x==='tab'){tab=id;render();return}
 if(x==='kind'){kind=id;offset=0;render();return}
 if(x==='list'||x==='grid'){prefs.layout=layout=x;render();await persist();return}
 if(x==='star'){prefs.starred=starred().includes(id)?starred().filter(k=>k!==id):[...starred(),id];render();await persist();return}
 if(x==='project'){projectDialog(project(id));return}
 if(x==='projectfiles'){go('files',{owner:id});return}
 if(x==='file'){await showFile(id);return}
 if(x==='reveal'){await api('reveal',{id});return}
 if(x==='copydir'){await copyText(project(id).path);return}
 if(x==='copypath'){await copyText(fileDetail.path);return}
 if(x==='next'||x==='prev'){offset+=x==='next'?1:-1;window.scrollTo(0,0);render();return}
 if(x==='draft'){draft(Number(id));return}
 if(x==='copydraft'){await copyText($('#draft').value);return}
 if(x==='match'||x==='question'){
  if(x==='question')brief=sampleQuestions()[Number(id)];
  if(!brief.trim()){$('#brief').focus();return}
  const idNow=++epoch;
  $('#brief').value=brief;$('#len').textContent=brief.length+' / 900';$('#matched').innerHTML=waitText();
  const res=await api('brief',{q:brief});
  if(idNow===epoch){matches=res;$('#matched').innerHTML=matchResults()}
 }
}
document.addEventListener('click',e=>{
 if(e.target.closest('a'))return;
 const b=e.target.closest('[data-act]');if(b)act(b.dataset.act,b).catch(error)
});
document.addEventListener('input',e=>{
 if(e.target.id==='brief'){++epoch;matches=null;brief=e.target.value;$('#matched').innerHTML='';$('#len').textContent=brief.length+' / 900'}
 if(e.target.id==='q'){
  clearTimeout(timer);++epoch;
  const val=e.target.value;
  timer=setTimeout(()=>{
   if(e.isComposing||!e.target.isConnected)return;
   const pos=e.target.selectionStart;
   searchTarget(val);$('#q').focus();$('#q').setSelectionRange(pos,pos);
  },300)
 }
});
document.addEventListener('change',e=>{if(e.target.id==='sort'){sort=e.target.value;render()}});
document.addEventListener('keydown',e=>{
 if(e.isComposing)return;
 if(modal.open){
  if(e.key==='Enter'&&e.target.id==='path')act('start',e.target).catch(error);
  return
 }
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();$('#q')?.select()}
 if(e.key==='Enter'&&e.target.id==='q'){clearTimeout(timer);const val=e.target.value;searchTarget(val);$('#q').focus()}
 if(e.key==='Escape'){document.body.classList.remove('expanded');if(q)searchTarget('')}
});
load(true).catch(e=>{shell.innerHTML=empty('info',messages()[e.message]||messages().offline)})
