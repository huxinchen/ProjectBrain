'use strict';
const $=s=>document.querySelector(s), shell=$('#shell'), modal=$('#modal');
const key=location.hash.slice(1)||sessionStorage.getItem('access');
if(location.hash){sessionStorage.setItem('access',key);history.replaceState(null,'','/')}
const lang=()=>document.documentElement.lang;
let en=false;
const t=(zh,eng)=>en?eng:zh;
const esc=s=>String(s??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
const cleanId=s=>String(s||'').replace(/[^a-zA-Z0-9_-]/g,'');
function txt(s){return esc(s).replaceAll('\n','<br>')}
const num=n=>Number(n).toLocaleString(en?'en-US':'zh-CN');
function bytes(n){let i=0;while(n>=1024&&i<4){n/=1024;i++}return (i?n.toFixed(n<10?1:0):n)+' '+['B','KB','MB','GB','TB'][i]}
function date(v){if(!v)return '—';const d=new Date(v*1000);return d.toLocaleDateString(en?'en-US':'zh-CN',{month:en?'short':'numeric',day:'numeric',year:'numeric'})}
function title(p){return en&&p.enTitle?p.enTitle:p.title}
function desc(p){return (en&&p.enDesc?p.enDesc:p.desc)||t('未找到项目简介，打开查看文件与技术栈。','Open the project to explore files and technologies.')}
const project=id=>info.projects.find(p=>p.id===id);
const projectFiles=p=>t(num(p.count)+' 个文件',num(p.count)+' files');
const names=()=>({folders:t('目录库','Folders'),filing:t('文件整理','Organize'),home:t('工作台','Overview'),assistant:t('本地问答','AI assistant'),images:t('图片搜索','Image search'),delivery:t('交付检查','Delivery check'),projects:t('项目库','Projects'),files:t('全部文件','All files'),match:t('需求匹配','Brief matcher'),dups:t('重复文件','Duplicates'),versions:t('版本记录','Versions'),settings:t('索引设置','Index settings'),search:t('搜索结果','Search results')});
const kinds=()=>({doc:t('文档','Documents'),code:t('代码','Code'),image:t('图片','Images'),media:t('音视频','Media'),package:t('安装包与归档','Packages'),other:t('其他','Other')});
const topicNames=()=>({parking:t('车牌与停车','Parking'),payment:t('支付','Payments'),membership:t('会员积分','Loyalty'),agriculture:t('农业','Agriculture'),food:t('餐饮','Food services'),speech:t('语音','Speech'),crm:t('客户管理','CRM'),industrial:t('工业检测','Industrial inspection'),ocr:t('文字识别','OCR'),vision:t('图片处理','Images'),color:t('颜色','Color'),modelno:t('型号与编号','Model / ID'),product:t('商品','Products'),sheet:'Excel',annotation:t('图片标注','Annotations'),sport:t('运动训练','Sport'),pose:t('姿态动作','Pose'),video:t('视频','Video'),audit:t('核对','Review'),report:t('报告导出','Export'),trade:t('单据金额','Billing'),site:t('网站','Web'),local:t('离线','Offline'),data:t('统计图表','Charts'),warehouse:t('仓储物流','Logistics'),hardware:t('硬件','Hardware'),mobile:t('移动端','Mobile'),files:t('归档查重','File organization'),pdf:'PDF',chat:t('智能问答','AI chat')});
const messages=()=>({expiredplan:t('目录或预览已变化，请刷新预览后再确认。','Refresh the preview and confirm again.'),filinglog:t('无法读取整理记录，已停止操作。','Cannot read filing history. Operation stopped.'),nomodel:t('请使用包含本地问答模型的完整版本。','Install the complete offline package to use chat.'),chatlength:t('请填写 1–500 个字。','Enter 1–500 characters.'),chatfailed:t('生成失败，请清空对话后重试。','Could not finish. Clear the chat and try again.'),badimage:t('请选择 8 MB 以内的普通图片。','Choose a supported image up to 8 MB.'),noimages:t('缺少图片模型。','Image model unavailable.'),denied:t('会话已失效，请从启动窗口重新打开。','Session expired. Reopen via the launcher.'),busy:t('正在扫描，请稍等。','Scan in progress.'),folder:t('目录不可用。请检查所有已选路径和权限。','Folder unavailable. Check paths and access.'),local:t('请选择本机上已下载的普通文件夹。','Choose a fully local directory.'),private:t('不能选择索引存储目录。','Choose a folder outside index storage.'),overlap:t('这个目录与已选目录重叠。','Folder overlaps an existing folder.'),cancelled:t('已取消，原索引已保留。','Cancelled. Previous index preserved.'),gone:t('文件已变化，请重新扫描。','Source changed. Please rescan.'),platform:t('当前环境不支持此操作。','Not available in this environment.'),offline:t('服务已关闭，请重新打开 ProjectBrain。','Reopen ProjectBrain to reconnect.'),failed:t('操作未完成，请检查文件和剩余空间。','Could not finish. Check files and disk space.')});
async function api(op,data={}){
 let r;try{r=await fetch('/api/'+op,{method:'POST',headers:{'Content-Type':'application/json','X-ProjectBrain':key},body:JSON.stringify(data)})}catch{throw Error('offline')}
 const body=await r.json();if(body.error)throw Error(body.error);return body.data;
}
let page='projects', state, info, tab='all', layout='grid', sort='recent', q='',kind='',owner='',offset=0,brief='',matches=null;
let timer,notice,epoch=0,watching=false,pending=null,files=[],duplist=[],selection='',reqId=0,prefs={};
const starred=()=>prefs.starred||[];
const ico=(op,svg,label,cls='',id='')=>`<button data-act="${op}" data-id="${esc(id)}" class="icon ${cls}" title="${esc(label)}" aria-label="${esc(label)}">${icon(svg)}</button>`;
const btn=(a,svg,text,cls='',id='')=>`<button class="btn ${cls}" data-act="${a}" data-id="${esc(id)}">${svg?icon(svg,17):''}${esc(text)}</button>`;
const tags=p=>p.tech.length?p.tech.slice(0,3).map(x=>`<span class="tag">${esc(x)}</span>`).join(''):`<span class="tag">${t('文件夹','Folder')}</span>`;
function toast(m){const el=$('#status');(modal.open?modal:document.body).append(el);el.innerText=m;el.classList.add('show');clearTimeout(notice);notice=setTimeout(()=>el.classList.remove('show'),3200)}
function error(e){toast(messages()[e.message]||messages().failed)}
function close(){reqId++;if($('#status'))document.body.append($('#status'));modal.close();modal.innerHTML=''}
function popup(name,content,wide=false){
 if($('#status'))document.body.append($('#status'));
 modal.className=wide?'wide':'';
 modal.innerHTML=`<div class="mhead"><h2>${esc(name)}</h2>${ico('close','close',t('关闭','Close'))}</div><div class="mbody">${content}</div>`;
 if(!modal.open)modal.showModal();modal.scrollTop=0;
}
modal.addEventListener('cancel',e=>{e.preventDefault();close()});
modal.addEventListener('click',e=>{if(e.target===modal){const b=modal.getBoundingClientRect();if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)close()}});
async function persist(){try{await api('prefs',prefs)}catch(e){error(e)}}
function empty(svg,h,n='',action=''){return `<div class="empty"><div class="tile">${icon(svg,27)}</div><h3>${esc(h)}</h3><p>${esc(n)}</p>${action}</div>`}
const add=()=>btn('add','plus',t('添加目录','Add folder'),'primary');
function draw(){
 const nav=(k)=>`<button class="nav ${(k==='folders'&&currentRoot())||(!currentRoot()&&page===k)?'active':''}" data-act="nav" data-id="${k}">${icon(k,19)}${names()[k]}${k==='projects'||k==='dups'||k==='folders'?`<small>${num(k==='folders'?state.folders.length:k==='projects'?info.projects.length:info.duplicates)}</small>`:''}</button>`;
 const label=info.demo?t('示例库','Sample library'):t('个人库','My library');
 shell.innerHTML=`<aside class="sidebar"><div class="brand"><img src="/logo.svg" alt="" width="34">ProjectBrain</div>
 <button data-act="library" class="switch">${icon(info.demo?'layers':'local',18)}<span>${label}</span>${icon('more',16)}</button>
 <section><h4>${t('工作空间','WORKSPACE')}</h4>${['home','folders','projects','files','images','assistant'].map(nav).join('')}</section>
 <section><h4>${t('管理工具','TOOLS')}</h4>${['filing','match','dups','versions','delivery'].map(nav).join('')}</section>
 <div class="spacer"></div>
 <button class="engine" data-act="settings"><i></i><span>${state.model&&info.embeddings?t('本地 AI 已就绪','Local AI ready'):t('本地索引','On-device index')}<small>${state.model?(state.chat?'Qwen · CLIP · E5':'Multilingual E5'):t('关键词模式','Keyword mode')}</small></span>${icon('shield',17)}</button>
 <section class="last">${nav('settings')}${ico('quit','exit',t('退出程序','Quit'))}</section></aside>
 <div data-act="hidenav" class="scrim"></div>
 <div class="main"><header>${ico('menu','menu',t('菜单','Menu'),'menu')}
 <label class="search">${icon('search',19)}<input id="q" value="${esc(q)}" maxlength="240" aria-label="${t('搜索','Search')}" placeholder="${currentRoot()?esc(t('在 '+folderName(currentRoot())+' 中搜索…','Search '+folderName(currentRoot())+'…')):t('搜索项目、文件，或描述你想找的内容…','Find a project, a file, or describe what you need…')}">
 ${q?ico('clearq','close',t('清空搜索','Clear search')):'<kbd>Ctrl K</kbd>'}</label>
 <div class="right">${btn('lang','globe',t('EN','中文'),'plain language')}${add()}</div></header>
 <main><div id="progress"></div><div id="content"></div></main></div>`;
 if(state.job.running)progress(state.job);
 else if(info.capped||info.warnings)$('#progress').innerHTML='<button class="hint" data-act="settings">'+icon('info',15)+(info.capped?t('达到索引上限，查看详情','Scan limit reached · Details'):t('部分文件无法提取，查看索引详情','Some files could not be read · Details'))+'</button>';
 render()
}
function heading(label,n='',controls=''){return `<div class="heading"><h1>${esc(label)}${n!==''?`<span class="count">${num(n)}</span>`:''}</h1><div class="actions">${controls}</div></div>`}
function go(k,opts={}){
 if(modal.open)close();
 folderIndex=Number.isInteger(opts.folder)?opts.folder:-1;
 page=k;kind=opts.kind||'';owner=opts.owner||'';offset=0;q=opts.q||'';tab='all';
 document.body.classList.remove('expanded');window.scrollTo(0,0);draw()
}
function render(){
 const here=$('#content');if(!here)return;
 const id=++epoch;
 if(page==='home')here.innerHTML=dashboard();
 if(page==='folders')here.innerHTML=foldersPage();
 if(page==='folders'||page==='home')fillFolderCounts(info).catch(error);
 if(page==='filing')filingPage(id,here).catch(error);
 if(page==='delivery')here.innerHTML=deliveryPage();
 if(page==='images')imagesPage(id,here).catch(error);
 if(page==='assistant'){here.innerHTML=chatPage();paintChat()}
 if(page==='projects')here.innerHTML=projectPage();
 if(page==='files'||page==='search')searchPage(id,here).catch(error);
 if(page==='versions')here.innerHTML=versionsPage();
 if(page==='dups')dupsPage(id,here).catch(error);
 if(page==='settings')here.innerHTML=settingsPage();
 if(page==='match')here.innerHTML=matchPage()
}
function star(p){
 const on=starred().includes(p.id);
 return ico('star','star',on?t('取消收藏','Unpin'):t('收藏项目','Pin project'),on?'pin saved':'pin',p.id)
}
function github(p,small=false){
 const href=p.git.remote;
 if(!/^https:\/\/github\.com\/[A-Za-z0-9._-]+\/[A-Za-z0-9._-]+$/.test(href))return '';
 return `<a class="${small?'gh':'btn'}" href="${esc(href)}" target="_blank" rel="noopener noreferrer" title="${esc(href)}" aria-label="GitHub · ${esc(title(p))}">${icon('git',small?17:18)}${small?'':'GitHub '+icon('open',13)}</a>`
}
function tile(p){
 return `<article class="project" data-act="project" data-id="${p.id}">${art(p)}${star(p)}
 <div class="cardbody"><div class="project-title"><h3><button data-act="project" data-id="${p.id}">${esc(title(p))}</button></h3>${p.version?`<code>v${esc(p.version)}</code>`:''}${github(p,true)}</div>
 <p>${esc(desc(p))}</p><div class="tags">${tags(p)}</div></div></article>`
}
function grid(items){
 return `<div class="cards ${layout}">${items.map(tile).join('')}</div>`
}
function view(){
 return `<div class="toggle">${ico('grid','projects',t('卡片视图','Grid'),layout==='grid'?'selected':'')}${ico('list','list',t('列表视图','List'),layout==='list'?'selected':'')}</div>`
}
function projectPage(){
 let ps=info.projects.filter(p=>tab==='all'||tab==='pinned'&&starred().includes(p.id)||tab==='repo'&&p.git.remote||tab==='local'&&!p.git.remote);
 if(sort==='name')ps.sort((a,b)=>title(a).localeCompare(title(b),lang()));
 if(sort==='files')ps.sort((a,b)=>b.count-a.count);
 const pick=(k,label)=>`<button class="tab ${tab===k?'active':''}" data-act="tab" data-id="${k}">${label}</button>`;
 let headingText=t('项目库','Projects');
 const sortbox=`<label class="sort">${icon('sort',17)}<select id="sort" aria-label="${t('排序','Sort')}">${[['recent',t('最近更新','Last updated')],['name',t('项目名称','Name')],['files',t('文件数量','File count')]].map(([k,n])=>`<option value="${k}" ${k===sort?'selected':''}>${n}</option>`).join('')}</select>${icon('more',14)}</label>`;
 return heading(headingText,ps.length,btn('new-portfolio','book',t('作品集','Portfolio'))+sortbox+view())+
 `<div class="toolbar"><div class="tabs">${pick('all',t('全部','All'))}${pick('pinned',t('已收藏','Pinned'))}${pick('repo','GitHub')}${pick('local',t('仅本地','Local only'))}</div>
 ${info.demo?`<button class="hint" data-act="library">${icon('info',15)}${t('正在浏览示例数据','Browsing sample data')}</button>`:btn('scan','refresh',t('更新索引','Rescan'),'plain')}</div>`+
 (!info.demo&&info.roots.length?'<button class="folderHint" data-act="nav" data-id="folders">'+icon('folder',17)+t('项目库只列出已识别的项目。打开目录库查看全部 '+info.roots.length+' 个目录。','Projects shows detected projects. Browse all '+info.roots.length+' folders.')+icon('next',15)+'</button>':'')+
 (ps.length?grid(ps):empty('projects',info.projects.length?t('没有符合条件的项目','No matching projects'):t('等待发现项目','No projects yet'),info.projects.length?t('试试其他分类','Choose another filter'):info.roots.length?t('可以在全部文件中查看普通文件夹。','Browse ordinary folders under All files.'):t('添加本地目录，识别 Git 仓库和常见项目。','Add a local folder to discover repositories and projects.'),info.projects.length?btn('tab','projects',t('查看全部','Show all'),'','all'):info.files?btn('nav','files',names().files,'','files'):add()))
}
function waitText(){return `<div class="loading"><i class="spinner"></i>${t('正在检索…','Searching…')}</div>`}
function pager(more){
 if(!more&&!offset)return '';
 return `<div class="pager">${offset?btn('prev','back',t('上一页','Previous')):''}<span>${offset+1}</span>${more?btn('next','next',t('下一页','Next')):''}</div>`
}
const pathLabel=s=>info.demo?'… / '+s.split(/[\\/]/).slice(-2).join(' / '):s;
function fileRow(f){
 return `<div class="file" data-act="file" data-id="${f.id}"><span class="type ${f.kind}">${icon(f.kind,20)}</span><div class="filetext">
 <button data-act="file" data-id="${f.id}">${esc(f.name)}</button><small title="${esc(f.path)}">${esc(pathLabel(f.path))}</small>${f.snippet?`<p>${esc(f.snippet)}</p>`:''}</div>
 ${f.reason==='semantic'?`<span class="tag">${t('语义','Semantic')}</span>`:''}<span class="size">${bytes(f.size)}</span><span class="date">${date(f.modified)}</span>
 ${ico('reveal','folder',t('在文件夹中定位','Show in folder'),'',f.id)}</div>`
}
async function searchPage(id,here){
 here.innerHTML=waitText();
 const root=currentRoot();
 const res=await queryFolder(id,root);
 if(id!==epoch)return;
 files=res.files;
 let ps=res.matches.map(m=>project(m.id)).filter(Boolean);
 let body=heading(q?t('搜索结果','Search results'):owner?title(project(owner)):names().files,q?'':res.total,owner?btn('nav','back',t('项目库','Projects'),'','projects'):q?'':btn('scan','refresh',t('更新索引','Rescan')));
 if(root)body=heading(folderName(root),q?'':res.total,btn('nav','back',names().folders,'','folders')+btn('nav','files',names().files,'','files'))+
 '<div class="scopePath">'+icon('folder',16)+'<span>'+esc(root)+'</span></div><p class="rootNote">'+t('当前只搜索此目录和子目录。','Search is limited to this folder and its subfolders.')+'</p>';
 if(q&&ps.length&&!offset&&!kind)body+=`<div class="sub">${t('相关项目','Projects')} · ${ps.length}</div>`+grid(ps.slice(0,6));
 if(q)body+=`<div class="sub">${t('文件','Files')} · ${num(res.total)}</div>`;
 const counts=res.rootCounts||state.folderStats?.[folderIndex]?.counts||info.counts;
 let filter=Object.entries({'':t('全部','All'),...kinds()}).filter(([k])=>!k||counts[k]||k===kind);
 body+=' <div class="tabs scroll">'+filter.map(([k,v])=>`<button class="tab ${kind===k?'active':''}" data-act="kind" data-id="${k}">${v}</button>`).join('')+'</div>';
 body+=files.length?'<div class="panel">'+files.map(fileRow).join('')+'</div>'+pager(res.more):root&&!q&&!kind?empty('folder',t('当前目录暂无已索引文件','No indexed files here'),t('确认文件夹内有可读取的文件，然后更新索引。','Check for readable files and rescan.'),btn('scan','refresh',t('更新索引','Rescan'))):empty('search',t('未找到相符的文件','No files found'),t('试试文件名、产品名或更具体的描述。','Try a filename or a more specific query.'));
 here.innerHTML=body
}
function evidence(vs){
 const captions={variant:t('稿件名称','Draft name'),guide:t('说明文件','Guide'),manifest:t('项目配置','Manifest'),tag:t('Git 标签','Git tag'),filename:t('文件名','Filename'),folder:t('目录名','Folder'),readme:'README',copy:t('仓库副本','Repository copy')};
 return compareButton(vs)+`<div class="timeline">${vs.map(v=>`<button class="version" data-act="${v.fid?'file':v.project?'project':'noop'}" data-id="${v.fid||v.project||''}"><b>${v.v?(v.source==='variant'?'':'v')+esc(v.v):'—'}</b><span class="tag">${captions[v.source]}</span><small>${esc(v.name)}</small>${v.fid||v.project?icon('next',15):''}</button>`).join('')}</div>`
}
function versionsPage(){
 const ps=info.projects.filter(p=>p.versions.length);
 const groups=info.groups.filter(g=>g.versions.some(v=>v.source==='variant'||v.project||!ps.some(p=>p.versions.some(x=>x.fid===v.fid))));
 const blocks=ps.concat(groups);
 return heading(names().versions,blocks.length)+`<p class="lead">${t('根据本地配置、Git 标签和文件名整理。编号只表示版本线索，发布状态请在仓库核实。','Local manifests, tags and filenames provide clues. Confirm releases on the actual repository.')}</p>`+
 (blocks.length?blocks.map((p,i)=>`<details class="panel" ${i===0?'open':''}><summary>${icon('versions')}<b>${esc(title(p))}</b><span class="tag">${p.versions.length}</span>${icon('more',16)}</summary>${evidence(p.versions)}</details>`).join(''):empty('versions',t('暂未发现版本号','No version evidence'),t('支持 Git 标签、配置文件、v1.2 命名和“最终版”等稿件。','Supports tags, manifests, versioned files and draft names.')))
}
async function dupsPage(id,here){
 here.innerHTML=waitText();
 const groups=await api('dups',{page:offset});if(id!==epoch)return;
 duplist=groups;
 here.innerHTML=heading(names().dups,info.duplicates,btn('scan','refresh',t('重新检查','Recheck')))+
 `<p class="lead">${t('按文件大小和 SHA-256 校验，忽略空文件和硬链接副本。重复内容占用约 ','Grouped by size and SHA-256, excluding empty files and hard links. Redundant bytes · ')}<b>${bytes(info.redundant)}</b>${t('。这里只展示结果，原文件保持不变。','. Files are never deleted.')}</p>`+
 (groups.length?groups.map((g,i)=>`<details class="panel" ${i===0?'open':''}><summary>${icon('dups')}<b>${esc(g.files[0].name)}</b><span class="tag">${g.files.length} ${t('份','copies')}</span>${icon('more',16)}</summary>${g.files.map(fileRow).join('')}<div class="hash">SHA-256　${esc(g.digest)}</div></details>`).join('')+pager((offset+1)*30<info.duplicates):empty('check',t('本次未发现重复内容','No duplicate files found'),t('仅比较本次能读取的文件。','Only accessible files were checked.')))
}

