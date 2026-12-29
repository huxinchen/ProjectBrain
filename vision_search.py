"""On-device CLIP, content search and optional OCR. Never serve raw file paths."""
import base64, io, re, threading, warnings
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps,ImageFilter
from semantic import MODEL_DIR,scores

LOCK=threading.RLock()
SUPPORTED={'.jpg','.jpeg','.png','.gif','.bmp','.webp','.tif','.tiff'}
MODELS=['vision_model_quantized.onnx','text_model_quantized.onnx','clip-tokenizer.json']
AVAILABLE=all((MODEL_DIR/m).exists() for m in MODELS)
OCR=all((MODEL_DIR/f'ch_PP-OCRv4_{s}_infer.onnx').exists() for s in ('det','rec'))
def ok(r):
    return r['kind']=='image' and Path(r['name']).suffix.lower() in SUPPORTED and 0<r['size']<=40*1024**2

def opened(src):
    with Image.open(src,formats=('PNG','JPEG','WEBP','BMP','TIFF','GIF')) as im:
        if im.width*im.height>48000000:raise ValueError
        im.draft('RGB',(1200,1200))
        im.thumbnail((1440,1440))
        im=ImageOps.exif_transpose(im)
        if 'A' in im.getbands() or 'transparency' in im.info:
            bg=Image.new('RGB',im.size,'white')
            im=im.convert('RGBA')
            bg.paste(im,mask=im.getchannel('A'))
            return bg
        return im.convert('RGB')

def jpeg(im,n=300):
    tile=im.copy()
    tile.thumbnail((n,n))
    buf=io.BytesIO()
    tile.save(buf,format='JPEG',quality=85)
    return buf.getvalue()

@lru_cache(maxsize=4)
def session(name):
    import onnxruntime as ort
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=3
    opts.inter_op_num_threads=1
    opts.add_session_config_entry('session.intra_op.allow_spinning','0')
    opts.log_severity_level=3
    return ort.InferenceSession(str(MODEL_DIR/name),opts,providers=['CPUExecutionProvider'])

def norm(v):
    v=np.asarray(v,dtype='f')
    return (v/max(np.linalg.norm(v),1e-8)).tobytes()

def encode(im):
    with LOCK:
        tile=ImageOps.pad(im,(224,224),Image.Resampling.BICUBIC,color='white')
        a=np.asarray(tile,dtype='f')/255
        a=(a-np.float32([.48145466,.4578275,.40821073]))/np.float32([.26862954,.26130258,.27577711])
        v=session(MODELS[0]).run(None,{'pixel_values':a.transpose(2,0,1)[None]})[0][0]
        return norm(v)

@lru_cache(maxsize=1)
def tokenizer():
    from tokenizers import Tokenizer
    tok=Tokenizer.from_file(str(MODEL_DIR/MODELS[2]))
    tok.enable_truncation(max_length=77)
    return tok

# Chinese terms are mapped locally to the English CLIP vocabulary. Unknown terms
# still search OCR and filenames without claiming general Chinese CLIP support.
VISUAL=[
 ('白色|白底','white'),('黑色','black'),('红色|红鞋','red'),('蓝色|蓝鞋','blue'),('绿色','green'),('黄色','yellow'),('橙色','orange'),('紫色','purple'),('粉色','pink'),
 ('鞋','sneakers'),('耳机','headphones'),('背包|书包|双肩包','backpack'),('手机壳|保护套','phone case'),('羽毛球','badminton'),('运动员|运动照','athlete'),('衣服|衬衣|衬衫','shirt'),
 ('检测框|标注框','bounding boxes'),('人物|站着的人|一个人','person'),('风景|山水','landscape'),('海边|海滩','beach'),('天空','sky'),('森林','forest'),('夜景','night'),
 ('猫','cat'),('狗|犬','dog'),('小孩|孩子','child'),('女孩|女人','woman'),('男孩|男人','man'),('羽毛球拍','racket'),('产品|商品','product'),
 ('二维码','QR code'),('条形码|条码','barcode'),('包装','packaging'),('快递','parcel'),('仓库','warehouse'),('机器|机械','machine'),
 ('汽车|轿车','car'),('飞机','airplane'),('自行车','bicycle'),('电脑','computer'),('键盘','keyboard'),('杯子|水杯','cup'),('桌子','desk'),('花朵','flower'),
 ('文档|文件扫描','document'),('截图|界面|网页|软件','screenshot user interface'),('仪表盘|看板','dashboard'),('表格','spreadsheet'),('回单|收据|发票','receipt invoice'),('代码','source code')]
