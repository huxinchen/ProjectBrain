"""Generate sample case notes. They are not copies of the projects."""
from pathlib import Path
import json,os,shutil
ROOT=Path(__file__).resolve().parent/'examples'
SAMPLES={
 'tuhe':dict(title='图核',en='Tuhe',art='box',desc='对照 Excel 商品表和供应商来图，筛出错色、错型号、缺图和重图。',summary='Check supplier photos against an Excel catalog for incorrect colors, models and missing images.',tech=['Python','ONNX','OCR'],url='https://github.com/huxinchen/tuhe',versions=['2.1.0-dev','2.0.1','2.0.0'],notes=['发货留证开发样例。按订单查看仓库面单、实物照片，检查重复和补拍。尚未发布。','本地商品图片核对。对比标准图和商品主色，人工确认后导出 Excel 报告。','离线质检实例。红色运动鞋配错了蓝色商品图，显示颜色冲突。']),
 'shuttle-review':dict(title='羽迹',en='Shuttle Review',art='shuttle',desc='逐帧回看羽毛球训练视频，定位挥拍和触球时刻，复盘动作。',summary='Review badminton videos, estimate contact timing and study each swing using body landmarks.',tech=['JavaScript','MediaPipe','Canvas'],url='https://github.com/huxinchen/shuttle-review',versions=['2.1.1','2.1.0','2.0.0'],notes=['中英文挥拍复盘，浏览器中离线处理并导出结果。','通过姿态关键点和球拍手臂的运动轨迹估计动作类型，人工修正击球时刻。','Badminton drills, side-by-side video review and practice reports.']),
 'slip-review':dict(title='单据复核',en='Slip Review',art='receipt',desc='识别回单图片和 PDF 中的单号、日期与金额，核对后导出表格。',summary='Extract IDs, dates and amounts from receipts and PDF files with OCR and export Excel.',tech=['JavaScript','OCR','WebAssembly'],url='https://github.com/huxinchen/slip-review',versions=['1.0.1','1.0.0'],notes=['中英文 Excel 导出。金额不清时留空，单据编号保留前导零。','物流回单转表格，检查重复单号，识别结果与原件并排对照。']),
 'box-inspector':dict(title='标注框检查',en='Box Inspector',art='scan',desc='检查图片标注框是否越界，预览裁剪位置，整理中英文质检报告。',summary='Flag out-of-bounds image annotations and prepare a bilingual inspection report.',tech=['Python','Pillow','PDF'],versions=['0.2.0','0.1.0'],notes=['Bounding box inspection report. The right edge exceeds a 640 px image by 16 pixels. Review before clipping.','模拟数据集。标注框坐标检查，图片裁剪后保留原始标签。']),
 'light-bank':dict(title='拾光图库',en='Light Bank',art='picture',desc='按拍摄时间整理照片，识别重复文件，为本地相册生成缩略图。',summary='Organize photographs by date, detect duplicates and build thumbnails for a local gallery.',tech=['TypeScript','Vue','SQLite'],versions=['1.3.0','1.2.0'],notes=['相册与图片整理样例，按月归档、同名照片比较。','Generate thumbnails for a gallery and group duplicate photos.']),
 'pulse-board':dict(title='站点巡检',en='Pulse Board',art='pulse',desc='汇总网页访问用时和异常状态，在看板上追踪站点变化。',summary='Track web performance metrics, response times and status changes on a dashboard.',tech=['Python','FastAPI','Vue'],versions=['1.2.1','1.1.0'],notes=['展示页面可用性统计信息和响应时间图表，生成周报。','Local dashboard for uptime metrics and website performance.'])
}
def generate(root=ROOT):
    for i,(k,d) in enumerate(SAMPLES.items()):
        folder=root/k
        folder.mkdir(parents=True,exist_ok=True)
        def put(name,doc):
            target=folder/name
            target.write_text(doc,encoding='utf-8')
            t=1798502400-i*86400
            os.utime(target,(t,t))
        put('README.md','# '+d['title']+' · '+d['en']+'\n\n'+d['desc']+'\n\n'+d['summary']+'\n\n'+' / '.join(d['tech'])+'\n\n示例资料 · Sample library')
        spec={'name':k,'description':d['summary'],'version':d['versions'][0]}
        if d.get('url'):spec['repository']=d['url']
        if 'Python' in d['tech']:
            put('pyproject.toml','[project]\n'+'\n'.join(key+' = '+json.dumps(spec[key]) for key in ('name','description','version')))
        else:put('package.json',json.dumps(spec,indent=2))
        for v,txt in zip(d['versions'],d['notes']):
            put(k+'-v'+v+'.md',txt)
        put('说明.txt', ('此文件用于演示，比对时请保留原始凭据。' if i%2==0 else 'This example is for review only. Keep a copy of the originals.'))
        if i<4:put('README.en.md','# '+d['en']+'\n\n'+d['summary']+'\n\nIllustrative project notes.')
        if i==0:
            put('catalog.py','"""Illustrative example only."""\n\ndef missing_models(expected, received):\n    return sorted(set(expected) - set(received))\n')
            put('test_catalog.py',"from catalog import missing_models\n\ndef test_one_missing():\n    assert missing_models(['S1','S2'],['S2']) == ['S1']\n")
        if i==1:
            put('replay.ts','// Demo only\nexport function frameTime(frame: number, fps: number) {\n  return frame / fps;\n}\n')
            put('replay.test.ts',"import { frameTime } from './replay';\nconsole.assert(frameTime(60, 30) === 2);\n")
        if i==2:
            put('receipt.js',"// Simple example\nexport function preserveId(value) { return String(value).trim(); }\n")
        if i in (0,2):
            import zipfile
            archive=folder/(k+'-sample.zip')
            with zipfile.ZipFile(archive,'w') as z:z.write(folder/'README.md','README.md')
            os.utime(archive,(1798502400-i*86400,)*2)
    for i,f in enumerate(sorted((ROOT.parent/'sample_media').glob('*.png'))):
        dest=root/'tuhe'/f'IMG_17{i:02d}.png'
        shutil.copyfile(f,dest)
        os.utime(dest,(1798502400,1798502400))
if __name__=='__main__':generate()
