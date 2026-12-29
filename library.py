"""Rebuildable, local-only index. Nothing is written inside a scanned folder."""
from pathlib import Path
from collections import defaultdict, Counter
from contextlib import closing
import sqlite3
import os
import time
import stat
import threading
import json
import hashlib
import re
import heapq
from extract import kind_of, extract, excluded, special, file_stamp, same_file
from projects import detect, describe, pid, FILE_VER, sort_version
from semantic import scores, keywords, file_rank, rank_projects
from examples import ROOT as EXAMPLES, SAMPLES

CAP=50000
DOC_CAP=16000
EMBED_CAP=2400
COLUMNS='id,path,name,kind,size,modified,stamp,txt,sha,pid,vec,flag'
class Stop(Exception):pass
class Problem(Exception):pass

def public(r):
    return {k:r[k] for k in ('id','path','name','kind','size','modified','pid','flag')}

def safe_root(path,home):
    if not isinstance(path,str) or not path.strip():raise Problem('folder')
    raw=path.strip().strip('"')
    if raw.startswith(('//','\\\\')) or not Path(raw).is_absolute():raise Problem('local')
    path=Path(raw)
    try:
        if special(path.lstat()) or not path.is_dir():raise Problem('local')
        p=path.resolve(strict=True)
        if p==home or p.is_relative_to(home):raise Problem('private')
        return p
    except (OSError,ValueError,RuntimeError):raise Problem('folder')

def versions_for(projects,rows):
    groups=defaultdict(list)
    for r in rows:
        if r['kind'] not in ('package','doc','media','code'):continue
        stem=Path(r['path']).stem
        if m:=FILE_VER.search(stem):
            label=(stem[:m.start()].strip(' ._-')+' '+stem[m.end():].strip(' ._-')).strip()
            if label:
                groups[(str(Path(r['path']).parent),label.casefold())].append((label,dict(v=m[1],source='filename',name=r['name'],fid=r['id'])))
    out=[]
    for (path,_),arr in groups.items():
        if len({e[1]['v'] for e in arr})>1:
            out.append(dict(title=arr[0][0],path=path,versions=sorted([a for _,a in arr],key=lambda x:sort_version(x['v']),reverse=True)[:80]))
    same=defaultdict(list)
    for p in projects:
        if p['git']['remote']:same[p['git']['remote'].lower()].append(p)
    for url,items in same.items():
        if len(items)>1:
            out.append(dict(title=url.split('/')[-1],path=url,versions=[dict(v=p['version'],name=p['path'],source='copy',project=p['id']) for p in items]))
    return out[:300]

def chunks(rows):
    left=0
    while left<len(rows):
        yield rows[left:left+8]
        left+=8

