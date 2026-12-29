'use strict';
glyph.filing='<path d="M3 7V5a2 2 0 0 1 2-2h5l2 3h7a2 2 0 0 1 2 2v2M3 10h18l-2 11H5ZM9 15h6m-3-3v6"/>';
let filingIndex=0,scheme='smart',plan=null,transaction=null;
const modeName=k=>({eco:t('省内存','Eco'),auto:t('性能优先','Performance'),cpu:t('仅 CPU','CPU only'),custom:t('自选模型','Custom')})[k];
function devicePanel(){
 const m=state.device;
 return `<div class="sub">${t('本机性能与模型','Hardware and model')}<span>${t('打开时的可用量','At last refresh')}</span></div>
 <div class="panel inset"><div class="metrics">${metric(t('逻辑处理器','CPU threads'),m.threads)}${metric(t('物理内存','Total RAM'),bytes(m.installed||m.total))}${metric(t('可用内存','Free RAM'),bytes(m.free))}${metric(t('索引盘剩余','Free disk'),bytes(m.disk))}</div>
 <label class="autoindex"><input id="autoindex" type="checkbox" ${prefs.automatic?'checked':''}>${t('个人库工作台空闲时自动更新索引','Auto-refresh while My library overview is idle')}</label>
 <p class="muted">${t('仅监听所选目录的变化，扫描会复用未变内容。已监听 ','Watches selected folders and reuses unchanged content. Watching ')}${state.watched} / ${state.folders.length}${t(' 个目录。未监听的目录需手动刷新。',' folders. Rescan manually for any others.')}</p>
 <div class="modebox"><strong>${t('问答运行模式','Chat runtime')}</strong><select id="runtime" aria-label="${t('运行模式','Runtime')}">${['eco','auto','cpu','custom'].map(k=>`<option value="${k}" ${state.runtime===k?'selected':''} ${k==='custom'&&!state.custom?'disabled':''}>${modeName(k)}</option>`).join('')}</select>${btn('new-mode','check',t('应用','Apply'))}</div>
 <p class="muted">${t('默认省内存。在回答前释放搜索模型，优先尝试显卡。性能优先保留搜索模型。仅 CPU 适合显卡不可用的设备。切换会清空对话。','Eco releases search models before answering and tries GPU first. Performance keeps search models loaded. CPU only runs without GPU acceleration. Switching resets chat.')}</p>
 <p class="muted">${t('可选模型需自行放入程序目录 local-ai/custom.gguf。仅使用可信、兼容 llama.cpp 的单文件文字模型，大模型占用更多内存。','For an optional model, place a trusted llama.cpp-compatible single-file text model at local-ai/custom.gguf. Larger models require more memory.')}</p></div>`
}
function portfolio(){
 const pinned=info.projects.filter(p=>starred().includes(p.id));
 const ps=pinned.length?pinned:info.projects.slice(0,6);
 if(!ps.length)return toast(t('请先添加项目。','Add a project first.'));
 const text=[(info.demo?t('示例 · ','Sample · '):'')+t('项目作品集','Project portfolio'),...ps.map(p=>[title(p),desc(p),p.tech.slice(0,6).join(' · '),p.git.remote].filter(Boolean).join('\n'))].join('\n\n');
 popup(t('作品集草稿','Portfolio draft'),`<p class="muted">${pinned.length?t('已选收藏项目。','Pinned projects selected.'):t('默认列出最近六个项目，可先收藏指定项目。','Showing up to six recent projects. Pin projects to select them.') }${t('仅生成本地文字，请先核对简介、链接和客户信息。',' Review descriptions, links and private details before sharing.')}</p><textarea id="draft">${esc(text)}</textarea><div class="actions">${btn('copydraft','copy',t('复制草稿','Copy draft'),'primary')}</div>`,true)
}
const planText=()=>t('只预览所选目录顶层的散文件，跳过项目、代码、链接和冲突项。每次最多 100 份，确认后在原目录内移动。','Loose files in the selected folder only. Projects, code, links and conflicts are skipped. Confirm to move up to 100 files within that folder.');
function moveRows(items,undo){
 return items.map(r=>`<div class="moveRow"><b>${esc(r.name)}</b>${icon('next',15)}<span>${esc(undo?plan.root:r.to)}</span></div>`).join('')
}
async function filingPage(id,here){
 const header=heading(names().filing,'',btn('new-refresh','refresh',t('刷新预览','Refresh preview')));
 if(info.demo||!info.roots.length){
  here.innerHTML=header+empty('filing',t('先选择一个个人资料目录','Choose a personal folder'),planText(),state.folders.length?btn('switch','local',t('进入个人库','My library'),'primary','user'):add());
  return
 }
 filingIndex=Math.min(filingIndex,info.roots.length-1);
 const opts=info.roots.map((s,i)=>`<option value="${i}" ${i===filingIndex?'selected':''}>${esc(s)}</option>`).join('');
 const rules={smart:t('按文件名和内容分类','By name and text'),type:t('按文件类型','By file type'),month:t('按修改月份','By modified month')};
 plan=null;
 here.innerHTML=header+`<p class="lead">${planText()}</p><div class="modebox">
 <select id="filingRoot" aria-label="${t('选择目录','Select folder')}">${opts}</select><select id="filingScheme" aria-label="${t('整理规则','Filing rule')}">${Object.entries(rules).map(([k,v])=>`<option value="${k}" ${scheme===k?'selected':''}>${v}</option>`).join('')}</select></div><div id="plan">${waitText()}</div>`;
 let res;
 try{res=await api('plan',{index:filingIndex,scheme,en})}
 catch(e){if(id===epoch)$('#plan').innerHTML=empty('info',messages()[e.message]||messages().failed);return}
 if(id!==epoch)return;
 plan=res;
 let undo=res.undo?`<div class="panel undo"><div>${icon('versions',19)}<b>${t('最近一次整理','Last move')} · ${res.undo.count}</b><span class="meta">${date(res.undo.when)}</span></div>${btn('new-undo','back',t('查看并撤销','Review undo'))}</div>`:'';
 let top=`<div class="sub">${t('移动预览','Move preview')} · ${res.items.length}<span>${t('已跳过 ','Skipped · ')}${res.skipped}</span></div>`;
 const rows=res.items.map(r=>`<label class="moveRow"><input type="checkbox" class="pickFile" value="${r.id}"><b>${esc(r.name)}</b>${icon('next',15)}<span>${esc(r.to)}</span></label>`).join('');
 $('#plan').innerHTML=undo+top+(res.items.length?`<div class="panel"><div class="bar"><label><input type="checkbox" id="allFiles"> ${t('全选本批','Select this batch')}</label>${btn('new-review','filing',t('核对选中项','Review moves'),'primary')}</div>${rows}</div>`:
 empty('shield',res.blocked?t('已保护项目目录','Protected project folder'):t('目前没有可整理的散文件','No eligible loose files'),res.blocked?t('请选择不包含项目入口的普通资料目录。','Choose an ordinary folder outside a project.'):t('可更新索引，或改选其他目录。','Rescan or try a different folder.'),btn('scan','refresh',t('更新索引','Rescan'))))
}
function reviewMoves(undo){
 if(!plan)return;
 const picks=new Set([...document.querySelectorAll('.pickFile:checked')].map(el=>el.value));
 const items=undo?plan.undo.items:plan.items.filter(r=>picks.has(r.id));
 if(!items.length)return toast(t('请先勾选要整理的文件。','Select files first.'));
 transaction={undo,token:undo?plan.undo.token:plan.token,ids:undo?undefined:items.map(r=>r.id)};
 const action=undo?t('确认撤销','Confirm undo'):t('确认移动','Move files');
 popup(action+' · '+items.length,`<p class="muted">${esc(plan.root)}</p><p>${undo?t('将文件移回原目录。已改变、被占用或重名的文件会跳过。','Return files to their original folder. Changes, locks and name conflicts will be skipped.'):t('将移动下列原文件，已有同名文件不会被覆盖。整理完成后可在这里撤销。','The selected originals will move. Existing files are never overwritten. Undo is available on this page.')}</p><div class="moveReview">${moveRows(items,undo)}</div><div class="actions">${btn('close','',t('取消','Cancel'))}${btn('new-execute','check',action,'primary')}</div>`,true)
}
async function newAct(x,el){
 if(x==='new-portfolio')return portfolio();
 if(x==='new-refresh'){render();return}
 if(x==='new-expand'){searchPhoto.expand=!searchPhoto.expand;offset=0;render();return}
 if(x==='new-review'||x==='new-undo')return reviewMoves(x==='new-undo');
 if(x==='new-mode'){
  const mode=$('#runtime').value;
  if(mode===state.runtime)return;
  await api('runtime',{mode});resetChat();state.runtime=mode;state.prefs.runtime=mode;
  toast(t('已应用运行模式','Runtime changed'));render();return
 }
 if(x==='new-execute'&&transaction){
  el.disabled=true;
  try{
   const tx=transaction;transaction=null;
   const res=await api(tx.undo?'fileundo':'filemove',{token:tx.token,ids:tx.ids});
   close();resetStudio();await watch(res.job);
   if(!state.job.error){go('filing');toast(t('已完成 ','Completed · ')+res.done+t('，跳过 ',' · Skipped · ')+res.skipped)}
  }catch(e){close();error(e);render()}
 }
}
document.addEventListener('change',e=>{
 const id=e.target.id;
 if(id==='autoindex'){
  const enabled=e.target.checked;e.target.disabled=true;
  api('autoindex',{enabled}).then(n=>{prefs.automatic=enabled;state.watched=n;if(page==='settings')render()}).catch(err=>{e.target.disabled=false;e.target.checked=!enabled;error(err)})
 }
 if(id==='filingRoot'){filingIndex=Number(e.target.value);render()}
 if(id==='filingScheme'){scheme=e.target.value;render()}
 if(id==='allFiles')document.querySelectorAll('.pickFile').forEach(n=>n.checked=e.target.checked);
 if(e.target.classList.contains('pickFile'))$('#allFiles').checked=!$('.pickFile:not(:checked)')
});
let lastInput=Date.now(),polling=false;
for(const ev of ['pointerdown','keydown','wheel'])document.addEventListener(ev,()=>{lastInput=Date.now()},{passive:true});
setInterval(async()=>{
 if(polling||!prefs.automatic||!info||info.demo||page!=='home'||watching||modal.open||chatLog.length||chatDraft||document.hidden||Date.now()-lastInput<30000)return;
 polling=true;
 try{const job=await api('autocheck');if(job)await watch(job)}
 catch(e){if(e.message!=='offline')error(e)}
 finally{polling=false}
},15000);
