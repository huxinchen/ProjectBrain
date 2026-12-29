"""ProjectBrain desktop entry point. The browser stays on a loopback origin."""
import argparse
import base64
import json
import os
import secrets
import sys
import multiprocessing
import queue
import socket
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path

from library import Library,Problem,Stop,safe_root
from semantic import Embedder
from examples import ROOT as EXAMPLES
from chat import Assistant,ROOT as CHAT_DIR
from local_tools import Filing,machine,ChangeWatch
import vision_search

HERE=Path(__file__).resolve().parent
STATIC=HERE/'static'
VERSION='2.1.1'
DATA=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'ProjectBrain-v2'
MIMES={'index.html':'text/html','style.css':'text/css','app.js':'text/javascript','art.js':'text/javascript','logo.svg':'image/svg+xml'}

MIMES['controls.js']='text/javascript'
MIMES.update({'studio.js':'text/javascript','studio.css':'text/css','organize.js':'text/javascript','organize.css':'text/css'})

class Controller:
    def __init__(self,home):
        self.home=Path(home)
        self.model=Embedder()
        self.chat=Assistant()
        self.user=Library(home,self.model)
        self.demo=Library(home,self.model,True)
        self.active=self.user if self.user.info['roots'] else self.demo
        self.stop=threading.Event()
        self.shutdown=threading.Event()
        self.job_lock=threading.RLock()
        self.filing=Filing(self.home)
        self.changes=ChangeWatch()
        self.job=dict(running=False,phase='idle',error='',seq=0)
        self.pick=None
        self.worker=None
        self.preferences=self.home/'preferences.json'
        try:self.prefs=json.loads(self.preferences.read_text(encoding='utf-8'))
        except (OSError,ValueError):self.prefs={}
        self.chat.mode=self.prefs.get('runtime','eco')
        if self.chat.mode=='custom' and not (CHAT_DIR/'custom.gguf').is_file():self.chat.mode='eco'
        if self.active.demo:self.ensure_demo()
        elif self.user.missing_vectors():self.start(self.user,self.user.info['roots'],repair=True)
        elif self.prefs.get('automatic'):self.changes.arm(self.user.info['roots'],self.home,True)
    def ensure_demo(self):
        if self.demo.info['roots']!=[str(EXAMPLES)] or (not self.model.failed and not self.demo.info['embeddings']):
            self.start(self.demo,[])
    def start(self,lib,paths,repair=False):
        with self.job_lock:
            if self.job['running']:raise Problem('busy')
            self.filing.plan=None
            self.chat.stop(True)
            if not lib.demo and self.prefs.get('automatic'):self.changes.arm(paths,self.home)
            self.stop.clear()
            seq=self.job['seq']+1
            status=dict(running=True,phase='repair' if repair else 'walk',done=0,total=0,note='',seq=seq,error='',sample=lib.demo,repair=repair)
            self.job=status
            def update(fields):
                self.job={**status,**fields}
            def run():
                error=''
                try:
                    if repair:lib.repair_vectors(update,self.stop)
                    else:
                        if self.model.failed:self.model.retry()
                        lib.scan(paths,update,self.stop)
                    self.active=lib
                    if not lib.demo and not repair:self.filing.prune(lib.info['roots'])
                except Stop:error='cancelled'
                except Problem as e:error=str(e)
                except Exception:
                    if sys.stderr:
                        import traceback
                        traceback.print_exc()
                    error='failed'
                finally:
                    if self.chat.mode!='auto':vision_search.unload()
                    if error and not lib.demo and self.prefs.get('automatic'):
                        self.changes.arm(self.user.info['roots'],self.home)
                    self.job=dict(running=False,phase='idle',seq=seq,error=error,repair=repair)
            self.worker=threading.Thread(target=run,daemon=True)
            self.worker.start()
        return self.job
    def api(self,op,d):
        lib=self.active
        if op=='status':return self.job
        if op=='state':
            return dict(info=lib.info,folders=self.user.info['roots'],job=self.job,model=not self.model.failed,
                version=VERSION,canPick=bool(self.pick),home=str(self.home),prefs=self.prefs,chat=self.chat.available,
                runtime=self.chat.mode,custom=(CHAT_DIR/'custom.gguf').is_file(),device=machine(self.home),
                watched=len(self.changes.handles),folderStats=lib.folder_stats())
        if op=='autocheck':
            with self.job_lock:
                if (self.job['running'] or self.shutdown.is_set() or self.active.demo or self.active!=lib
                    or not self.prefs.get('automatic') or self.chat.peek()['running']):return False
                if self.changes.changed():return self.start(lib,lib.info['roots'])
                return False
        if op in ('plan','filemove','fileundo'):
            with self.job_lock:
                if self.job['running'] or self.shutdown.is_set():raise Problem('busy')
                if self.active.demo or self.active!=lib:raise Problem('request')
                if op=='plan':
                    return self.filing.preview(lib,int(d.get('index',0)),d.get('scheme','smart'),bool(d.get('en')))
                if self.chat.peek()['running']:raise Problem('busy')
                token=d.get('token')
                result=self.filing.apply(lib,token,d.get('ids')) if op=='filemove' else self.filing.undo(lib,token)
                result['job']=self.start(lib,lib.info['roots'])
                return result
        if op in ('prefs','runtime','autoindex'):
            with self.job_lock:
                updated=self.prefs.copy()
                if op=='autoindex':
                    if self.job['running']:raise Problem('busy')
                    updated['automatic']=d.get('enabled') is True
                elif op=='runtime':
                    mode=d.get('mode')
                    if mode not in ('auto','eco','cpu','custom'):raise Problem('request')
                    if mode=='custom' and not (CHAT_DIR/'custom.gguf').is_file():raise Problem('nomodel')
                    if self.job['running'] or self.chat.peek()['running']:raise Problem('busy')
                    updated['runtime']=mode
                else:
                    updated.update(en=bool(d.get('en')),layout='list' if d.get('layout')=='list' else 'grid',
                        starred=[x for x in d.get('starred',[]) if isinstance(x,str) and len(x)==16][:1000])
                tmp=self.preferences.with_suffix('.tmp')
                tmp.write_text(json.dumps(updated),encoding='utf-8')
                tmp.replace(self.preferences)
                self.prefs=updated
                if op=='autoindex':
                    self.changes.arm(self.user.info['roots'] if updated['automatic'] else [],self.home,True)
                    return len(self.changes.handles)
                if op=='runtime':
                    self.chat.stop(True)
                    self.chat.mode=mode
            return True
        if op=='cancel':
            self.stop.set()
            return True
        if op=='quit':
            self.shutdown.set()
            return True
        if op in ('switch','scan','choose','remove','clear','add') and self.job['running']:raise Problem('busy')
        if op=='switch':
            with self.job_lock:
                if self.job['running']:raise Problem('busy')
                self.filing.plan=None
                self.chat.stop(True)
                self.active=self.demo if d.get('demo') else self.user
                if self.active.demo:self.ensure_demo()
            return True
        if op=='choose':
            if not self.pick:raise Problem('platform')
            return self.pick()
        paths=self.user.info['roots'][:]
        if op=='add':
            p=safe_root(d.get('path'),self.home)
            if any(p.is_relative_to(r) or Path(r).is_relative_to(p) for r in paths):raise Problem('overlap')
            return self.start(self.user,paths+[str(p)])
        if op=='remove':
            root=d.get('path')
            if root not in paths:raise Problem('gone')
            return self.start(self.user,[r for r in paths if r!=root])
        if op=='clear':return self.start(self.user,[])
        if op=='scan':return self.start(lib,lib.info['roots'])
        if op=='ask':
            with self.job_lock:
                if self.job['running'] or self.shutdown.is_set():raise Problem('busy')
                return self.chat.ask(self.active,str(d.get('q','')),str(d.get('pid','')),bool(d.get('en')))
        if op=='answer':return self.chat.peek()
        if op=='stopchat':
            self.chat.stop(bool(d.get('reset')))
            return self.chat.peek()
        if op=='images':
            data=None
            if d.get('data'):
                try:data=base64.b64decode(d['data'],validate=True)
                except (ValueError,TypeError):raise Problem('badimage')
                if len(data)>8*1024**2:raise Problem('badimage')
            return lib.images(str(d.get('q',''))[:160],str(d.get('id','')),data,max(0,int(d.get('page',0))),d.get('expand') is True)
        if op=='preview':return lib.preview(str(d.get('id','')),bool(d.get('large')))
        if op=='compare':return lib.compare(str(d.get('a','')),str(d.get('b','')))
        if op in ('query','brief'):
            return lib.query(str(d.get('q','')),str(d.get('kind','')),str(d.get('pid','')),max(0,min(2000,int(d.get('page',0)))),op=='brief',str(d.get('root','')))
        if op=='dups':return lib.duplicates(max(0,int(d.get('page',0))))
        if op=='file':return lib.file_data(str(d.get('id')))
        if op=='reveal':return lib.reveal(str(d.get('id')))
        raise Problem('request')

