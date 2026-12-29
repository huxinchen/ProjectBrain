"""In-process bilingual retrieval. No network client, no generated answers."""
from pathlib import Path
import re
import os
import threading
import math
import functools
import numpy as np
from projects import topics
os.environ["TOKENIZERS_PARALLELISM"]="false"
MODEL_DIR=Path(__file__).resolve().parent/'models'
WORDS=re.compile(r'[a-z0-9][a-z0-9+#]*|[\u3400-\u9fff]+')
STOP=set("你 我 想 请 的 能 和 了 找 图 在 有 是 this or to and file for a an project help find my we need is with on by it the of show me my code".split())

def keywords(q):
    q=re.sub(r'帮我|帮忙|找一下|找一找|搜索|找出|想找|查找|之前|以前|做过的|有什么|有没有|关于|相关的|的项目|的文件|哪些|客户需要|需要一个|我想|能够|可以|实现|给我|开发一个',' ',q.casefold())
    terms=[]
    for x in WORDS.findall(q):
        if x in STOP:continue
        if x[0]>='\u3400' and len(x)>2:
            terms.extend(x[j:j+2] for j in range(len(x)-1))
        else:terms.append(x)
    return list(dict.fromkeys(terms))[:32]

class Embedder:
    def __init__(self,folder=MODEL_DIR):
        self.folder=folder
        self.lock=threading.Lock()
        self.session=None
        self.failed=not all((folder/s).is_file() for s in ('tokenizer.json','model_quantized.onnx'))
    def _load(self):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        opts=ort.SessionOptions()
        opts.intra_op_num_threads=3
        opts.inter_op_num_threads=1
        opts.add_session_config_entry('session.intra_op.allow_spinning','0')
        opts.log_severity_level=3
        tok=Tokenizer.from_file(str(self.folder/'tokenizer.json'))
        tok.enable_truncation(max_length=160)
        tok.enable_padding(pad_id=1,pad_token='<pad>')
        self.tok=tok
        self.session=ort.InferenceSession(str(self.folder/'model_quantized.onnx'),opts,providers=['CPUExecutionProvider'])
    def encode(self,texts,query=False):
        if self.failed:return [None]*len(texts)
        try:
            with self.lock:
                if self.session is None:self._load()
                parts=self.tok.encode_batch([('query: ' if query else 'passage: ')+s[:1200] for s in texts])
                ids=np.asarray([x.ids for x in parts],np.int64)
                mask=np.asarray([x.attention_mask for x in parts],np.int64)
                logits=self.session.run(None,{'input_ids':ids,'attention_mask':mask,'token_type_ids':np.zeros_like(ids)})[0]
                weights=mask[...,None].astype('f')
                vec=(logits*weights).sum(axis=1)/np.maximum(1,weights.sum(axis=1))
                vec/=np.maximum(1e-8,np.linalg.norm(vec,axis=1,keepdims=True))
                if not np.isfinite(vec).all():raise ArithmeticError
                return [v.tobytes() for v in vec]
        except Exception:
            self.failed=True
            return [None]*len(texts)

def scores(vec,pairs):
    if not vec:return {}
    keys,embs=[],[]
    for k,blob in pairs:
        if blob and len(blob)==len(vec):
            keys.append(k)
            embs.append(np.frombuffer(blob,dtype='f'))
    if not keys:return {}
    return dict(zip(keys,map(float,np.einsum('ij,j->i',np.stack(embs),np.frombuffer(vec,dtype='f')))))

def rank_projects(projects,sim,q,brief=False):
    tokens=keywords(q)
    focus=topics(q)
    cutoff=max(.855,max((sim.get('p'+p['id'],0) for p in projects),default=0)-.025)
    out=[]
    for p in projects:
        name=(p['title']+' '+p.get('alias','')+' '+p.get('enTitle','')+' '+p['package']+' '+p['path'].split(os.sep)[-1]).casefold()
        stack=' '.join(p['tech']).casefold()
        doc=(name+' '+p['desc']+' '+p.get('enDesc','')+' '+stack+' '+p['git']['remote']).casefold()
        shared=[k for k in focus if k in p['topics']]
        words=[t for t in tokens if t in doc]
        exact=q.casefold() in name
        cosine=sim.get('p'+p['id'],0)
        near=max(0,cosine-.82)
        score=(3 if exact else 0)+(1 if q.casefold() in doc else 0)+near*5
        score+=len(shared)*.55+len(words)/max(1,len(tokens))+.45*sum(t in stack for t in words)
        if not (shared or words or q.casefold() in doc or cosine>=cutoff):continue
        if brief and focus and not shared and not exact:continue
        if brief and len(focus)>1 and set(shared)<=set(('audit','report','site','local')) and not exact and cosine<cutoff:continue
        out.append((score,dict(id=p['id'],hit=shared,words=words[:6],missing=[k for k in focus if k not in shared],semantic=cosine>=cutoff)))
    out.sort(key=lambda pair:pair[0],reverse=True)
    if brief and out:out=[x for x in out if x[0]>=out[0][0]*.33][:4]
    return [entry for _,entry in out]

def file_rank(row,q,tokens,cosine):
    name=row['name'].casefold()
    path=row['path'].casefold()
    body=row['txt'].casefold()
    exact=q in name
    inside=q in body
    path_hit=q in path
    terms=[k for k in tokens if k in name or k in body]
    hits=len(terms)/max(1,len(tokens))
    if not (exact or inside or path_hit or hits>=.30 or cosine>=.785):return None
    score=(4 if exact else 0)+(1.25 if inside else 0)+(.35 if path_hit else 0)+hits+max(0,cosine-.70)*7
    score+=sum(k in name for k in terms)/max(1,len(tokens))
    if name==q or os.path.splitext(name)[0]==q:score+=3
    reason='name' if exact else 'content' if inside else 'path' if path_hit else 'semantic' if cosine>=.785 else 'terms'
    pos=body.find(q)
    if pos<0 and terms:pos=next((body.find(k) for k in terms if k in body),0)
    return score,reason,max(0,pos-25)
