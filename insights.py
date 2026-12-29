"""Evidence extraction from project metadata, syntax trees and local Git objects."""
import ast, re, os, hashlib, difflib
from pathlib import Path
from collections import Counter
from extract import read_plain,special,same_file,excluded,clean
from projects import TOPICS,topics
from functools import lru_cache

def capabilities(text):
    # Split at contrast markers so that "export works but OCR is absent" only denies OCR.
    pos,neg,proof={}, {}, []
    for s in re.split(r'(?:[\r\n。！？!;；]|\.\s+|但是|不过|但|而是|\bbut\b)',text,flags=re.I):
        if not s.strip():continue
        parts=re.split(r'(?=(?:尚未|暂未|无法|暂时不|不支持|不提供|没有|不具备|不含|不能|不可|未来版本|待开发|计划支持|拟增加|暂不|未实现|仅计划|尚不|待实现|待验证|不做|不包含|无需|规划中|\bnot\b|\bno\b|\bcannot\b|doesn.t support|coming soon|planned|\bwithout\b|not yet|will support))',s,flags=re.I)
        # Handle a trailing qualifier as well as a leading negative.
        if re.search(r'(未实现|不支持|不可用|未完成|尚未完成|待开发|is not supported|not available|not implemented)\s*$',s,re.I):
            parts=['',s]
        denied=False
        for i,part in enumerate(parts):
            if i:denied=True
            for clause in re.split(r'[,，](?=已支持|已实现|可以|现已|可用|支持|implemented|supports)',part):
                if re.match(r'^(?:已支持|已实现|可以|现已|可用|支持|implemented|supports)',clause,re.I):denied=False
                for k in topics(clause):
                    (neg if denied else pos).setdefault(k,clause.strip()[:155])
    return sorted(set(pos)-set(neg)),sorted(neg),{k:v for k,v in pos.items() if k not in neg},neg

@lru_cache(maxsize=4)
def grammar(ext):
    import tree_sitter as ts
    if ext in ('.ts','.tsx'):
        import tree_sitter_typescript as typescript
        language=typescript.language_tsx if ext=='.tsx' else typescript.language_typescript
    else:
        import tree_sitter_javascript as javascript
        language=javascript.language
    return ts.Language(language())

def parse_file(p):
    ext=p.suffix.casefold()
    raw=read_plain(p,420000)
    symbols=[]
    deps=set()
    if ext in ('.py','.pyw'):
        tree=ast.parse(raw)
        for n in ast.walk(tree):
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) and not n.name.startswith('_'):
                symbols.append((n.lineno,n.name,'class' if isinstance(n,ast.ClassDef) else 'function'))
            if isinstance(n,ast.Import):deps.update(a.name.split('.')[0] for a in n.names)
            if isinstance(n,ast.ImportFrom) and n.module:deps.add(n.module.split('.')[0])
    else:
        import tree_sitter as ts
        buf=raw.encode()
        def val(node):return buf[node.start_byte:node.end_byte].decode('utf8','replace')
        root=ts.Parser(grammar(ext)).parse(buf).root_node
        pending=[root]
        while pending:
            n=pending.pop()
            if n.type in ('function_declaration','method_definition','class_declaration','interface_declaration','variable_declarator'):
                name=n.child_by_field_name('name')
                value=n.child_by_field_name('value')
                if name and (n.type!='variable_declarator' or value and value.type in ('arrow_function','function_expression')):
                    symbols.append((n.start_point[0]+1,val(name)[:80],'class' if 'class' in n.type else 'function'))
            if n.type=='import_statement':
                k=n.child_by_field_name('source')
                if k and not val(k).strip('"\'').startswith('.'):deps.add(val(k).strip('"\'')[:80])
            pending.extend(reversed(n.named_children))
    return sorted(symbols),deps

