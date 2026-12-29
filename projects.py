"""Project detection and version evidence. Git metadata only, no git commands or hooks."""
from pathlib import Path
from collections import Counter
import re
import hashlib
import json
import tomllib
import configparser
import os
from extract import clean, read_plain, special

MARKERS=set('package.json pyproject.toml requirements.txt setup.py setup.cfg cargo.toml go.mod pom.xml build.gradle build.gradle.kts composer.json pubspec.yaml gemfile mix.exs project.godot pipfile deno.json bun.lock'.split())
LANGS={'Python':'py pyw pyi ipynb','TypeScript':'ts tsx','JavaScript':'js mjs jsx cjs','Vue':'vue','Rust':'rs','Go':'go',
       'HTML':'html htm','CSS':'css scss','C++':'cpp cc hpp cxx','C':'h c','C#':'cs csproj','Java':'java','SQL':'sql','Swift':'swift',
       'PowerShell':'ps1','Dart':'dart','Kotlin':'kt kts','PHP':'php','Ruby':'rb','Svelte':'svelte','Lua':'lua','R':'r'}
BY_EXT={ext:lang for lang,es in LANGS.items() for ext in es.split()}
TOOLS={'FastAPI':'fastapi','PyTorch':'torch','ONNX':'onnxruntime','Flask':'flask','Django':'django','React':'react',
       'Vue':'vue','Node.js':'express','OpenCV':'opencv|cv2','TensorFlow':'tensorflow','Electron':'electron','Next.js':r'next(?:\.js)?','SQLite':'sqlite3?','Vite':'vite','MediaPipe':'mediapipe','Tauri':'tauri'}
TOPICS={
 'ocr':r'(?i)(?<![a-z])ocr(?![a-z])|paddleocr|文字识别|票据|单据|回单|识别文字|扫描件|receipt',
 'sheet':r'(?i)excel|xlsx|表格|工作表|spreadsheet|电子表|出表',
 'product':r'(?i)sku|商品|电商|货品|product photo|catalog|上架|供应商',
 'vision':r'(?i)图像|图片|视觉|看图|照片|computer vision|image|opencv|视觉|拍照|photo',
 'color':r'(?i)色差|主色|错色|颜色|颜色不符|colou?r',
 'modelno':r'(?i)型号|序列号|model number|serial number|机型|条码',
 'annotation':r'(?i)标注|标框|越界|bounding box|\byolo\b|\bcoco\b|annotation|数据集',
 'sport':r'(?i)羽毛球|badminton|挥拍|球拍|击球|体育|球类|运动分析',
 'pose':r'(?i)关键点|动作|姿态|姿势|骨骼|人体|关节|pose estimation|mediapipe|运动轨迹',
 'video':r'(?i)视频|录像|video|mp4|ffmpeg|帧率',
 'audit':r'(?i)复核|审核|核对|质检|验收|quality control|quality assurance|review|audit',
 'report':r'(?i)报表|报告|导出|导入导出|export|report',
 'pdf':r'(?i)pdf|文档|文件解析|document',
 'trade':r'(?i)金额|财务|单号|对账|账单|发票|invoice|账务',
 'site':r'(?i)网站|网页|浏览器|站点|website|web app|webpage|browser',
 'files':r'(?i)相似图|重复图|相册|图片库|归档|查重|去重|duplicate|archive|gallery',
 'local':r'(?i)本地|离线|本机|offline|on.device|local.only',
 'data':r'(?i)统计|可视化|图表|dashboard|visualiz|仪表盘|看板|指标',
 'warehouse':r'(?i)发货|仓储|物流|快递|面单|出库|入库|warehouse|shipment|shipping',
 'hardware':r'(?i)嵌入式|单片机|stm32|embedded|硬件|电路板|电路设计|pcb|焊点|plc',
 'crm':r'(?i)客户回访|客户管理|客户关系|线索跟进|客户跟进|crm\b|customer relations',
 'parking':r'(?i)车牌|停车场|停车费|停车计费|泊车|parking|license plates?|number plates?',
 'agriculture':r'(?i)水稻|农田|农业|农作物|农场|虫害|植保|crop disease|agricultur|pest detection',
 'payment':r'(?i)微信支付|支付宝|在线支付|收款码|支付接口|payment gateway|wechat pay|stripe\b',
 'membership':r'(?i)会员积分|积分兑换|会员管理|会员卡|loyalty points|membership rewards',
 'food':r'(?i)外卖|点餐|订餐|餐厅|菜品|订座|food delivery|restaurant ordering',
 'speech':r'(?i)语音转写|语音识别|语音合成|音频转文字|配音|speech.to.text|speech recognition|voiceover',
 'industrial':r'(?i)工业相机|工业检测|自动分拣|产线|工厂质检|industrial|缺陷检测|尺寸测量|焊点',
 'mobile':r'(?i)安卓|android|ios\b|小程序|flutter|mobile app',
 'chat':r'(?i)问答|聊天|对话|chatbot|rag\b|知识库|大模型|llm\b'
}
VER=r'(?<![\w.])v?(\d{1,3}\.\d{1,3}(?:\.\d{1,5})?(?:[-.](?:rc|beta|alpha|dev)\.?\d*)?)(?![.\d])'
FILE_VER=re.compile(r'(?i)(?:^|[ _\-.]|版本|(?=v\d))v?(\d{1,3}\.\d{1,3}(?:\.\d{1,5})?(?:[-.](?:rc|beta|alpha|dev)\.?\d*)?)(?=$|[ _\-\u4e00-\u9fff])')
def topics(text):
    return [k for k,pat in TOPICS.items() if re.search(pat,text)]