class Server(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,control):
        super().__init__(('127.0.0.1',0),Handler)
        self.control=control
        self.key=secrets.token_urlsafe(32)
        self.origin='http://127.0.0.1:'+str(self.server_port)
        self.url=self.origin+'/#'+self.key

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def setup(self):
        super().setup()
        self.connection.settimeout(12)
    def send(self,data,typ='application/json',code=200):
        if typ=='application/json':data=json.dumps(data,ensure_ascii=False).encode('utf-8','replace')
        try:
            self.send_response(code)
            self.send_header('Content-Type',typ+'; charset=utf-8')
            self.send_header('Content-Length',str(len(data)))
            self.send_header('Cache-Control','no-store')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Security-Policy',"default-src 'none'; connect-src 'self'; img-src 'self' data:; script-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError,ConnectionError,TimeoutError):pass
    def host_ok(self):
        return self.headers.get('Host')==self.server.origin[7:]
    def do_GET(self):
        name=self.path[1:] or 'index.html'
        if not self.host_ok() or name not in MIMES:return self.send({},code=404)
        self.send((STATIC/name).read_bytes(),MIMES[name])
    def do_POST(self):
        if (not self.host_ok() or self.headers.get('Origin')!=self.server.origin or
            not secrets.compare_digest(self.headers.get('X-ProjectBrain','').encode(),self.server.key.encode())
            or not self.path.startswith('/api/') or self.headers.get_content_type()!='application/json'):
            return self.send(dict(error='denied'),code=403)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if size<2 or size>(12*1024**2 if self.path=='/api/images' else 32768):raise Problem('request')
            body=json.loads(self.rfile.read(size))
            if not isinstance(body,dict):raise Problem('request')
            result=self.server.control.api(self.path[5:],body)
            self.send(dict(data=result))
        except Problem as e:self.send(dict(error=str(e)),code=400)
        except (ValueError,TypeError,KeyError):self.send(dict(error='request'),code=400)
        except Exception:self.send(dict(error='failed'),code=500)