def inspect_source(project,files):
    def priority(r):
        return (r['name'].startswith('test'),r['name'] not in ('app.py','main.py','app.js','index.ts'),len(r['path']))
    modules=[]
    imports=Counter()
    project['parsed']=0
    project['parse_failed']=0
    for r in sorted([r for r in files if Path(r['name']).suffix.lower() in {'.py','.pyw','.ts','.tsx','.js','.mjs','.cjs','.jsx'} and r['size']<=420000],key=priority)[:100]:
        p=Path(r['path'])
        try:
            if not same_file(r):continue
            syms,deps=parse_file(p)
            imports.update(deps)
            project['parsed']+=1
            if syms:
                modules.append(dict(name=p.name,fid=r['id'],total=len(syms),items=syms[:10]))
        except (ImportError,SyntaxError,ValueError,RuntimeError,OverflowError,TypeError,OSError):
            project['parse_failed']+=1
    project['symbols']=modules[:20]
    project['deps']=[e for e,_ in imports.most_common(24)]
    for lib,tech in (('cv2','OpenCV'),('torch','PyTorch'),('sqlite3','SQLite'),('PIL','Pillow'),('onnxruntime','ONNX'),('flask','Flask'),('numpy','NumPy'),('react','React'),('vue','Vue'),('fastapi','FastAPI')):
        if lib in imports and tech not in project['tech']:project['tech'].append(tech)
    return ' '.join(name for m in modules[:20] for line,name,k in m['items'])

def audit_project(p,files):
    tests={
        'docs':lambda n:n.startswith(('readme','manual','使用说明','用户手册','快速开始')),
        'english':lambda n:bool(re.search(r'([._-]en\b|english|英文)',n)) and n.endswith(('.md','.txt','.pdf','.html','.docx')),
        'tests':lambda n:bool(re.search(r'(^test[_.-]|[._-](test|spec)\.|^test[A-Z])',n)),
        'build':lambda n:n.endswith(('.exe','.msi','.whl','.dmg','.apk','.appimage','.deb','.aab','.zip','.7z')),
        'video':lambda n:n.endswith(('.mov','.mp4','.webm','.avi','.mkv')),
        'shots':lambda n:n.endswith(('.png','.jpg','.webp','.jpeg')) and bool(re.search('截图|预览|演示|screen|demo|cover|preview|workbench|dashboard',n)),
        'license':lambda n:n.startswith(('license','licence','copying','开源许可'))}
    a={k:[] for k in tests}
    for f in files:
        for k,test in tests.items():
            if len(a[k])<4 and test(f['name'].casefold()):
                a[k].append({'fid':f['id'],'name':f['name']})
    p['audit']=a
    p['ready']=sum(bool(g) for g in a.values())

