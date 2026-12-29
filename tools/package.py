"""Assemble a portable build and a separate, allowlisted source bundle."""
from importlib.metadata import distribution
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED
import hashlib,shutil,sys,os

ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
out=ROOT/'release'/'win-2.1.1'
app=out/'ProjectBrain'
assert (app/'ProjectBrain.exe').is_file()
shutil.copytree(ROOT/'local-ai',app/'local-ai',dirs_exist_ok=True,ignore=shutil.ignore_patterns('custom.gguf'))
licenses=app/'licenses'
licenses.mkdir(exist_ok=True)
for p in Path('notices').glob('*.txt'):shutil.copy2(p,licenses/p.name)
for n,p in [('Python','LICENSE.txt'),('Tk','tcl/tk8.6/license.terms')]:
    shutil.copy2(Path(sys.base_prefix)/p,licenses/(n+'.txt'))
for n in ('pypdf','onnxruntime','numpy','pyyaml','defusedxml','pyreadline3','packaging','typing-extensions','pyinstaller','protobuf','flatbuffers',
          'tree-sitter','tree-sitter-javascript','tree-sitter-typescript','dulwich','pillow','urllib3'):
    d=distribution(n)
    for p in d.files:
        if p.name.lower().startswith(('license','copying','thirdpartynotices')) and ('.dist-info' in str(p) or 'onnxruntime/' in str(p)):
            shutil.copy2(p.locate(),licenses/f'{n}-{d.version}-{p.name}.txt')
docs=['README.md','使用说明.txt','LICENSE']
for f in docs:shutil.copy2(f,app/f)
code=['app.py','semantic.py','library.py','extract.py','projects.py','examples.py','requirements.txt','.gitignore',
      'chat.py','insights.py','vision_search.py','local_tools.py','tests/test_v2.py','tests/test_21.py',
      'tests/browser.cjs','tests/test_app.py','tools/build.ps1','tools/prepare.py','tools/package.py','tools/icon.cjs']
src=[Path(f) for f in docs+code]
src+=list(Path('static').glob('*'))+list(Path('notices').glob('*.txt'))+list(Path('sample_media').glob('*.png'))
with open('app.py',encoding='utf-8') as f:
    version=next(x for x in f.read().splitlines() if x.startswith("VERSION=")).split("'")[1]
def archive(flavor,paths,base):
    target=out/f'ProjectBrain-{version}-{flavor}.zip'
    with ZipFile(target,'w',compression=ZIP_DEFLATED,compresslevel=2) as z:
        for p in sorted(paths):
            if not p.is_file():continue
            rel=p.resolve().relative_to(base)
            if p.name.endswith(('.db','.sqlite','.log')) or p.name in ('preferences.json','filing-history.json','custom.gguf'):raise ValueError(p)
            z.write(p,'ProjectBrain/'+rel.as_posix(),compress_type=ZIP_STORED if p.suffix=='.gguf' else ZIP_DEFLATED)
    with ZipFile(target) as z:
        assert z.testzip() is None
    with open(target,'rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    print(target.name,target.stat().st_size,digest)
    return digest+'  '+target.name+'\n'
checks=archive('Windows-x64',app.rglob('*'),app)+archive('Source',src,ROOT)
(out/'SHA256SUMS.txt').write_text(checks,encoding='utf-8')
