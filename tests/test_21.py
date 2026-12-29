"""Regression checks using synthetic data only."""
import os,sys,tempfile,threading,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import Controller
from library import Library,Problem
from semantic import Embedder,requested_text
from local_tools import Filing,DEST,ChangeWatch
import time
from chat import audit_answer

class Relevance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.db=Library(cls.tmp.name,Embedder(),True)
        cls.db.scan([],lambda _:None,threading.Event())
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_brief_filters(self):
        for q in ('做个 CRM，能跟踪销售进度和客户回访','基于 STM32 设计一块电路板并编写固件','开发支持微信支付、会员积分的外卖点餐小程序',
                  '停车场系统识别汽车车牌，计算停车费用，导出 Excel','只要微信支付和会员积分，不需要商品图片核对与Excel导出',
                  '用无人机拍摄的农田图片识别水稻病虫害，导出 Excel 报告','不要商品图片和 Excel','speech recognition with Excel exports'):
            with self.subTest(q=q):
                r=self.db.query(q,brief=True)
                self.assertFalse(r['matches'])
                self.assertFalse(r['files'])
        r=self.db.query('不要在线支付，只做商品图片颜色型号检测',brief=True)
        self.assertTrue(r['matches'])
        self.assertNotIn('payment',r['matches'][0]['missing'])
    def test_facts(self):
        k=next(p['id'] for p in self.db.info['projects'] if p['title']=='图核')
        result,sources=audit_answer(self.db,'仅按交付检查结果，这个项目还缺哪些材料？',k)
        self.assertIn('演示视频、截图、许可文件',result)
        self.assertNotIn('测试文件',result)
        self.assertEqual(sources[0]['id'],k)
        self.assertIn('video',audit_answer(self.db,'Which delivery materials are missing?',k,True)[0])
        self.assertIsNone(audit_answer(self.db,'图核有缺图功能吗？',k))
    def test_visual_gate(self):
        for q in ['自行车','白色汽车']:
            self.assertFalse(self.db.images(q))
            self.assertTrue(self.db.images(q,expand=True))
        self.assertEqual(self.db.images('红色的鞋子')[0]['name'],'IMG_1704.png')
        self.assertEqual([r['name'] for r in self.db.images('iPhone 15')],['IMG_1701.png'])
    def test_mode_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp)/'index'
            work=Path(tmp)/'test'
            work.mkdir()
            Library(home,Embedder()).scan([str(work)],lambda _:None,threading.Event())
            a=Controller(home)
            a.api('runtime',{'mode':'cpu'})
            a.api('prefs',{'en':True})
            self.assertEqual(Controller(home).api('state',{})['runtime'],'cpu')
            with self.assertRaises(Problem):a.api('runtime',{'mode':'unknown'})
    def test_plain_directories_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp)/'index'
            roots=[Path(tmp)/name for name in ['docs_1','docs_12','empty']]
            for root in roots:root.mkdir()
            (roots[0]/'nested').mkdir()
            (roots[0]/'nested'/'note.md').write_text('ID-99989',encoding='utf8')
            (roots[1]/'ticket.txt').write_text('ID-99989',encoding='utf8')
            paths=list(map(str,roots))
            lib=Library(home,Embedder(folder=home))
            lib.scan(paths,lambda _:None,threading.Event())
            self.assertEqual(lib.info['embeddings'],0)
            before=lib.info['updated']
            self.assertEqual([r['total'] for r in lib.folder_stats()],[1,1,0])
            self.assertEqual(lib.query('ID-99989',root=paths[0])['files'][0]['name'],'note.md')
            self.assertEqual(lib.query(root=paths[2])['total'],0)
            with self.assertRaises(Problem):lib.query(root=str(Path(tmp)))
            lib.model=self.db.model
            self.assertTrue(lib.missing_vectors())
            stop=threading.Event()
            stop.set()
            from library import Stop
            with self.assertRaises(Stop):lib.repair_vectors(lambda _:None,stop)
            self.assertEqual(lib.info['embeddings'],0)
            lib.repair_vectors(lambda _:None,threading.Event())
            reopened=Library(home,self.db.model)
            self.assertFalse(reopened.missing_vectors())
            self.assertEqual(reopened.info['embeddings'],2)
            self.assertEqual(reopened.info['updated'],before)
            self.assertEqual(reopened.info['roots'],paths)

