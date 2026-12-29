import sys,os,tempfile,threading,unittest,subprocess,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from library import Library
from semantic import Embedder
from PIL import Image
class VersionTwo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.model=Embedder()
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.dir=self.base/'资料'
        self.dir.mkdir()
        self.db=Library(self.base/'local',self.model)
    def put(self,p,v):
        p=self.dir/p
        p.parent.mkdir(exist_ok=True,parents=True)
        p.write_text(v,encoding='utf8')
        return p
    def scan(self):self.db.scan([str(self.dir)],lambda x:None,threading.Event())
    def test_id_and_tail(self):
        self.put('检查记录.txt','CASE-74285 '+'旧数据。'*3600+' CASE-88913')
        self.scan()
        self.assertEqual(self.db.query('CASE-91118')['total'],0)
        self.assertEqual(self.db.query('CASE-88913')['total'],1)
        self.assertEqual(self.db.query('88913')['total'],1)
    def test_negative(self):
        self.put('原型/index.html','<p>preview</p>')
        self.put('原型/README.md','尚未支持 OCR 识别发票金额和导出 Excel。')
        self.put('项目/app.py','def parse_receipt(): pass')
        self.put('项目/README.md','识别回单和发票金额，OCR 核对后导出 Excel。')
        self.scan()
        result=self.db.query('OCR识别发票金额和导出Excel',brief=True)
        self.assertEqual([r['id'] for r in result['matches']],[next(p['id'] for p in self.db.info['projects'] if p['title']=='项目')])
        p=next(p for p in self.db.info['projects'] if p['title']=='原型')
        self.assertIn('ocr',p['negative'])
        self.assertNotIn('sheet',p['topics'])
        self.assertFalse(self.db.query('生成一个客户回访管理系统',brief=True)['matches'])
    def test_groups_calendar(self):
        self.put('.git/HEAD','ref: refs/heads/main')
        self.put('甲组/main.py','def do_a(): return 1')
        self.put('乙组/index.html','demo')
        self.put('客户案例/README.md','回单证据')
        self.put('客户案例/演示说明.txt','receipt evidence')
        self.put('资料/原稿_最终版.zip','same')
        self.put('资料/原稿_最终版2.zip','change')
        f=self.put('历史记录.txt','体能训练记录')
        os.utime(f,(1718120000,1718120000))
        self.scan()
        self.assertTrue({'甲组','乙组','客户案例'} <= {p['title'] for p in self.db.info['projects']})
        self.assertTrue(self.db.info['groups'])
        self.assertEqual(self.db.query('2024年6月的文件')['total'],1)
        self.assertEqual(self.db.query('2024年5月的体能训练记录')['total'],0)
        self.assertTrue(self.db.query('最近更新的项目')['matches'])
        self.assertFalse(self.db.query('2024年6月的文件',brief=True)['matches'])
    def test_text_diff_and_modified_source(self):
        self.put('方案_最终版.txt','小批量核对\n支持 Excel')
        right=self.put('方案_最终版2.txt','小批量核对\n支持 PDF')
        self.scan()
        group=self.db.info['groups'][0]
        versions={v['name']:v['fid'] for v in group['versions']}
        a,b=versions['方案_最终版.txt'],versions['方案_最终版2.txt']
        delta=self.db.compare(a,b)
        self.assertIn('+支持 PDF',delta['lines'])
        self.assertIn('-支持 Excel',delta['lines'])
        right.write_text('内容变更',encoding='utf8')
        self.assertTrue(self.db.compare(a,b)['changed'])
    def test_no_arbitrary_paths(self):
        from library import Problem
        from app import Controller
        self.put('README.md','evidence')
        self.scan()
        ctl=Controller(self.base/'local')
        with self.assertRaises(Problem):ctl.api('preview',{'id':str(self.dir/'README.md')})
        with self.assertRaises(Problem):ctl.api('images',{'data':'bad base64'})
        with self.assertRaises(Problem):ctl.api('ask',{'q':'X'*501})
    def test_analysis_and_git(self):
        def git(*args):subprocess.run(['git','-C',str(self.dir),*args],check=True,capture_output=True)
        git('init','-q')
        self.put('app.py','import sqlite3\nclass Agent: pass\ndef run(): return 1')
        self.put('src/view.ts','export function greet(name:string){return name;}')
        self.put('.gitignore','cache/\n*.log\n')
        self.put('README.md','First version')
        git('add','.')
        git('-c','user.name=Fixture','-c','user.email=test@example.org','commit','-m','demo')
        git('tag','v1.0.1')
        self.put('README.md','Updated')
        self.put('app.py','import sqlite3\nclass Agent: pass\ndef run(): return 2')
        git('add','app.py')
        self.put('tests/test_demo.py','import unittest')
        self.put('cache/ignored.txt','ignored')
        self.scan()
        p=self.db.info['projects'][0]
        self.assertTrue(p['audit']['tests'])
        self.assertTrue(p['audit']['docs'])
        self.assertFalse(p['audit']['video'])
        self.assertEqual(p['changes']['staged'],1)
        self.assertEqual(p['changes']['modified'],1)
        self.assertEqual(p['changes']['untracked'],1)
        self.assertIn('greet',str(p['symbols']))
        self.assertIn('Agent',str(p['symbols']))
        self.assertIn('v1.0.1',str(p['history']))
    def test_similarity(self):
        from vision_search import image_query
        for i,clr in enumerate(['#d81d1f','#1865eb','#d81d1f']):
            im=Image.new('RGB',(120,90),clr)
            im.save(self.dir/f'{i}.png')
        self.scan()
        self.assertEqual(self.db.info['images'],3)
        self.assertEqual(self.db.info['duplicates'],1)
        r=self.db.images(fid=self.db.query('0.png')['files'][0]['id'])
        self.assertEqual(r[0]['name'],'2.png')
        self.assertEqual(self.db.images(data=(self.dir/'1.png').read_bytes())[0]['name'],'1.png')
        self.assertEqual(len(image_query("红色的鞋子")),512*4)
if __name__=='__main__':unittest.main(verbosity=2)
