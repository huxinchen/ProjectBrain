"""Bounded, read-only document extraction. Never import or execute scanned projects."""
import re
import os
import stat
import io
import logging
import zipfile
from pathlib import Path
from defusedxml.ElementTree import fromstring

CODE = set("py pyw ipynb pyx pyi js mjs cjs jsx ts tsx css scss less vue svelte html htm java kt kts scala cs csproj sln fs vb go rs c cc cpp cxx h hh hpp swift m mm dart php rb sql sh ps1 cmd bat lua r jl pl zig tex".split())
TEXT = set("md txt rst markdown org csv tsv json jsonl yaml yml toml ini xml log cfg properties srt vtt".split())
OFFICE = {'pdf','docx','xlsx','pptx'}
PIC = set('jpg jpeg png bmp tif tiff webp heic gif avif svg raw'.split())
MEDIA = set('mp4 webm mkv mov flv avi m4v rmvb mp3 wav m4a ogg flac'.split())
PACK = set('zip rar gz tgz tar 7z xz bz2 exe msi dmg apk whl'.split())
SKIP = set(('.git .svn .hg .idea .vs .vscode node_modules venv .venv site-packages __pycache__ .cache .ssh .aws .gnupg .gradle .nuget '
            '.tox .pytest_cache .mypy_cache .next .turbo .angular .rustup .cargo .conda .kube .work .codex .codex-work .history .pnpm-store '
            'target $recycle.bin vendor __macosx $windows.~bt windowsapps appdata').split()) | {'system volume information'}
SECRET = re.compile(r'^(\.env($|[.-])|\.netrc|\.npmrc|\.pypirc|\.git-credentials|id_rsa|id_ed25519|\.htpasswd|~\$|\.DS_Store|desktop\.ini|thumbs\.db)|(?:^|[_\-.])(passwd|passwords?|credentials?|secrets?|private[-_]?key|tokens?)(?:\.|$)|\.(?:pem|key|pfx|p12|kdbx|jks|keystore)$', re.I)
SKIP.update({'_internal','_tcl_data','_tk_data','__pypackages__'})
OMIT = {'package-lock.json','pnpm-lock.yaml','poetry.lock','yarn.lock','cargo.lock','composer.lock','uv.lock','pdm.lock','go.sum'}
LIMIT = 300000
SKIP.update({'local-ai','.tox','.gitlab-runner'})
logging.getLogger('pypdf').setLevel(logging.ERROR)

def excluded(name):
    return (name.casefold() in SKIP or SECRET.search(name) or
            name.casefold().endswith(('.min.js','.min.css','.map','.pyc','.pyo','.tmp','.partial')))
def special(st):
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, 'st_file_attributes', 0) & (0x400|0x1000|0x40000|0x400000))
def clean(s):
    return re.sub(r'\s+', ' ', s.replace('\x00',' ')).strip()
def kind_of(p):
    ext = p.suffix[1:].lower()
    if ext in CODE or p.name.lower() in ('dockerfile','makefile','gemfile','cargo.toml','go.mod'):return 'code'
    if ext in TEXT | OFFICE | {'doc','xlsx','xls','ppt','epub','odt'} or p.name.lower() in ('readme','license'):return 'doc'
    if ext in PIC:return 'image'
    if ext in MEDIA:return 'media'
    if ext in PACK:return 'package'
    return 'other'
def read_plain(path,limit=56000):
    with path.open('rb') as f:
        b = f.read(limit)
    if b.startswith((b'\xff\xfe',b'\xfe\xff')):return b.decode('utf-16','replace')
    if b'\x00' in b[:256]: return ''
    for codec in ('utf-8-sig','gb18030'):
        try:return b.decode(codec)
        except UnicodeDecodeError:pass
    return b.decode('utf-8','replace')

def ooxml(p,ext):
    # Only parse the cell/paragraph text, without macros, formulas or links.
    with zipfile.ZipFile(p) as z:
        def part(name):
            info = z.getinfo(name)
            if info.file_size > 4_500_000:raise ValueError('large XML')
            return fromstring(z.read(info))
        if ext=='docx':names=['word/document.xml']
        else:
            pat = r'ppt/slides/slide\d+\.xml' if ext=='pptx' else r'xl/worksheets/sheet\d+\.xml'
            names = sorted((n for n in z.namelist() if re.fullmatch(pat,n)),key=lambda s:int(re.search(r'\d+',s)[0]))[:32]
        strings=[]
        if ext=='xlsx' and 'xl/sharedStrings.xml' in z.namelist():
            for item in part('xl/sharedStrings.xml'):
                strings.append(''.join(item.itertext()))
        lines=[]
        for n in names:
            doc=part(n)
            if ext=='xlsx':
                for c in doc.iter():
                    if not c.tag.endswith('}c'):continue
                    v=c.find('{*}v')
                    x=v.text if v is not None and v.text else ''
                    if c.get('t')=='s':
                        if x.isdigit() and int(x)<len(strings):lines.append(strings[int(x)])
                    elif c.get('t')=='inlineStr':lines.extend(c.itertext())
                    else:lines.append(x)
            else:
                lines.extend(t.text for t in doc.iter() if t.tag.endswith('}t') and t.text)
            if sum(map(len,lines))>LIMIT:break
        return ' '.join(lines)

def extract(p, size, kind):
    if kind not in ('doc','code') or not size or p.name.lower() in OMIT:return '', ''
    ext=p.suffix[1:].lower()
    try:
        if ext in OFFICE:
            if size>24*1024**2:return '', 'large'
            if ext=='pdf':
                from pypdf import PdfReader
                reader=PdfReader(str(p),strict=False)
                if reader.is_encrypted:return '', 'locked'
                text=''
                for i, page in enumerate(reader.pages):
                    if i>=80 or len(text)>=LIMIT:break
                    text+=(page.extract_text() or '')+'\n'
            else:text=ooxml(p,ext)
        elif ext in CODE | TEXT or p.name.lower() in ('readme','license','makefile','dockerfile','go.mod','gemfile'):
            text=read_plain(p,1100000)
        else:return '', 'metadata'
        # Redact common inline assignments. This is not general PII detection.
        text=re.sub(r'(?i)((?:password|secret|api[_-]?key|access[_-]?token)["\x27]?\s*[:=]\s*)\S+',r'\1[…]',text)
        text=re.sub(r'(?i)(https?://)[^/\s]+@',r'\1',text)
        text='\n'.join(clean(s) for s in text.splitlines() if s.strip())
        return text[:LIMIT], ('partial' if len(text)>LIMIT else '') if text else 'empty'
    except Exception:
        return '', 'unreadable'

def same_file(row):
    p=Path(row['path'])
    try:
        st=p.lstat()
        return (stat.S_ISREG(st.st_mode) and not special(st) and
                file_stamp(st)==row['stamp'] and p.resolve()==p)
    except (OSError,RuntimeError):return False

def file_stamp(st):
    return f'{st.st_size}:{st.st_mtime_ns}:{st.st_ctime_ns}:{st.st_dev}:{st.st_ino}'
