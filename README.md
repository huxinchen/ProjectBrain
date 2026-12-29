# ProjectBrain · 项目大脑

在本机查找项目、定位文件、核对相同副本，并把一段客户需求和以前做过的项目放在一起比较。

中文快速上手见 [使用说明](使用说明.txt)。Windows 用户解压完整便携包后打开 ProjectBrain.exe 即可。程序默认打开示例库，只有添加本机目录后才会开始读取个人资料。示例库包含六组案例说明，没有附带实际客户文件。

## What you can do

* Browse local projects with technology tags, folder shortcuts, pins, sorting and English or Simplified Chinese controls.
* Search filenames, paths and extracted text. A local multilingual E5 encoder helps retrieve related projects and files.
* Inspect GitHub links, branch names, locally cached commits, semantic tags, manifest versions and version-like filenames. No online fetch, remote freshness check or working-tree status calculation.
* Review exact duplicates by size and SHA-256. Symlinks, common dependency folders, offline placeholders and well-known secret filenames are skipped. Hard links and empty files do not count as redundant copies.
* Paste a brief to find candidate work and documents. Inspect matching topics, missing signals, evidence and an editable introduction template. No email is sent. A mention in a README does not establish that a capability has been delivered.

## Scope

The application reads selected folders. It saves unencrypted text excerpts, file paths, hashes, preferences and embeddings in %LOCALAPPDATA%\ProjectBrain. Avoid confidential folders. The local server uses a random loopback port with a per-launch session. No telemetry, automatic downloads or cloud inference. GitHub links open externally on request. Close the launcher or use Quit to stop.

Rescan manually. The previous snapshot stays available until the new one is committed. Deleting an index removes its records from the app, with no guarantee of forensic erasure. Changing file content without changing its metadata can require a clean reindex. Scanning uses a single local process and should be limited to trusted inputs.

Each library supports up to 50,000 files and 1,500 detected projects. Text previews are capped at 10,000 characters from up to 16,000 files, with priority for READMEs. Maximum PDF and Office input is 24 MiB. At most six PDF pages, sheets or slides are read. Images and videos use names and paths only. Semantic indexing prioritizes 500 projects and 2,400 files. It uses up to 160 tokens per embedding. Other files remain keyword searchable. Short numeric identifiers favor literal matching. This release does not provide OCR, image similarity search, file reorganization or automated deletion.

## From source on Windows

Install Python 3.13 x64 and run PowerShell in this folder.

~~~powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe examples.py
.venv\Scripts\python.exe tools/prepare.py
.venv\Scripts\python.exe app.py
~~~

The source ZIP omits model weights. The optional preparation step downloads two pinned files and checks their SHA-256 values. To build offline with the portable package, copy its _internal/models directory to models at the source root. The app falls back to keyword and rule matching without weights.

## Verify and build

~~~powershell
.venv\Scripts\python.exe -X utf8 tests/test_app.py
npm install --no-save --no-package-lock playwright-core
node tests/browser.cjs
.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3
.\tools\build.ps1
~~~

The browser test expects a local Chrome installation. The APP environment variable can point to the packaged executable. Set CAPTURE=1 for screenshots. The build regenerates build and dist/ProjectBrain as disposable outputs. Use a fresh build directory. The checksums under dist cover both ZIPs.

## Credits and license

ProjectBrain code and UI are under the MIT License. Third-party components have their own licenses. See notices and the portable build's licenses folder.

* [Multilingual E5 Small](https://huggingface.co/intfloat/multilingual-e5-small) by the E5 authors. [Quantized ONNX conversion](https://huggingface.co/Xenova/multilingual-e5-small/tree/761b726dd34fb83930e26aab4e9ac3899aa1fa78) by Xenova. Uses query and passage prefixes, masked average pooling and L2 normalization. See notices/E5-LICENSE.txt.
* The Python runtime, Tk, ONNX Runtime, NumPy, Hugging Face Tokenizers, pypdf and defusedxml are included in the desktop package.
* Example summaries refer to [图核](https://github.com/huxinchen/tuhe), [羽迹](https://github.com/huxinchen/shuttle-review) and [单据复核](https://github.com/huxinchen/slip-review). Sample versions and file inventories are illustrative.