def read_git(p,files):
    """Read loose and packed objects without running the project's Git executable or filters."""
    root=Path(p['path'])
    gd=root/'.git'
    git=p['git']
    p['history']=[]
    p['changes']={'state':'none','staged':0,'modified':0,'untracked':0,'unknown':0,'files':[]}
    ch=p['changes']
    if p['marker']!='git':return
    ch['state']='unavailable'
    try:
        if not gd.is_dir() or special(gd.lstat()) or (gd/'objects/info/alternates').exists():return
        if not (gd/'objects').is_dir() or not (gd/'index').is_file():return
        if any(special(q.lstat()) for q in (gd/'objects',gd/'index') if q.exists()):return
        from dulwich.index import Index
        from dulwich.object_store import DiskObjectStore,iter_tree_contents
        idx=Index(str(gd/'index'))
        store=DiskObjectStore(str(gd/'objects'),alternates=[])
        ref=read_plain(gd/'HEAD',512).strip()
        refs={}
        if (gd/'packed-refs').is_file():
            for ln in read_plain(gd/'packed-refs',1000000).splitlines():
                bits=ln.split()
                if len(bits)==2 and bits[1].startswith('refs/'):refs[bits[1]]=bits[0]
        def resolve_ref(key):
            fp=gd/key
            if fp.resolve().is_relative_to(gd) and fp.is_file():return read_plain(fp,120).strip()
            return refs.get(key,'')
        if ref.startswith('ref: '):ref=resolve_ref(ref[5:])
        old={}
        if re.fullmatch('[a-fA-F0-9]{40}',ref):
            obj=store[ref.encode()]
            old={os.fsdecode(e.path):e.sha for e in iter_tree_contents(store,obj.tree)}
            tagmap={}
            for v in git.get('tags',[]):
                for label in ('v'+v,v):
                    tag=resolve_ref('refs/tags/'+label)
                    if not tag:continue
                    try:
                        tagobj=store[tag.encode()]
                        if tagobj.type_name==b'tag':tag=tagobj.object[1].decode()
                    except Exception:continue
                    tagmap[tag[:12]]=label
            for _ in range(12):
                oid=obj.id.decode()[:12]
                msg=obj.message.decode('utf8','replace').splitlines()
                p['history'].append(dict(commit=oid,tag=tagmap.get(oid,''),date=obj.commit_time,msg=(msg[0] if msg else '')[:120]))
                if not obj.parents:break
                try:obj=store[obj.parents[0]]
                except KeyError:break
        elif git.get('commit'):return
        current={os.fsdecode(a):b for a,b in idx.items()}
        known={Path(r['path']).relative_to(root).as_posix():r for r in files}
        def mark(which,name,f=None):
            ch[which]+=1
            if len(ch['files'])<80:ch['files'].append(dict(kind=which,name=name,fid=f['id'] if f else ''))
        def ok(name):
            return not any(excluded(x) for x in name.split('/'))
        for name in sorted(set(current)|set(old)):
            if not ok(name):continue
            ent=current.get(name)
            if ent is not None and not hasattr(ent,'sha'):
                mark('unknown',name);continue
            r=known.get(name)
            if old.get(name)!=getattr(ent,'sha',None):mark('staged',name,r)
            if ent is None:continue
            if not r:
                if not (root/name).exists():mark('modified',name)
                else:mark('unknown',name)
                continue
            if r['size']>12*1024**2 or not same_file(r):
                mark('unknown',name,r);continue
            data=Path(r['path']).read_bytes()
            def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest().encode()
            if blob(data)!=ent.sha and (b'\x00' in data[:8192] or blob(data.replace(b'\r\n',b'\n'))!=ent.sha):mark('modified',name,r)
        # Match project ignore files. Local global rules may still apply.
        from dulwich.ignore import IgnoreFilter
        filters={}
        for name,r in known.items():
            if name.split('/')[-1]=='.gitignore' and r['size']<256000 and same_file(r):
                patterns=Path(r['path']).read_bytes().splitlines()
                filters[name[:-10]]=IgnoreFilter(patterns,ignorecase=os.name=='nt')
        def ignored(name):
            bits=name.split('/')
            for n in reversed(range(len(bits))):
                prefix='/'.join(bits[:n])+('/' if n else '')
                if prefix in filters:
                    value=filters[prefix].is_ignored(name[len(prefix):])
                    if value is not None:return value
            return False
        for name in sorted(known.keys()-current.keys()):
            if name not in old and not ignored(name):mark('untracked',name,known[name])
        ch['state']='checked'
        store.close()
    except Exception:
        ch['state']='unavailable'

def version_family(name):
    stem=Path(name).stem
    hit=re.search(r'(?i)(?:[. _-]*)(最终版|终稿|修改版|最新版|正式版|修订版|备份|副本|final|backup|copy|revised)(?:[ _\-]*(\d+))?$',stem)
    if not hit:return None
    return (stem[:hit.start()].strip(' ._-'),hit[1]+(hit[2] or ''))

def compare_entries(left,right):
    if not left['unchanged'] or not right['unchanged']:return dict(changed=True)
    if not left['text'] or not right['text']:
        return dict(changed=False,lines=[],binary=True)
    parts=lambda s:re.split(r'\n|(?<=[。！？])\s*|(?<=\.)\s+',s[:30000])
    a,b=parts(left['text']),parts(right['text'])
    lines=list(difflib.unified_diff(a[:650],b[:650],fromfile=left['name'],tofile=right['name'],lineterm=''))
    partial=(len(lines)>180 or max(len(a),len(b))>650 or any(len(l)>420 for l in lines)
             or max(len(left['text']),len(right['text']))>30000)
    return dict(changed=False,lines=[l[:420] for l in lines[:180]],truncated=partial,binary=False)