def translate(q):
    words=[english for pattern,english in VISUAL if re.search(pattern,q)]
    words+=re.findall('[a-zA-Z][a-zA-Z0-9-]*',q)
    return ' '.join(words)[:210]

def image_query(q):
    prompt=translate(q)
    if not prompt:return None
    with LOCK:
        ids=tokenizer().encode('a photo of '+prompt).ids
        v=session(MODELS[1]).run(None,{'input_ids':np.asarray([ids],np.int64)})[0][0]
        return norm(v)

def unload():
    with LOCK:
        tokenizer.cache_clear()
        session.cache_clear()

def ocr(im):
    # PP-OCRv4 DB + CTC. The recognition dictionary is bundled in the model.
    with LOCK:
        det=session('ch_PP-OCRv4_det_infer.onnx')
        rec=session('ch_PP-OCRv4_rec_infer.onnx')
        chars=['']+rec.get_modelmeta().custom_metadata_map['character'].splitlines()+[' ']
        scale=min(896/max(im.size),1.5)
        w,h=[max(32,round(v*scale/32)*32) for v in im.size]
        a=np.asarray(im.resize((w,h)),dtype='f')[:,:,::-1]/255
        a=(a-np.float32([.485,.456,.406]))/np.float32([.229,.224,.225])
        p=det.run(None,{'x':a.transpose(2,0,1)[None]})[0][0,0]
        mask=np.asarray(Image.fromarray((p>.32).astype('uint8')).filter(ImageFilter.MaxFilter(5)))
        def runs(arr):return np.flatnonzero(np.diff(np.r_[False,arr,False])).reshape(-1,2)
        parts=[]
        blocks=[(int(x),int(y),int(xx),int(yy)) for y,yy in runs(mask.any(axis=1)) if yy-y>3
                 for x,xx in runs(mask[y:yy].any(axis=0)) if xx-x>=5]
        for x,y,xx,yy in blocks[:32]:
            if p[y:yy,x:xx].max()<.68:continue
            pad=max(2,int((yy-y)*.38))
            region=max(0,x-pad),max(0,y-pad),min(w,xx+pad),min(h,yy+pad)
            tile=im.crop(tuple(round(v*s) for v,s in zip(region,[im.width/w,im.height/h]*2)))
            if not tile.height or not tile.width:continue
            width=max(12,min(960,round(tile.width*48/tile.height)))
            buf=np.zeros((48,max(width,320),3),dtype='f')
            buf[:,:width,:]=np.asarray(tile.resize((width,48)),dtype='f')[:,:,::-1]/127.5-1
            logits=rec.run(None,{'x':buf.transpose(2,0,1)[None]})[0][0]
            ids=np.argmax(logits,axis=1)
            keep=(ids!=0)&(ids!=np.r_[-1,ids[:-1]])
            if keep.any() and (keep.sum()>1 or np.mean(logits.max(axis=1)[keep])>.97) and np.mean(logits.max(axis=1)[keep])>.72:
                parts.append(''.join(chars[k] for k in ids[keep]).strip())
        return ' '.join(parts)[:1600]

def analyze(path):
    im=opened(path)
    vec=encode(im)
    try:words=ocr(im) if OCR else ''
    except Exception:words=''
    return vec,words