def pid(path):
    return hashlib.sha256(os.path.normcase(str(path)).encode()).hexdigest()[:16]
def sort_version(v):
    digits=re.match(r'(\d+)\.(\d+)(?:\.(\d+))?',v.lstrip('vV'))
    if not digits:return (0,0,0,0,0)
    suffix=v.lstrip('vV')[digits.end():]
    num=re.search(r'(\d+)$',suffix)
    return tuple(int(x or 0) for x in digits.groups())+(int(not suffix),int(num[1]) if num else 0)

def detect(names,has_git):
    markers=sorted(MARKERS.intersection(names))
    special_files=sorted(n for n in names if n.endswith(('.sln','.csproj','.xcodeproj')))
    if has_git:return 'git'
    if markers:return markers[0]
    if special_files:return special_files[0]
    if any(x in names for x in ('readme','readme.md','readme.txt','readme.rst')):return 'README'
    if len([x for x in names if x.endswith(('.md','.txt','.docx','.xlsx','.pdf','.pptx','.mp4'))])>=2 and re.search(r'案例|项目|交付|提案|报价|报告|客户|proposal|portfolio',' '.join(names),re.I):return 'case'
    if names.intersection({'main.py','app.py','index.html','main.cpp','main.rs','main.go','index.js'}):return 'entry'
    return ''

def github(url):
    m=re.fullmatch(r'(?:https?://(?:[^/\s@]+@)?(?:www\.)?github\.com/|git@github\.com:|ssh://git@github\.com/)([\w.-]+)/([\w.-]+?)(?:\.git)?/?',url.strip(),re.I|re.ASCII)
    if not m or m[1] in ('.','..') or m[2] in ('.','..'):return ''
    return 'https://github.com/'+m[1]+'/'+m[2]