glyph.folders=glyph.folder;
let folderIndex=-1;
const currentRoot=()=>folderIndex<0||info.demo?'':info.roots[folderIndex]||'';
const folderName=path=>path.split(/[\\/]/).filter(Boolean).at(-1)||path;
const pathIn=(path,root)=>{
 const prefix=root.replace(/[\\/]+$/,'')+'\\';
 return path.replaceAll('/','\\').toLowerCase().startsWith(prefix.replaceAll('/','\\').toLowerCase())
};
const folderCache=new WeakMap();
function folderCount(f){
 return f?t(num(f.total)+' 个文件',num(f.total)+' files')+' · '+bytes(f.size):t('查看文件','Browse files')
}
function folderRows(compact=false){
 const roots=state.folders||[];
 const rows=roots.map((root,i)=>({root,i})).reverse().slice(0,compact?3:roots.length);
 return `<section class="panel indexedFolders">${rows.map(({root,i})=>{
 const ps=info.demo?null:info.projects.filter(p=>pathIn(p.path,root)||p.path===root).length;
 return `<button class="indexedRoot" data-act="folder-open" data-id="${i}" title="${esc(root)}"><i>${icon('folder',21)}</i>
 <span><b>${esc(folderName(root))}</b><small>${esc(root)}</small></span>
 <span class="rootStats"><b data-foldersize="${i}">${folderCount(!info.demo&&state.folderStats?.[i])}</b>
 <small>${ps===null?'':ps?t(ps+' 个项目',ps+' projects'):t('普通目录','Regular folder')}</small></span>${icon('next',16)}</button>`
 }).join('')}</section>`
}
function folderPanel(){
 if(info.demo||!info.roots.length)return '';
 return `<div class="sub">${t('已添加目录','Indexed folders')} · ${info.roots.length}${vLink('folders',t('查看目录库','All folders'))}</div>`+folderRows(true)
}
function foldersPage(){
 const roots=state.folders||[];
 return heading(names().folders,roots.length,btn('nav','settings',names().settings,'','settings')+(info.demo?'':btn('scan','refresh',t('更新索引','Rescan'))))+
 `<p class="lead">${t('这里列出你添加的所有个人目录。打开目录后，可在顶部搜索框中只查找该目录及其子目录的文件。','All personal folders appear here. Open a folder to search its files and subfolders using the search bar.')}</p>`+
 (roots.length?folderRows():empty('folder',t('个人库还没有目录','No personal folders yet'),t('添加普通文件夹也会显示在这里。','Add any folder to see it here.'),add()))
}
async function openFolder(i){
 const root=state.folders[i];
 if(!root)return;
 if(info.demo){await api('switch',{demo:false});await load(true)}
 const index=info.roots.indexOf(root);
 if(index<0)throw Error('gone');
 go('files',{folder:index})
}
function searchTarget(val){
 const inside=!!currentRoot();
 go(val.trim()?'search':inside?'files':'projects',{q:val,folder:inside?folderIndex:-1,kind:inside?kind:''})
}
// Live 2.1.0 launchers can load this UI without restarting. They expose only
// paged metadata. Newer servers filter and count by root directly in SQLite.
async function legacyFolders(snapshot){
 if(folderCache.has(snapshot))return folderCache.get(snapshot);
 const work=(async()=>{
  const data=snapshot.roots.map(()=>({files:[],total:0,size:0,counts:{}}));
  for(let i=0;i<Math.ceil(snapshot.files/36);i++){
   if(info!==snapshot)return [];
   const chunk=await api('query',{page:i});
   for(const f of chunk.files){
    const item=data[snapshot.roots.findIndex(r=>pathIn(f.path,r))];if(!item)continue;
    item.files.push(f);item.total++;item.size+=f.size;item.counts[f.kind]=(item.counts[f.kind]||0)+1
   }
   if(!chunk.more)break
  }
  return data
 })();
 folderCache.set(snapshot,work);
 try{return await work}catch(e){folderCache.delete(snapshot);throw e}
}
async function fillFolderCounts(snapshot){
 if(snapshot.demo||state.folderStats||!snapshot.roots.length||snapshot.files>2400)return;
 const data=snapshot.roots.length===1?[{total:snapshot.files,size:snapshot.size}]:await legacyFolders(snapshot);
 if(snapshot!==info)return;
 document.querySelectorAll('[data-foldersize]').forEach(b=>{b.textContent=folderCount(data[Number(b.dataset.foldersize)])})
}
async function queryFolder(id,root){
 const input={q,kind,pid:owner,page:offset};
 if(!root||state.folderStats||info.roots.length===1)return api('query',{...input,root});
 if(!q){
  const data=await legacyFolders(info);
  if(id!==epoch)return;
  const group=data[folderIndex];
  const rows=kind?group.files.filter(f=>f.kind===kind):group.files;
  return {total:rows.length,files:rows.slice(offset*36,offset*36+36),matches:[],more:rows.length>(offset+1)*36,rootCounts:group.counts}
 }
 const rows=[];let matches=[];
 for(let p=0;p<=Math.floor(info.files/36);p++){
  const res=await api('query',{...input,page:p});
  if(id!==epoch)return;
  if(!p)matches=res.matches.filter(m=>{const loc=project(m.id)?.path;return loc&&(loc===root||pathIn(loc,root))});
  rows.push(...res.files.filter(f=>pathIn(f.path,root)));
  if(!res.more)break
 }
 return {total:rows.length,files:rows.slice(offset*36,offset*36+36),matches,more:rows.length>(offset+1)*36}
}