@unittest.skipUnless(os.name=='nt','Windows no-overwrite rename semantics')
class FilingTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.index=Path(self.tmp.name)/'data'
        self.root=Path(self.tmp.name)/'inbox'
        self.root.mkdir()
        self.file=self.root/'file.txt'
        self.file.write_text('物流回单',encoding='utf-8')
        self.db=Library(self.index,Embedder(folder=self.index))
        self.engine=Filing(self.index)
        self.scan()
    def scan(self):
        self.db.scan([str(self.root)],lambda _:None,threading.Event())
    def move(self,p):
        return self.engine.apply(self.db,p['token'],[r['id'] for r in p['items']])
    def test_preview_restart_undo(self):
        p=self.engine.preview(self.db,0)
        self.assertTrue(self.file.is_file())
        self.assertFalse((self.root/DEST).exists())
        self.assertIn('单据',p['items'][0]['to'])
        self.assertEqual(self.move(p)['done'],1)
        self.assertFalse(self.file.exists())
        self.scan()
        engine=Filing(self.index)
        plan=engine.preview(self.db,0)
        self.assertFalse(plan['items'])
        self.assertEqual(engine.undo(self.db,plan['undo']['token'])['done'],1)
        self.assertEqual(self.file.read_text(encoding='utf-8'),'物流回单')
        with self.assertRaises(Problem):engine.undo(self.db,plan['undo']['token'])
    def test_opt_in_notifications(self):
        monitor=ChangeWatch()
        self.addCleanup(monitor.close)
        monitor.arm([str(self.root)],self.index)
        self.assertEqual(len(monitor.handles),1)
        monitor.since-=35
        self.assertFalse(monitor.changed())
        self.file.write_text('new content')
        for _ in range(30):
            if monitor.changed():break
            time.sleep(.02)
        self.assertTrue(monitor.pending)
        monitor.close()
        self.assertFalse(monitor.changed())
    def test_cross_folder_and_project(self):
        with self.assertRaises(Problem):self.engine.preview(self.db,-1)
        plan=self.engine.preview(self.db,0)
        with self.assertRaises(Problem):self.engine.apply(self.db,plan['token'],['../fake.txt'])
        (self.root/'app.py').write_text('pass')
        with self.assertRaises(Problem):self.move(plan)
        self.assertTrue(self.file.exists())
        self.assertTrue(self.engine.preview(self.db,0)['blocked'])
    def test_changes_conflicts(self):
        plan=self.engine.preview(self.db,0)
        self.file.write_text('new contents')
        self.assertEqual(self.move(plan)['done'],0)
        self.scan()
        plan=self.engine.preview(self.db,0)
        dest=self.root/plan['items'][0]['to']/self.file.name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_text('other data')
        self.assertEqual(self.move(plan)['done'],0)
        self.assertEqual(dest.read_text(),'other data')
        self.assertEqual(self.file.read_text(),'new contents')
    def test_undo_refuses_overwrites(self):
        plan=self.engine.preview(self.db,0)
        self.move(plan)
        dst=self.root/plan['items'][0]['to']/self.file.name
        self.file.write_text('replacement')
        self.assertEqual(self.engine.undo(self.db,plan['token'])['skipped'],1)
        self.assertEqual(self.file.read_text(),'replacement')
        self.file.rename(self.root/'different.txt')
        dst.write_text('edited after filing')
        self.assertEqual(self.engine.undo(self.db,plan['token'])['skipped'],1)
        self.assertFalse(self.file.exists())
        self.assertEqual(dst.read_text(),'edited after filing')
if __name__=='__main__':unittest.main(verbosity=2)
