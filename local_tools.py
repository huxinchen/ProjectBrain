"""Local resource information and explicit, reversible, same-volume filing."""
from contextlib import closing
from pathlib import Path
from datetime import datetime
import ctypes
import json
import os
import re
import secrets
import shutil
import stat
import time
from extract import file_stamp,special,excluded
from library import Problem
from projects import detect

def machine(home):
    data=dict(threads=os.cpu_count() or 1,total=0,free=0,disk=shutil.disk_usage(home).free)
    if os.name=='nt':
        class Memory(ctypes.Structure):
            _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(k,ctypes.c_uint64) for k in ('total','free','page','pageFree','virtual','virtualFree','extended')]
        m=Memory()
        m.length=ctypes.sizeof(m)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
            data.update(total=m.total,free=m.free)
        installed=ctypes.c_uint64()
        if ctypes.windll.kernel32.GetPhysicallyInstalledSystemMemory(ctypes.byref(installed)):
            data['installed']=installed.value*1024
    return data

class ChangeWatch:
    """Optional Windows notifications, polled only while the workspace is idle."""
    def __init__(self):
        self.handles=[]
        self.pending=False
        self.since=0
        if os.name=='nt':
            self.kernel=ctypes.WinDLL('kernel32',use_last_error=True)
            self.open=self.kernel.FindFirstChangeNotificationW
            self.open.argtypes=[ctypes.c_wchar_p,ctypes.c_int,ctypes.c_uint32]
            self.open.restype=ctypes.c_void_p
    def close(self):
        for h in self.handles:self.kernel.FindCloseChangeNotification(h)
        self.handles=[]
        self.pending=False
    def arm(self,roots,home,initial=False):
        self.close()
        if os.name!='nt':return
        for root in roots:
            # Avoid triggering on our own index writes.
            if Path(home).resolve().is_relative_to(Path(root)):continue
            try:
                if not regular_dir(Path(root)):continue
                h=self.open(str(root),1,1|2|8|16)
            except OSError:continue
            if h and h!=ctypes.c_void_p(-1).value:self.handles.append(ctypes.c_void_p(h))
        self.pending=initial and bool(self.handles)
        self.since=time.monotonic()
    def changed(self):
        now=time.monotonic()
        for handle in self.handles:
            if self.kernel.WaitForSingleObject(handle,0)==0:
                self.pending=True
                self.kernel.FindNextChangeNotification(handle)
        return self.pending and now-self.since>=30

DEST='ProjectBrain-Sorted'
SUFFIXES=set('pdf doc docx ppt pptx xls xlsx csv txt md rtf odt epub png jpg jpeg bmp gif heic tif tiff webp avif mp4 mov mkv avi mp3 wav webm m4a flac zip rar 7z'.split())
RULES=[
 (r'回单|发票|报销|收据|收款|invoice|receipt|账单','单据','Receipts'),
 (r'报价|合同|投标|询价|采购单|quotation|contract|purchase order','商务资料','Business'),
 (r'截图|截屏|屏幕快照|screenshot','截图','Screenshots'),
 (r'产品图|主图|商品|货号|\bsku\b|catalogue','商品资料','Products')]
FALLBACK={'doc':('文档','Documents'),'image':('图片','Images'),'media':('音视频','Media'),'package':('压缩包','Archives')}

def category(row,scheme,en):
    if scheme=='month':return datetime.fromtimestamp(row['modified']).strftime('%Y-%m')
    if scheme=='smart':
        content=row['name']+'\n'+row['snippet']
        for rule,zh,eng in RULES:
            if re.search(rule,content,re.I):return eng if en else zh
    return FALLBACK[row['kind']][int(en)]

def regular_dir(p):
    st=p.lstat()
    return stat.S_ISDIR(st.st_mode) and not special(st) and p.resolve()==p

def regular_file(p):
    st=p.lstat()
    if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or not st.st_ino or special(st) or p.resolve()!=p:
        raise OSError('unsupported source')
    return st

def same_identity(p,stamp):
    # Windows renames can affect change times. Never restore a different object.
    current=file_stamp(regular_file(p)).split(':')
    old=stamp.split(':')
    return current[:2]+current[3:]==old[:2]+old[3:]

def protected(root):
    if not regular_dir(root) or root.parent==root or any((x/'.git').exists() for x in (root,*root.parents)):return True
    with os.scandir(root) as folder:
        names={x.name.casefold() for x in folder}
    return bool(detect(names,'.git' in names))

def child_folder(root,relative,create=False):
    parts=Path(relative).parts
    if len(parts)!=2 or parts[0]!=DEST or parts[1] in ('.','..') or any(x in parts[1] for x in ':\\/'):raise OSError
    if not regular_dir(root):raise OSError
    directory=root
    for part in parts:
        directory=directory/part
        if create:directory.mkdir(exist_ok=True)
        if not regular_dir(directory):raise OSError
    return directory

def move_new(src,dst):
    # On Windows rename fails if the target exists. Never use replace or copy/delete.
    if os.name!='nt':raise Problem('platform')
    if os.path.lexists(dst):raise FileExistsError
    os.rename(src,dst)