class Library:
    def __init__(self,home,model,demo=False):
        self.home=Path(home).resolve()
        self.home.mkdir(exist_ok=True,parents=True)
        self.file=self.home/('sample.db' if demo else 'library.db')
        self.model=model
        self.demo=demo
        self.lock=threading.RLock()
        with closing(self.db()) as c:
            c.executescript("""
                CREATE TABLE IF NOT EXISTS files(
                    id TEXT PRIMARY KEY,path TEXT,name TEXT,kind TEXT,size INTEGER,modified REAL,
                    stamp TEXT,txt TEXT,sha TEXT,pid TEXT,vec BLOB,flag TEXT);
                CREATE INDEX IF NOT EXISTS by_project ON files(pid);
                CREATE TABLE IF NOT EXISTS semantic(id TEXT PRIMARY KEY,vec BLOB);
                CREATE TABLE IF NOT EXISTS snapshot(body TEXT);
            """)
            old=c.execute("SELECT body FROM snapshot").fetchone()
            self.info=json.loads(old[0]) if old else self.empty()
    def db(self):
        db=sqlite3.connect(self.file,timeout=8)
        db.row_factory=sqlite3.Row
        return db
    def empty(self):
        return dict(demo=self.demo,roots=[],projects=[],groups=[],counts={},files=0,size=0,embeddings=0,
            duplicates=0,redundant=0,skipped=0,warnings=0,reused=0,read=0,elapsed=0,updated=0,capped=False)
    def scan(self,folders,notify,stop):
        before=time.monotonic()
        info=self.empty()
        if self.demo:folders=[EXAMPLES]
        roots=[]
        for path in folders:
            p=safe_root(str(path),self.home)
            if any(p.is_relative_to(x) or x.is_relative_to(p) for x in roots):raise Problem('overlap')
            roots.append(p)
        info['roots']=list(map(str,roots))
        rows=[]
        projects=[]
        buckets=defaultdict(list)
        hashes=defaultdict(list)
        checked=set()
        used_doc=0
        def tick(phase,i=0,total=0,note=''):
            if stop.is_set():raise Stop
            notify(dict(phase=phase,done=i,total=total,note=note))
        with closing(self.db()) as c:
            tick('walk')
            for base in roots:
                if info['capped']:break
                todo=[(base,'')]
                while todo:
                    if len(rows)>=CAP or len(projects)>=1500:info['capped']=True;break
                    directory,owner=todo.pop()
                    tick('walk',len(rows),0,directory.name)
                    try:
                        if special(directory.lstat()):continue
                        with os.scandir(directory) as listing:
                            entries=sorted(listing,key=lambda x:x.name.casefold())
                    except OSError:
                        if base==directory:raise Problem('folder')
                        info['warnings']+=1
                        continue
                    names={entry.name.casefold() for entry in entries}
                    marker=detect(names,'.git' in names)
                    if marker and not (marker in ('entry','README') and owner):
                        owner=pid(directory)
                        projects.append(dict(id=owner,path=str(directory),marker=marker))
                    sub=[]
                    for e in entries:
                        try:
                            if excluded(e.name):
                                info['skipped']+=1
                                continue
                            # Windows DirEntry returns placeholder zeroes for volume & inode.
                            st=os.stat(e.path,follow_symlinks=False)
                            if special(st):
                                info['skipped']+=1
                                continue
                            path=Path(e.path)
                            if stat.S_ISDIR(st.st_mode):
                                if path!=self.home and path!=Path(__file__).resolve().parent/'models':sub.append((path,owner))
                                continue
                            if not stat.S_ISREG(st.st_mode):continue
                            if len(rows)>=CAP:info['capped']=True;break
                            if len(rows)%24==0:tick('walk',len(rows),0,e.name)
                            ident=pid(path)
                            stamp=file_stamp(st)
                            k=kind_of(path)
                            row=dict(id=ident,path=str(path),name=e.name,kind=k,size=st.st_size,modified=st.st_mtime,stamp=stamp,txt='',sha='',pid=owner,vec=None,flag='')
                            prev=c.execute("SELECT stamp,txt,vec,sha,flag FROM files WHERE id=?",(ident,)).fetchone()
                            if prev and stamp==prev['stamp'] and prev['flag'] not in ('unreadable','changed','limit'):
                                row.update(txt=prev['txt'],vec=prev['vec'],sha=prev['sha'],flag=prev['flag'])
                                info['reused']+=1
                            elif used_doc<DOC_CAP or e.name.lower().startswith("readme"):
                                row['txt'],row['flag']=extract(path,st.st_size,k)
                            elif k in ('doc','code'):row['flag']='limit'
                            if row['txt']:used_doc+=1
                            if row['flag'] in ('locked','unreadable','large','limit'):info['warnings']+=1
                            rows.append(row)
                            if owner:buckets[owner].append(row)
                            file_id=(st.st_dev,st.st_ino) if st.st_ino else ident
                            if st.st_size and file_id not in checked:
                                hashes[st.st_size].append(row)
                                checked.add(file_id)
                        except (OSError,ValueError,OverflowError):
                            info['warnings']+=1
                    todo.extend(reversed(sub))
            candidates=[r for arr in hashes.values() if len(arr)>1 for r in arr]
            by_hash=defaultdict(list)
            for i,r in enumerate(candidates):
                tick('hash',i,len(candidates),r['name'])
                try:
                    if not same_file(r):raise OSError
                    # Verify content even if timestamps were preserved by a copy tool.
                    digest=hashlib.sha256()
                    with open(r['path'],'rb') as f:
                        while data:=f.read(1024**2):
                            if stop.is_set():raise Stop
                            digest.update(data)
                    if not same_file(r):raise OSError
                    r['sha']=digest.hexdigest()
                    by_hash[r['sha']].append(r)
                except OSError:
                    r.update(sha='',flag='changed')
                    info['warnings']+=1
            redundant=[a for a in by_hash.values() if len(a)>1]
            info['duplicates']=len(redundant)
            info['redundant']=sum((len(a)-1)*a[0]['size'] for a in redundant)
            # Mark only confirmed duplicate groups, never count hardlinks as another copy.
            dups={r['id'] for a in redundant for r in a}
            for r in rows:
                if r['id'] not in dups:r['sha']=''
            passages=[]
            for j,p in enumerate(projects):
                tick('project',j,len(projects))
                docs=buckets[p['id']]
                text=describe(p,docs,SAMPLES.get(Path(p['path']).name) if self.demo else None)
                if j<500:passages.append(('p'+p['id'],text,None))
            info['groups']=versions_for(projects,rows)
            info['projects']=sorted(projects,key=lambda p:-p['mtime'])
            def priority(r):
                n=r['name'].lower()
                return (0 if n.startswith('readme') else 1 if r['txt'] and r['kind']=='doc' else 2 if r['txt'] else 3,-r['modified'])
            semantic=[]
            for row in sorted(rows,key=priority)[:EMBED_CAP]:
                if row['vec']:semantic.append((row['id'],row['vec']))
                else:passages.append((row['id'],row['name']+' '+row['txt'][:650],row))
            for i,b in enumerate(chunks(passages)):
                if self.model.failed:break
                tick('embed',i*8,len(passages))
                for (k,_,r),blob in zip(b,self.model.encode([v[1] for v in b])):
                    if not blob:continue
                    semantic.append((k,blob))
                    if r is not None:r['vec']=blob
            info.update(counts=dict(Counter(r['kind'] for r in rows)),read=used_doc,files=len(rows),size=sum(r['size'] for r in rows),embeddings=len(semantic),
                elapsed=round(time.monotonic()-before,1),updated=time.time())
            tick('save')
            with self.lock,c:
                c.execute('PRAGMA secure_delete=ON')
                c.execute('DELETE FROM files')
                c.execute('DELETE FROM semantic')
                c.execute('DELETE FROM snapshot')
                c.executemany('INSERT INTO files VALUES('+','.join(':'+x for x in COLUMNS.split(','))+')',rows)
                c.executemany('INSERT INTO semantic VALUES(?,?)',semantic)
                c.execute('INSERT INTO snapshot VALUES(?)',(json.dumps(info,ensure_ascii=False),))
                if stop.is_set():raise Stop
            self.info=info

    def query(self,q='',kind='',owner='',page=0,brief=False):
        q=q.strip()[:900]
        phrase=not re.fullmatch(r'[\w.-]*\d[\w.-]*',q,re.ASCII)
        vec=self.model.encode([q],True)[0] if q and phrase and self.info['embeddings'] else None
        tokens=keywords(q)
        n=36
        with self.lock,closing(self.db()) as c:
            sims=scores(vec,c.execute('SELECT id,vec FROM semantic')) if vec else {}
            cutoff=max(.858,max((v for k,v in sims.items() if not k.startswith('p')),default=0)-.027)
            ranks=rank_projects(self.info['projects'],sims,q,brief) if q else []
            if brief:n=5
            filters,values=[],[]
            if kind:filters.append('kind=?');values.append(kind)
            if owner:filters.append('pid=?');values.append(owner)
            cond=(' WHERE '+' AND '.join(filters)) if filters else ''
            files=[]
            sql='SELECT id,path,name,kind,size,modified,pid,flag,txt FROM files'+cond
            if not q:
                total=c.execute('SELECT count(*) FROM files'+cond,values).fetchone()[0]
                for r in c.execute(sql+' ORDER BY modified DESC,name LIMIT ? OFFSET ?',values+[n,n*page]):files.append(public(r))
            else:
                top=[]
                total=0
                for r in c.execute(sql,values):
                    sim=sims.get(r['id'],0)
                    hit=file_rank(r,q.casefold(),tokens,sim if sim>=cutoff else 0)
                    if hit is None or (brief and r['kind'] not in ('doc','media','image','package')):continue
                    total+=1
                    item=(hit[0],r['modified'],r['id'],hit,r)
                    if len(top)<(page+1)*n:heapq.heappush(top,item)
                    elif item>top[0]:heapq.heapreplace(top,item)
                for _,_,_,(_,reason,pos),r in sorted(top,reverse=True)[page*n:]:
                    files.append(dict(public(r),reason=reason,snippet=r['txt'][pos:pos+150]))
            return dict(files=files,total=total,more=total>(page+1)*n,matches=ranks,ai=bool(vec))

    def duplicates(self,page):
        with self.lock,closing(self.db()) as c:
            out=[]
            for r in c.execute("SELECT sha,count(*) n,max(size) size FROM files WHERE sha!='' GROUP BY sha ORDER BY size*(n-1) DESC LIMIT 30 OFFSET ?",(page*30,)):
                group=[public(k) for k in c.execute("SELECT * FROM files WHERE sha=? ORDER BY modified DESC",(r['sha'],))]
                out.append(dict(digest=r['sha'],size=r['size'],files=group))
            return out
    def file_data(self,fid):
        with self.lock,closing(self.db()) as c:
            r=c.execute('SELECT * FROM files WHERE id=?',(fid,)).fetchone()
            if not r:raise Problem('gone')
            return dict(public(r),text=r['txt'],unchanged=same_file(r))
    def reveal(self,ident):
        from subprocess import Popen
        p=next((a for a in self.info['projects'] if a['id']==ident),None)
        r=p or self.file_data(ident)
        path=Path(r['path'])
        if not path.exists() or not any(path.resolve().is_relative_to(Path(k)) for k in self.info['roots']):raise Problem('gone')
        if os.name!='nt':raise Problem('platform')
        # Only reveal the location. Never use os.startfile() on an indexed file.
        Popen([str(Path(os.environ['SystemRoot'])/'explorer.exe'),'/select,',str(path)])
        return True
