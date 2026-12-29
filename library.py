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
from bisect import bisect_right
from extract import kind_of, extract, excluded, special, file_stamp, same_file
from projects import detect, describe, pid, FILE_VER, sort_version
from semantic import scores, keywords, file_rank, rank_projects,parse_question,requested_text
from insights import version_family, compare_entries
import vision_search as vs
import base64,io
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
        family=version_family(r['name'])
        if family and family[0]:
            label=family[0]
            groups[(str(Path(r['path']).parent),label.casefold())].append((label,dict(v=family[1],source='variant',name=r['name'],fid=r['id'],time=r['modified'])))
        elif m:=FILE_VER.search(stem):
            label=(stem[:m.start()].strip(' ._-')+' '+stem[m.end():].strip(' ._-')).strip()
            if label:
                groups[(str(Path(r['path']).parent),label.casefold())].append((label,dict(v=m[1],source='filename',name=r['name'],fid=r['id'])))
    out=[]
    for (path,_),arr in groups.items():
        if len({e[1]['v'] for e in arr})>1:
            out.append(dict(title=arr[0][0],path=path,versions=sorted([a for _,a in arr],key=lambda x:(sort_version(x['v']),x.get('time',0)),reverse=True)[:80]))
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
                CREATE TABLE IF NOT EXISTS visual(id TEXT PRIMARY KEY,vec BLOB);
                CREATE TABLE IF NOT EXISTS snapshot(body TEXT);
            """)
            old=c.execute("SELECT body FROM snapshot").fetchone()
            self.info=json.loads(old[0]) if old else self.empty()
        self._folder_cache=(None,[])
    def folder_stats(self):
        """Count all indexed paths, including files outside recognized projects."""
        with self.lock:
            if self._folder_cache[0] is self.info:return self._folder_cache[1]
            roots=self.info['roots']
            result=[dict(total=0,size=0,counts=Counter()) for _ in roots]
            if len(roots)==1:
                result[0].update(total=self.info['files'],size=self.info['size'],counts=self.info['counts'])
            elif roots:
                prefixes={os.path.join(root,''):i for i,root in enumerate(roots)}
                ordered=sorted(prefixes)
                with closing(self.db()) as c:
                    for path,kind,size in c.execute('SELECT path,kind,size FROM files'):
                        k=bisect_right(ordered,path)-1
                        if k<0 or not path.startswith(ordered[k]):continue
                        record=result[prefixes[ordered[k]]]
                        record['total']+=1
                        record['size']+=size
                        record['counts'][kind]+=1
            self._folder_cache=(self.info,result)
            return result
    def missing_vectors(self):
        if self.demo or not self.info['files'] or self.model.failed:return False
        if self.info.get('vectorCheck')==self.info['updated']:return False
        with closing(self.db()) as c:
            return c.execute('SELECT count(*) FROM files WHERE vec IS NOT NULL').fetchone()[0] < min(self.info['files'],EMBED_CAP)
    def repair_vectors(self,notify,stop):
        """Backfill only missing embeddings from indexed excerpts. Preserve the scan."""
        with closing(self.db()) as c:
            rows=c.execute("""SELECT id,name,substr(txt,1,650) AS snippet,vec IS NULL AS missing
                FROM files ORDER BY CASE WHEN lower(name) LIKE 'readme%' THEN 0
                WHEN txt<>'' AND kind='doc' THEN 1 WHEN txt<>'' THEN 2 ELSE 3 END,
                modified DESC,rowid LIMIT ?""",(EMBED_CAP,)).fetchall()
            pending=[(r['id'],r['name']+' '+(r['snippet'] or '')) for r in rows if r['missing']]
            additions=[]
            for batch in chunks(pending):
                if stop.is_set():raise Stop
                notify(dict(phase='repair',done=len(additions),total=len(pending),note=''))
                vscores=self.model.encode([v for _,v in batch])
                if len(vscores)!=len(batch) or not all(vscores):raise Problem('vectorfailed')
                additions.extend((ident,vec) for (ident,_),vec in zip(batch,vscores))
            if stop.is_set():raise Stop
            with self.lock,c:
                c.executemany('UPDATE files SET vec=? WHERE id=? AND vec IS NULL',((v,k) for k,v in additions))
                c.executemany('INSERT OR REPLACE INTO semantic(id,vec) VALUES(?,?)',additions)
                updated=dict(self.info,embeddings=c.execute('SELECT count(*) FROM semantic').fetchone()[0],
                             vectorCheck=self.info['updated'])
                c.execute('UPDATE snapshot SET body=?',(json.dumps(updated,ensure_ascii=False),))
                if stop.is_set():raise Stop
            self.info=updated
    def db(self):
        db=sqlite3.connect(self.file,timeout=8)
        db.row_factory=sqlite3.Row
        return db
    def empty(self):
        return dict(demo=self.demo,roots=[],projects=[],groups=[],counts={},files=0,size=0,embeddings=0,images=0,ocr=0,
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
        char_budget=110000000
        visual={}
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
                    inside=directory.name.casefold() in ('src','app','test','tests','static','public','docs','dist','release','examples','demo','assets','lib','build','models','licenses','resources','scripts','tools')
                    if not marker and re.search('案例|项目|交付|提案|客户|portfolio|proposal',directory.name,re.I) and any(x.endswith(('.pdf','.pptx','.md','.docx','.mp4')) for x in names):
                        marker='case'
                    if marker and not (owner and (inside and marker!='git' or marker=='case' and inside)):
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
                            if k in ('doc','code') and (used_doc>=DOC_CAP or char_budget<=0):
                                row['flag']='limit'
                            elif prev and stamp==prev['stamp'] and prev['flag'] not in ('unreadable','changed','limit'):
                                row.update(txt=prev['txt'],vec=prev['vec'],sha=prev['sha'],flag=prev['flag'])
                                info['reused']+=1
                            elif used_doc<DOC_CAP and char_budget>0:
                                row['txt'],row['flag']=extract(path,st.st_size,k)
                            elif k in ('doc','code'):row['flag']='limit'
                            if row['txt'] and k in ('doc','code'):
                                if len(row['txt'])>char_budget:
                                    row.update(txt=row['txt'][:char_budget],flag='limit',vec=None)
                                used_doc+=1
                                char_budget-=len(row['txt'])
                            if k=='image' and prev and stamp==prev['stamp']:
                                saved=c.execute("SELECT vec FROM visual WHERE id=?",(ident,)).fetchone()
                                if saved:visual[ident]=saved['vec']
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
            photos=sorted([r for r in rows if vs.ok(r)],key=lambda r:-r['modified'])[:600]
            visual={r['id']:visual[r['id']] for r in photos if r['id'] in visual}
            known_images={r['sha']:(visual[r['id']],r['txt']) for r in photos if r['sha'] and r['id'] in visual}
            if vs.AVAILABLE:
                for i,r in enumerate(photos):
                    tick('visual',i,len(photos),r['name'])
                    if r['id'] in visual:continue
                    try:
                        if not same_file(r):raise OSError
                        if r['sha'] and r['sha'] in known_images:
                            vec,words=known_images[r['sha']]
                        else:
                            vec,words=vs.analyze(r['path'])
                            if r['sha']:known_images[r['sha']]=(vec,words)
                        if not same_file(r):raise OSError
                        visual[r['id']]=vec
                        r.update(txt=words,vec=None,flag='')
                    except Exception:
                        info['warnings']+=1
                        r['flag']='unreadable'
            info['images']=len(visual)
            info['ocr']=sum(bool(r['txt']) for r in photos)
            passages=[]
            semantic=[]
            previous={p['id']:p for p in self.info['projects']}
            for j,p in enumerate(projects):
                tick('project',j,len(projects))
                docs=buckets[p['id']]
                text=describe(p,docs,SAMPLES.get(Path(p['path']).name) if self.demo else None)
                if j<500:
                    key='p'+p['id']
                    p['textKey']=hashlib.sha256(text.encode('utf-8','replace')).hexdigest()
                    old=previous.get(p['id'],{})
                    cached=c.execute('SELECT vec FROM semantic WHERE id=?',(key,)).fetchone() if p['textKey']==old.get('textKey') else None
                    if cached:semantic.append((key,cached['vec']))
                    else:passages.append((key,text,None))
            info['groups']=versions_for(projects,rows)
            info['projects']=sorted(projects,key=lambda p:-p['mtime'])
            def priority(r):
                n=r['name'].lower()
                return (0 if n.startswith('readme') else 1 if r['txt'] and r['kind']=='doc' else 2 if r['txt'] else 3,-r['modified'])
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
                c.execute('DELETE FROM visual')
                c.executemany('INSERT INTO visual VALUES(?,?)',visual.items())
                c.execute('DELETE FROM snapshot')
                c.executemany('INSERT INTO files VALUES('+','.join(':'+x for x in COLUMNS.split(','))+')',rows)
                c.executemany('INSERT INTO semantic VALUES(?,?)',semantic)
                c.execute('INSERT INTO snapshot VALUES(?)',(json.dumps(info,ensure_ascii=False),))
                if stop.is_set():raise Stop
            self.info=info

    def query(self,q='',kind='',owner='',page=0,brief=False,root=''):
        q=q.strip()[:900]
        if brief:q=requested_text(q)
        recent=bool(re.search(r'最近(?:修改|更新)|近期更新|recently modified',q,re.I))
        q,window,strict=parse_question(q)
        phrase=not strict
        vec=self.model.encode([q],True)[0] if q and phrase and self.info['embeddings'] else None
        tokens=keywords(q)
        n=36
        with self.lock,closing(self.db()) as c:
            if root and root not in self.info['roots']:raise Problem('gone')
            prefix=os.path.join(root,'') if root else ''
            sims=scores(vec,c.execute('SELECT id,vec FROM semantic')) if vec else {}
            if prefix and sims:
                scoped={r['id'] for r in c.execute('SELECT id FROM files WHERE substr(path,1,?)=?',(len(prefix),prefix))}
                sims={k:v for k,v in sims.items() if k.startswith('p') or k in scoped}
            cutoff=max(.858,max((v for k,v in sims.items() if not k.startswith('p')),default=0)-.027)
            projects=self.info['projects']
            if prefix:projects=[p for p in projects if p['path']==root or p['path'].startswith(prefix)]
            if window:projects=[p for p in projects if window[0]<=p['mtime']<window[1]]
            ranks=rank_projects(projects,sims,q,brief,strict) if q else [{'id':p['id']} for p in projects[:10]] if (window or recent) and not brief else []
            if brief and not ranks:
                return dict(files=[],total=0,more=False,matches=[],ai=bool(vec),window=window,strict=strict)
            if brief:n=5
            filters,values=[],[]
            if prefix:filters.append('substr(path,1,?)=?');values.extend([len(prefix),prefix])
            if brief:
                filters.append('pid IN ('+','.join('?' for r in ranks)+')')
                values.extend(r['id'] for r in ranks)
            if kind:filters.append('kind=?');values.append(kind)
            if owner:filters.append('pid=?');values.append(owner)
            if window:filters.append('modified>=? AND modified<?');values.extend(window)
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
                    hit=file_rank(r,q.casefold(),tokens,sim if sim>=cutoff else 0,strict)
                    if hit is None or (brief and r['kind'] not in ('doc','media','image','package')):continue
                    total+=1
                    item=(hit[0],r['modified'],r['id'],hit,r)
                    if len(top)<(page+1)*n:heapq.heappush(top,item)
                    elif item>top[0]:heapq.heapreplace(top,item)
                for _,_,_,(_,reason,pos),r in sorted(top,reverse=True)[page*n:]:
                    files.append(dict(public(r),reason=reason,snippet=r['txt'][pos:pos+150]))
            return dict(files=files,total=total,more=total>(page+1)*n,matches=ranks,ai=bool(vec),window=window,strict=strict)

    def images(self,q='',fid='',data=None,page=0,expand=False):
        q=q.strip()
        with self.lock,closing(self.db()) as c:
            refs=list(c.execute('SELECT id,vec FROM visual'))
            if fid:
                vec=dict(refs).get(fid)
                if not vec:raise Problem('gone')
            elif data is not None:
                if not vs.AVAILABLE:raise Problem('noimages')
                try:vec=vs.encode(vs.opened(io.BytesIO(data)))
                except Exception:raise Problem('badimage')
            elif q and vs.AVAILABLE:vec=vs.image_query(q)
            else:vec=None
            ranks=scores(vec,refs)
            if not fid and data is None:
                q=q.casefold().strip()
                for f in c.execute('SELECT id,name,txt FROM files WHERE kind="image"'):
                    if q and (q in f['txt'].casefold() or q in f['name'].casefold()):ranks[f['id']]=1.1
            # Keep direct OCR and filename matches. For CLIP use a floor plus a
            # distance to the top visual hit, excluding the synthetic literal score.
            visual_top=max((v for k,v in ranks.items() if k!=fid and v<=1.001),default=0)
            cutoff=.18 if expand else max(.245,visual_top-.035)
            if not expand and any(v>1.001 for v in ranks.values()):cutoff=1.001
            if data is not None or fid:cutoff=0 if expand else max(.53,visual_top-.18)
            names=[k for k,v in sorted(ranks.items(),key=lambda pair:-pair[1]) if k!=fid and v>=cutoff] if (q or fid or data is not None) else [k for k,_ in refs]
            known={k for k,_ in refs}
            cards=[]
            for k in names[page*24:page*24+24]:
                r=c.execute('SELECT * FROM files WHERE id=?',(k,)).fetchone()
                if r:
                    item=public(r)
                    score=ranks.get(k)
                    item.update(text=r['txt'][:100],score=round(score,3) if score is not None else None,similar=k in known,
                                reason='literal' if score is not None and score>1.001 else 'reference' if fid or data is not None else 'visual' if q else '')
                    cards.append(item)
            return cards

    def preview(self,fid,large=False):
        r=self.file_data(fid)
        if not vs.ok(r) or not r['unchanged']:raise Problem('gone')
        try:
            content=vs.jpeg(vs.opened(r['path']),960 if large else 320)
            return 'data:image/jpeg;base64,'+base64.b64encode(content).decode()
        except Exception:raise Problem('badimage')

    def compare(self,a,b):
        f,g=[self.file_data(i) for i in (a,b)]
        return dict(left={k:f[k] for k in ('name','modified','size','path')},right={k:g[k] for k in ('name','modified','size','path')},
                    **compare_entries(f,g))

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