class Filing:
    def __init__(self,home):
        self.log=Path(home)/'filing-history.json'
        self.plan=None
    def read(self):
        if not self.log.exists():return []
        try:
            obj=json.loads(self.log.read_text(encoding='utf-8'))
            if not isinstance(obj,list):raise ValueError
            return obj
        except (OSError,ValueError):raise Problem('filinglog')
    def save(self,items):
        tmp=self.log.with_suffix('.tmp')
        with tmp.open('w',encoding='utf-8') as f:
            json.dump(items,f,ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(self.log)
    def prune(self,roots):
        self.plan=None
        if self.log.exists():
            rows=self.read()
            kept=[b for b in rows if b['root'] in roots]
            if len(rows)!=len(kept):self.save(kept)
    def valid(self,b,root):
        if b['root']!=str(root):raise Problem('expiredplan')
        for row in b['items']:
            name=row['name']
            if not name or name!=Path(name).name or name in ('.','..') or ':' in name or '/' in name or '\\' in name:raise Problem('filinglog')
    def preview(self,lib,index,scheme='smart',en=False):
        if lib.demo or index<0 or index>=len(lib.info['roots']) or scheme not in ('smart','month','type'):raise Problem('request')
        root=Path(lib.info['roots'][index])
        journal=self.read()
        undo=next((x for x in reversed(journal) if x['root']==str(root)),None)
        if undo:
            self.valid(undo,root)
            undo={'token':undo['token'],'count':len(undo['items']),'when':undo['when'],'items':[
                {'name':r['name'],'to':r['to']} for r in undo['items']]}
        try:blocked=protected(root)
        except OSError:blocked=True
        plan=dict(root=str(root),token=secrets.token_urlsafe(22),when=time.time(),items=[])
        self.plan=plan
        skipped=0
        if not blocked:
            with lib.lock,closing(lib.db()) as c:
                for row in c.execute("SELECT id,name,path,stamp,modified,kind,substr(txt,1,700) snippet FROM files WHERE pid='' AND kind IN ('image','doc','package','media') ORDER BY name COLLATE NOCASE"):
                    p=Path(row['path'])
                    if p.parent!=root:continue
                    if (p.suffix.lower()[1:] not in SUFFIXES or excluded(p.name) or p.name.startswith(('.','~'))
                        or p.stem.lower() in ('desktop','readme','license','changelog','requirements','thumbs')):
                        skipped+=1
                        continue
                    try:
                        if file_stamp(regular_file(p))!=row['stamp']:raise OSError
                        dest=Path(DEST)/category(row,scheme,en)
                        if any(os.path.lexists(d) and not regular_dir(d) for d in (root/DEST,root/dest)):raise OSError
                        if os.path.lexists(root/dest/p.name):raise OSError
                        plan['items'].append(dict(id=row['id'],name=p.name,to=str(dest),stamp=row['stamp']))
                    except (OSError,ValueError,OverflowError):skipped+=1
                    if len(plan['items'])==100:break
        return dict(token=plan['token'],root=str(root),blocked=blocked,undo=undo,skipped=skipped,
                    items=[{k:v for k,v in r.items() if k!='stamp'} for r in plan['items']])
    def apply(self,lib,token,ids):
        batch=self.plan
        if (lib.demo or not batch or batch['root'] not in lib.info['roots'] or token!=batch['token']
                or time.time()-batch['when']>600):raise Problem('expiredplan')
        if not isinstance(ids,list) or not ids or any(not isinstance(i,str) for i in ids):raise Problem('request')
        batch={**batch,'items':[r for r in batch['items'] if r['id'] in ids]}
        if len(batch['items'])!=len(ids):raise Problem('expiredplan')
        self.plan=None
        root=Path(batch['root'])
        self.valid(batch,root)
        if protected(root):raise Problem('expiredplan')
        journal=self.read()
        # Record intent before the first rename so a crash still permits recovery.
        self.save(journal+[batch])
        moved=[]
        for row in batch['items']:
            try:
                src=root/row['name']
                dst=child_folder(root,row['to'],True)/row['name']
                if file_stamp(regular_file(src))!=row['stamp']:continue
                move_new(src,dst)
                moved.append(row)
            except OSError:continue
        if moved:journal.append({**batch,'items':moved})
        self.save(journal)
        return dict(done=len(moved),skipped=len(batch['items'])-len(moved))
    def undo(self,lib,token):
        journal=self.read()
        batch=next((x for x in journal if x['token']==token),None)
        if lib.demo or not batch or batch['root'] not in lib.info['roots']:raise Problem('expiredplan')
        root=Path(batch['root'])
        self.valid(batch,root)
        if batch is not next(b for b in reversed(journal) if b['root']==str(root)):raise Problem('expiredplan')
        self.plan=None
        pending=[]
        done=0
        for row in batch['items']:
            try:
                dst=root/row['name']
                if not regular_dir(root):raise OSError
                if os.path.lexists(dst) and same_identity(dst,row['stamp']):continue
                src=child_folder(root,row['to'])/row['name']
                if not same_identity(src,row['stamp']):raise OSError
                move_new(src,dst)
                done+=1
            except OSError:pending.append(row)
        if pending:batch['items']=pending
        else:journal.remove(batch)
        self.save(journal)
        return dict(done=done,skipped=len(pending))