def git_info(root):
    # Refuse linked worktrees that point outside the selected project's .git.
    # Never persist raw remote values, which can contain credentials.
    gd=root/'.git'
    info={'branch':'','commit':'','remote':'','tags':[], 'linked':False,'tracking':''}
    def safe(p):
        return p.resolve().is_relative_to(gd) and p.is_file() and not special(p.lstat())
    try:
        if not gd.exists() or special(gd.lstat()):return info
        if not gd.is_dir():
            info['linked']=True
            return info
        if safe(gd/'config'):
            c=configparser.RawConfigParser(strict=False)
            c.read_string(read_plain(gd/'config'))
            remotes=[s for s in c.sections() if s.startswith('remote "')]
            for remote in sorted(remotes,key=lambda s:s!='remote "origin"'):
                info['remote']=github(c.get(remote,'url',fallback=''))
                if info['remote']:break
        refs={}
        if safe(gd/'packed-refs'):
            for line in read_plain(gd/'packed-refs',1024*1024).splitlines():
                pair=line.split()
                if len(pair)==2 and pair[1].startswith('refs/'):refs[pair[1]]=pair[0]
        if safe(gd/'HEAD'):
            head=read_plain(gd/'HEAD',512).strip()
            if head.startswith('ref: refs/heads/'):
                ref=head[5:]
                info['branch']=ref[11:][:150]
                head=read_plain(gd/ref,128).strip() if safe(gd/ref) else refs.get(ref,'')
                tracking='refs/remotes/origin/'+info['branch']
                tip=read_plain(gd/tracking,128).strip() if safe(gd/tracking) else refs.get(tracking,'')
                if re.fullmatch('[0-9a-f]{40,64}',tip):
                    info['tracking']=tip[:9]
            if re.fullmatch('[0-9a-f]{40,64}',head):info['commit']=head[:9]
        tags=[ref[10:] for ref in refs if ref.startswith('refs/tags/')]
        tagdir=gd/'refs/tags'
        if tagdir.is_dir() and tagdir.resolve().is_relative_to(gd) and not special(tagdir.lstat()):
            tags.extend(x.name for x in tagdir.iterdir() if safe(x))
        info['tags']=sorted({m[1] for t in tags if (m:=re.fullmatch(VER,t,re.I))},key=sort_version,reverse=True)[:80]
    except (OSError,RuntimeError,ValueError,configparser.Error):pass
    return info

