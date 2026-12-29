import unittest, sys, json, tempfile, threading, os, urllib.request, urllib.error, zipfile, sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from library import Library,Problem,Stop,safe_root
from projects import github,sort_version
from semantic import Embedder
from extract import extract
from app import Controller,Server

class Workspace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model=Embedder()
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.data=self.base/'index'
        self.root=self.base/'项目和资料'
        self.root.mkdir()
        self.db=Library(self.data,self.model)
        self.stop=threading.Event()
    def put(self,rel,text):
        f=self.root/rel
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_text(text,encoding='utf8')
        return f
    def scan(self):
        self.db.scan([str(self.root)],lambda e:None,self.stop)
    def test_module_versions_and_git(self):
        self.put("kit/.git/HEAD","ref: refs/heads/main\n")
        self.put("kit/.git/packed-refs","a"*40+" refs/heads/main\n"+"b"*40+" refs/tags/v1.2.3\n")
        self.put("kit/.git/config",'[remote "origin"]\n url = https://x:masked@github.com/demo/safe-name.git\n')
        self.put("kit/package.json",json.dumps(dict(name="foo",version="1.10.0",description="PDF processing")))
        self.put("kit/src/index.js","document")
        self.put("kit/docs/README.md","API Docs")
        self.put("kit/node_modules/a/index.js","ignored")
        self.put("kit/.env.local","TOPSECRET")
        self.put("kit/api_key.pem","hidden")
        self.put("kit/credentials.json","example")
        self.put("kit/app.py","print('hello')")
        self.put("kit-1.2.zip","test")
        self.put("kit-1.11.zip","sample")
        self.scan()
        i=self.db.info
        self.assertEqual(i['files'],6)
        self.assertEqual(len(i['projects']),1)
        p=i['projects'][0]
        self.assertEqual(p['git']['remote'],'https://github.com/demo/safe-name')
        self.assertEqual(p['git']['branch'],'main')
        self.assertEqual(p['git']['commit'],'aaaaaaaaa')
        self.assertEqual(p['git']['tags'],['1.2.3'])
        self.assertIn('JavaScript',p['tech'])
        self.assertEqual(p['version'],'1.10.0')
        self.assertEqual(i['groups'][0]['versions'][0]['v'],'1.11')
        self.assertNotIn("TOPSECRET",self.db.file.read_bytes().decode('utf8','ignore'))
        self.assertNotIn('masked',json.dumps(i))
        self.assertEqual(github('git@github.com:test/hi.git'),'https://github.com/test/hi')
        self.assertEqual(github('https://github.com.evil.invalid/kk/tt'),'')
        self.assertGreater(sort_version('2.0.0'),sort_version('2.0.0-beta1'))
    def test_search_and_reuse(self):
        f=self.put("笔记.md",'从收据提取已付金额，物流回单')
        g=self.put("notes.txt","customer invoice")
        self.scan()
        r=self.db.query('物流回单')
        self.assertEqual(r['files'][0]['name'],f.name)
        self.assertTrue(r['ai'])
        self.scan()
        self.assertEqual(self.db.info['reused'],2)
        f.write_text('new note 2026',encoding='utf-8')
        self.assertFalse(self.db.file_data(r['files'][0]['id'])['unchanged'])
        g.unlink()
        self.scan()
        self.assertEqual(self.db.info['files'],1)
        self.assertEqual(self.db.query('new note')['files'][0]['name'],f.name)
        self.assertEqual(self.db.query('20240984722')['total'],0)
        self.db.scan([],lambda _:None,self.stop)
        self.assertEqual(self.db.query()['total'],0)
    def test_hardlinks_dups_and_change(self):
        a=self.put("a.doc","abc")
        b=self.put("b.xxx","abc")
        self.put("c.txt","xyz")
        self.put("empty1","")
        self.put("empty2","")
        os.link(a,self.root/'linked.dat')
        self.scan()
        self.assertEqual(self.db.info['redundant'],3)
        self.assertEqual(len(self.db.duplicates(0)[0]['files']),2)
        self.assertEqual(a.read_bytes(),b'abc')
        b.write_bytes(b'123')
        self.scan()
        self.assertEqual(self.db.info['duplicates'],0)
    def test_cancel_and_conflict(self):
        self.put("one/test.py","done")
        self.scan()
        self.put("two.md","changed")
        self.stop.set()
        with self.assertRaises(Stop):self.scan()
        self.assertEqual(Library(self.data,self.model).query()['total'],1)
        with self.assertRaises(Problem):self.db.scan([str(self.root),str(self.root/'one')],lambda _:None,self.stop)
        with self.assertRaises(Problem):safe_root(str(self.data),self.data)
    def test_docx_xlsx_and_bad_documents(self):
        with zipfile.ZipFile(self.root/'订货.docx','w') as z:
            z.writestr('word/document.xml','<doc xmlns="word"><p><t>发票提取</t></p></doc>')
        with zipfile.ZipFile(self.root/'单据.xlsx','w') as z:
            z.writestr('xl/worksheets/sheet1.xml','<s xmlns="sheet"><c t="s"><v>0</v></c></s>')
            z.writestr('xl/sharedStrings.xml','<ss xmlns="sheet"><si><t>紫金山</t></si></ss>')
        self.put('坏文档.pdf','malformed')
        self.scan()
        self.assertEqual(self.db.query('发票提取')['files'][0]['name'],'订货.docx')
        self.assertEqual(self.db.query('紫金山')['files'][0]['name'],'单据.xlsx')
        self.assertEqual(self.db.info['warnings'],1)
    def test_offline_fallback(self):
        self.db=Library(self.data,Embedder(self.base/'unavailable'))
        self.put('tool/README.md','文档拍摄')
        self.put('tool/main.py','def hello(): pass')
        self.scan()
        self.assertEqual(self.db.info['embeddings'],0)
        self.assertEqual(self.db.query('文档拍摄')['files'][0]['name'],'README.md')
    def test_samples(self):
        lib=Library(self.data,self.model,True)
        lib.scan([],lambda x:None,self.stop)
        self.assertEqual(len(lib.info['projects']),6)
        self.assertEqual(lib.info['duplicates'],2)
        for q,n in [('运动动作复盘','羽迹'),('Excel 商品图片颜色检测','图核'),('PDF转表格 回单录入','单据复核'),('check image annotation bounding boxes','标注框检查')]:
            a=lib.query(q,brief=True)['matches']
            self.assertEqual(next(p['title'] for p in lib.info['projects'] if p['id']==a[0]['id']),n)
        self.assertFalse(lib.query('帮我设计一块STM32电路板',brief=True)['matches'])
    def test_server_session(self):
        self.put('doc.txt','123')
        self.scan()
        ctl=Controller(self.data)
        s=Server(ctl)
        th=threading.Thread(target=s.serve_forever,daemon=True)
        th.start()
        try:
            def request(origin,key):
                return urllib.request.urlopen(urllib.request.Request(s.origin+'/api/state',data=b'{}',
                   headers={'Origin':origin,'X-ProjectBrain':key,'Content-Type':'application/json'}),timeout=3)
            with self.assertRaises(urllib.error.HTTPError):request(s.origin,'invalid')
            with self.assertRaises(urllib.error.HTTPError):request('http://localhost:1',s.key)
            with request(s.origin,s.key) as r:self.assertEqual(json.load(r)['data']['info']['files'],1)
            with self.assertRaises(urllib.error.HTTPError):urllib.request.urlopen(s.origin+'/library.db')
        finally:s.shutdown();s.server_close()

if __name__=='__main__':unittest.main(verbosity=2)
