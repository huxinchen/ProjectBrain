"""In-process bilingual retrieval. No network client, no generated answers."""
from pathlib import Path
import re
import os
import threading
import math
import functools
import datetime as dt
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
    def unload(self):
        with self.lock:
            self.session=None
            self.tok=None
    def retry(self):
        with self.lock:
            self.session=None
            self.tok=None
            self.failed=not all((self.folder/s).is_file() for s in ('tokenizer.json','model_quantized.onnx'))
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

def parse_question(q):
    """Separate exact IDs and actual date predicates from natural-language ranking."""
    now=dt.datetime.now()
    month=re.search(r'(?:(20\d{2})年|([今去])年)?(1[0-2]|0?[1-9])月|本月|这个月|上个月|上月',q)
    year=re.search(r'(20\d{2})年|今年|去年',q)
    recent=re.search(r'(?:最近|过去|近)\s*(\d{1,3}|一|两|三|七)?\s*(天|周|个月)|今天|昨天|上周|本周|上星期|last month|this month|last week|this week|yesterday|today',q,re.I)
    window=None
    def midnight(d):return d.replace(hour=0,minute=0,second=0,microsecond=0)
    if month or recent and recent[0].lower() in ('last month','this month'):
        token=month or recent
        first=midnight(now.replace(day=1))
        if token[0].lower() in ('上月','上个月','last month'):first=(first-dt.timedelta(days=1)).replace(day=1)
        elif month and month[3]:first=first.replace(year=int(month[1] or (now.year-int(month[2]=='去'))),month=int(month[3]))
        end=(first+dt.timedelta(days=32)).replace(day=1)
    elif recent:
        token=recent
        first=midnight(now);end=first+dt.timedelta(days=1)
        if token[0].lower() in ('昨天','yesterday'):first,end=first-dt.timedelta(days=1),first
        elif token[0].lower() in ('上周','本周','上星期','last week','this week'):
            first-=dt.timedelta(days=first.weekday()+7*int(token[0].lower() not in ('本周','this week')))
            end=first+dt.timedelta(days=7)
        elif token[2]:
            value=token[1] or '1'
            days=(int(value) if value.isdigit() else {'一':1,'两':2,'三':3,'七':7}[value])*{'天':1,'周':7,'个月':30}[token[2]]
            first=end-dt.timedelta(days=max(1,days))
    elif year:
        token=year
        first=dt.datetime(int(year[1] or now.year-int(year[0]=='去年')),1,1)
        end=first.replace(year=first.year+1)
    else:token=None
    if token:
        window=(first.timestamp(),end.timestamp())
        q=q.replace(token[0],'')
    if token or re.search(r'最近(?:修改|更新)|近期更新|recently modified',q,re.I):
        q=re.sub(r'最近|近期|修改|更新|做过|做的|创建|哪些|所有|文件|项目|帮我|找出|查找|的|recently modified|files?|projects?',' ',q,flags=re.I).strip()
    ident=re.fullmatch(r'["“](.+?)["”]|(?:查找|找|搜索|编号|单号)?\s*([a-zA-Z\d_./-]*\d[a-zA-Z\d_./-]*)',q)
    return ((ident[1] or ident[2]) if ident else q),window,bool(ident)

def requested_text(q):
    # A negative clause describes exclusions, not skills to be scored.
    chunks=re.split(r'[。！；;，,\n]|(?:但是|而是|但要|改为|只需|只做|\bbut\b)',q,flags=re.I)
    keep=[]
    for chunk in chunks:
        head=re.split(r'(?:不需要|无需|不要|不用|不要求|不涉及|不包括|不包含|不做|排除|不考虑|\bwithout\b|\bexcluding\b|\bno need\b|\bnot\b|\bdo not need\b)',chunk,maxsplit=1,flags=re.I)[0]
        if head.strip():keep.append(head.strip())
    return ' '.join(keep)