def desktop(control,server):
    import tkinter as tk
    from tkinter import filedialog
    import ctypes
    if os.name=='nt':
        try:ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:pass
    root=tk.Tk()
    root.title('ProjectBrain · 项目大脑')
    root.configure(bg='#f6f7fc')
    root.resizable(False,False)
    if (STATIC/'icon.ico').exists():root.iconbitmap(str(STATIC/'icon.ico'))
    frame=tk.Frame(root,padx=30,pady=24,bg='#f6f7fc')
    frame.pack()
    tk.Label(frame,text='ProjectBrain    项目大脑',font=('Microsoft YaHei UI',17,'bold'),bg='#f6f7fc',fg='#17223b').pack(anchor='w')
    tk.Label(frame,text='●  本地服务运行中    Local workspace is running',font=('Microsoft YaHei UI',10),bg='#f6f7fc',fg='#127058').pack(pady=(9,16),anchor='w')
    def launch():webbrowser.open(server.url)
    tk.Button(frame,text='打开工作台    Open workspace',command=launch,bg='#5046d9',fg='white',font=('Microsoft YaHei UI',11,'bold'),pady=8,padx=24,relief='flat',cursor='hand2').pack(fill='x')
    tk.Label(frame,text='关闭此窗口即可退出  /  Close this window to quit',font=('Microsoft YaHei UI',9),bg='#f6f7fc',fg='#576079').pack(pady=(17,0))
    jobs=queue.Queue()
    def choose():
        result=queue.Queue()
        jobs.put(result)
        try:return result.get(timeout=300)
        except queue.Empty:return ''
    control.pick=choose
    def process():
        if control.shutdown.is_set():
            root.destroy()
            return
        if not jobs.empty():
            r=jobs.get()
            root.deiconify()
            root.attributes('-topmost',True)
            selected=''
            try:selected=filedialog.askdirectory(parent=root,title='选择本机文件夹  ·  Select a folder',mustexist=True)
            finally:
                root.attributes('-topmost',False)
                r.put(str(selected or ''))
                root.iconify()
        root.after(120,process)
    root.after(150,launch)
    root.after(100,process)
    root.mainloop()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--headless',action='store_true',help='No browser. Print the temporary local session URL.')
    ap.add_argument('--data',type=Path,default=DATA)
    args=ap.parse_args()
    args.data.mkdir(parents=True,exist_ok=True)
    lock=(args.data/'instance.lock').open('a+b')
    if os.name=='nt':
        import msvcrt
        lock.seek(0)
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            if args.headless:raise
            from tkinter import messagebox
            messagebox.showinfo('ProjectBrain','已经运行，请在任务栏打开 ProjectBrain 窗口。\nAlready running. Open ProjectBrain from the taskbar.')
            return
    control=Controller(args.data)
    server=Server(control)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        if args.headless:
            if sys.stdout:print(server.url,flush=True)
            control.shutdown.wait()
        else:desktop(control,server)
    finally:
        control.stop.set()
        control.shutdown.set()
        control.chat.stop(True)
        if control.worker:control.worker.join(timeout=15)
        control.changes.close()
        server.shutdown()
        server.server_close()
        lock.close()
if __name__=='__main__':
    multiprocessing.freeze_support()
    main()