def describe(p, files, demo=None):
    root=Path(p['path'])
    p['git']=git_info(root)
    manifest, desc, deps, docs,markers='','','',[],[]
    versions=[]
    langs=Counter()
    def add(v,source,name,fid=None):
        if not isinstance(v,str):return
        v=v.strip().lstrip('vV')
        if re.fullmatch(VER,v,re.I):
            versions.append(dict(v=v,source=source,name=name,fid=fid))
    for r in files:
        path=Path(r['path'])
        if lang:=BY_EXT.get(path.suffix[1:].lower()):langs[lang]+=1
        if path.parent!=root:continue
        n=r['name'].lower()
        tx=r['txt']
        if n in MARKERS:
            markers.append(n)
            deps+=' '+tx[:4500]
            try:
                if n=='package.json':
                    data=json.loads(read_plain(path,300000))
                    manifest=str(data.get('name',''))[:100]
                    desc=str(data.get('description',''))[:220]
                    add(data.get('version'),'manifest',n,r['id'])
                    repo=data.get('repository','')
                    if isinstance(repo,dict):repo=repo.get('url','')
                    if not p['git']['remote']:p['git']['remote']=github(str(repo).removeprefix('git+'))
                elif n in ('pyproject.toml','cargo.toml'):
                    cfg=tomllib.loads(read_plain(path,200000))
                    data=cfg.get('project') or cfg.get('package') or cfg.get('tool',{}).get('poetry',{})
                    manifest=manifest or str(data.get('name',''))[:100]
                    desc=desc or str(data.get('description',''))[:220]
                    add(data.get('version'),'manifest',n,r['id'])
            except (ValueError,AttributeError,OSError,TypeError,RecursionError):pass
        if n in ('使用说明.txt','使用说明.md','version.txt','version','version.md','版本.txt') and tx:
            if m:=re.search(VER,tx[:80],re.I):add(m[1],'guide',r['name'],r['id'])
        if n.startswith('readme') and tx:
            docs.append((0 if n in {'readme.md','readme','readme.txt'} else 1,tx,r['id']))
            for m in re.finditer(VER,tx[:130],re.I):
                prefix=tx[:m.start()]
                if 'http' not in prefix and not re.search(r'(?:python|node|java|requires?)\s*$',prefix,re.I):
                    add(m[1],'readme',n,r['id'])
                break
    docs.sort()
    about=' '.join(d[1][:1300] for d in docs[:2])
    for pattern,language in [('pyproject.toml','Python'),('requirements.txt','Python'),('go.mod','Go'),('cargo.toml','Rust'),('package.json','JavaScript')]:
        if pattern in markers and not langs[language] and not (language=='JavaScript' and langs['TypeScript']):langs[language]=1
    tech=[k for k,_ in langs.most_common(5)]
    tools=[k for k,v in TOOLS.items() if k not in tech and re.search(r'(?<![a-zA-Z])(?:'+v+r')(?![a-zA-Z])',deps+' '+about[:600],re.I)]
    tech=tech[:3]+tools[:4]+tech[3:]
    text=clean(re.sub(r'<[^>]*>|!\[[^]]*\]\([^)]*\)|https?://\S+|[*#_\[\]`~|]',' ',about))
    label=root.name
    # HTML headings and the first sentence of the main README are often localized.
    main=docs[0][1] if docs else ''
    h=re.search(r'(?i)<h1[^>]*>(.*?)</h1>|^#\s+([^#\[\]<\n]{1,62})',main[:750])
    p['alias']=clean(re.sub('<[^>]*>',' ',(h[1] or h[2])))[:70] if h else ''
    first=re.search(r'(?i)<p[^>]*>([^<]{8,180})</p>',main[:600])
    if first and re.search('[\u4e00-\u9fff]',first[1]):
        if desc:p['enDesc']=desc
        desc=clean(first[1])
    if not desc:desc=text[:185]
    if demo:
        label=demo['title']
        desc=demo['desc']
        tech=demo['tech']
        p['git']['remote']=github(demo.get('url',''))
        p.update(enTitle=demo['en'],enDesc=demo['summary'],art=demo['art'])
    for t in p['git']['tags']:add(t,'tag','v'+t)
    for r in files:
        if r['kind'] in ('package','doc','media'):
            m=FILE_VER.search(Path(r['name']).stem)
            if m:add(m[1],'filename',r['name'],r['id'])
    if m:=FILE_VER.search(root.name):add(m[1],'folder',root.name)
    current=next((v['v'] for v in versions if v['source']=='manifest'), '')
    versions.sort(key=lambda a:sort_version(a['v']),reverse=True)
    clues= ' '.join([label,manifest,desc,about[:1450],' '.join(tech),' '.join(f['name'] for f in files[:35]),
        ' '.join(r['txt'][:180] for r in files[:25] if r['name'].lower().endswith('.md'))])
    from insights import capabilities,inspect_source,audit_project,read_git
    p.update(title=label,package=manifest,desc=desc,tech=tech[:9],version=current,versions=versions[:100],
        count=len(files),size=sum(r['size'] for r in files),mtime=max((r['modified'] for r in files),default=0))
    extra=' '.join(r['txt'][:350] for r in files[:16] if r['kind']=='doc' and not r['name'].endswith(('.json','.toml','.yml','.yaml')))
    p['topics'],p['negative'],p['proof'],p['denied']=capabilities(clues[:6000]+'\n'+extra)
    symbols=inspect_source(p,files)
    audit_project(p,files)
    read_git(p,files)
    return clean(label+' '+manifest+' '+' '.join(p['tech'][:6])+' '+desc+' '+p.get('enDesc','')+' '+text[:300]+' '+symbols[:110])