DOMAINS={'hardware','industrial','crm','parking','agriculture','payment','membership','food','speech'}
CORE={'sport','product','annotation','files','trade','warehouse','chat','pose','mobile'}
WEAK={'report','sheet','vision','data','audit','local','site','pdf','video'}

def rank_projects(projects,sim,q,brief=False,strict=False):
    tokens=keywords(q)
    focus=topics(q)
    cutoff=max(.855,max((sim.get('p'+p['id'],0) for p in projects),default=0)-.025)
    out=[]
    for p in projects:
        name=(p['title']+' '+p.get('alias','')+' '+p.get('enTitle','')+' '+p['package']+' '+p['path'].split(os.sep)[-1]).casefold()
        stack=' '.join(p['tech']).casefold()
        symbols=' '.join(sym[1] for m in p.get('symbols',[]) for sym in m['items'])
        doc=(name+' '+p['desc']+' '+p.get('enDesc','')+' '+stack+' '+p['git']['remote']+' '+symbols+' '+' '.join(p.get('deps',[]))).casefold()
        if strict and q.casefold() not in doc:continue
        shared=[k for k in focus if k in p['topics']]
        denied=[k for k in focus if k in p.get('negative',[])]
        words=[t for t in tokens if t in doc]
        exact=q.casefold() in name
        cosine=sim.get('p'+p['id'],0)
        near=max(0,cosine-.82)
        score=(3 if exact else 0)+(1 if q.casefold() in doc else 0)+near*5
        score+=len(shared)*.55+len(words)/max(1,len(tokens))+.45*sum(t in stack for t in words)
        if not (shared or words or q.casefold() in doc or cosine>=cutoff):continue
        if brief and denied:continue
        if brief and focus and not shared and not exact:continue
        if brief:
            if DOMAINS.intersection(focus)-set(shared):continue
            core=CORE.intersection(focus)
            if core and not core.intersection(shared) and not exact:continue
            if set(shared)<=WEAK and not exact:
                # Common file formats and output verbs alone do not establish business fit.
                strong=[w for w in words if len(w)>1 and not set(topics(w)).intersection(WEAK)]
                if not strong and (len(tokens)>3 or not shared):continue
            if not exact and len(focus)>=3 and len(shared)*2<len(focus):continue
        if brief and not focus and not words and not exact and cosine<.885:continue
        if brief and not focus and len(tokens)>2 and len(words)<2 and cosine<.88:continue
        if brief and len(focus)>1 and set(shared)<=set(('audit','report','site','local')) and not exact and cosine<cutoff:continue
        out.append((score,dict(id=p['id'],hit=shared,words=words[:6],missing=[k for k in focus if k not in shared],semantic=cosine>=cutoff,
          proof=[p['proof'][k] for k in shared if k in p.get('proof',{})][:3])))
    out.sort(key=lambda pair:pair[0],reverse=True)
    if brief and out:out=[x for x in out if x[0]>=out[0][0]*.57][:4]
    return [entry for _,entry in out]

def file_rank(row,q,tokens,cosine,strict=False):
    name=row['name'].casefold()
    path=row['path'].casefold()
    body=row['txt'].casefold()
    exact=q in name
    inside=q in body
    path_hit=q in path
    if strict and not (exact or inside or path_hit):return None
    terms=[k for k in tokens if k in name or k in body]
    hits=len(terms)/max(1,len(tokens))
    if not (exact or inside or path_hit or hits>=.38 or cosine>=.785):return None
    score=(4 if exact else 0)+(1.25 if inside else 0)+(.35 if path_hit else 0)+hits+max(0,cosine-.70)*7
    score+=sum(k in name for k in terms)/max(1,len(tokens))
    if name==q or os.path.splitext(name)[0]==q:score+=3
    reason='name' if exact else 'content' if inside else 'path' if path_hit else 'semantic' if cosine>=.785 else 'terms'
    pos=body.find(q)
    if pos<0 and terms:pos=next((body.find(k) for k in terms if k in body),0)
    return score,reason,max(0,pos-25)
