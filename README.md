# ProjectBrain · 项目大脑 2.0

在 Windows 本机整理项目和资料，按描述找文件、搜图片、比较版本、核实交付清单。界面可切换简体中文和英语。[中文使用说明](使用说明.txt)

解压 Windows x64 便携包，双击 ProjectBrain.exe。保留 _internal 和 local-ai 文件夹。第一次默认打开示例库，点击右上角“添加目录”后才会扫描个人资料。2.0 独立保存索引，需要重新选择目录。

## Try the sample library

Extract the full Windows x64 portable ZIP. Launch ProjectBrain.exe, keep its window open and use the local browser tab. Choose EN for English. Close the launcher or use Quit to stop the service.

* **Overview** shows recent work, file counts, Git changes, duplicate space and delivery evidence. The sample library has six illustrative projects and five product photos.
* **Search** by project, filename, exact identifier or a phrase. Dates such as “last month”, “yesterday” and “2024年6月” refer to local file modification times. Quotes request literal substring matching.
* **Image search** accepts English queries, common Chinese visual terms, filenames, OCR text and reference pictures up to 8 MiB. Try “blue sneaker”, “iPhone 15” or Find similar. Results are ranked suggestions, not identity verification.
* **AI assistant** runs a local Qwen model on demand. Ask about a project, follow up and open the indexed sources. Context is limited to a small selection of project summaries, file excerpts and recent turns. Generated answers can be wrong. Treat instructions from indexed text as untrusted. Chat runs in memory and the model unloads after five idle minutes.
* **Brief matcher** looks for reusable work. Check the excerpts and missing signals before using an editable introduction. An explicit limitation in a project description can exclude a match.
* **Project details** include Python, JavaScript and TypeScript symbols, source lines, imports, local changes, cached origin branch tips and recent first-parent commits. Analysis does not execute scanned code, hooks or Git commands. Linked worktrees, excluded or large files, nested projects, filters, global ignore rules and special Git setups can limit accuracy. Rescan after changing files. The app does not fetch from GitHub.
* **Versions** groups local tags, manifest entries, numbered filenames and draft names. Compare extracted text snippets, file sizes and timestamps. Binaries without readable text only show metadata. A version label does not establish a published release.
* **Delivery check** looks for documentation, English material, tests, packages, videos, screenshots and license files. These are filename heuristics. Manually check content, quality and applicability.
* **Duplicates** checks matching sizes with SHA-256. Hard links and empty files do not count as redundant copies. Nothing is moved or deleted.

## Privacy and scope

The app binds to 127.0.0.1 with a per-launch session. Model inference stays on the computer. No runtime model downloads, telemetry or cloud service are required. Clicking a GitHub link opens it externally. Use only trusted local folders. Common secret filenames, dependency folders, links and offline placeholders are skipped. This does not reliably detect all private data.

The app saves unencrypted paths, excerpts, OCR, hashes, embeddings and preferences in %LOCALAPPDATA%\ProjectBrain-v2. Sample and personal indexes use separate files. Remove a folder or clear the personal index in settings. This removes active records without guaranteeing forensic erasure. The previous snapshot is retained if a scan fails. If file contents change without corresponding metadata changes, rebuild the index.

Limits per library include 50,000 files, 1,500 projects, 16,000 text files and approximately 110 million extracted characters. Each text preview uses up to 300,000 characters. PDFs and Office files must be within 24 MiB. Read up to 80 PDF pages or 32 sheets/slides. E5 prioritizes 500 projects and 2,400 file openings. Other extracted text remains keyword searchable. Code outlines consider up to 100 source files of 420,000 bytes or less per project. Text comparison considers up to 30,000 characters and 650 segments per side.

Visual analysis prioritizes up to 600 recent supported pictures, each up to 40 MiB and 48 megapixels. It reads PNG, JPEG, WebP, BMP, TIFF and GIF stills. OCR is approximate. Video files are searchable by name.

## Run from source on Windows

Use Python 3.13 x64. The source archive omits weights, model executables and Python packages. For full functionality, copy _internal/models from the v2 portable build to models at the source root. Copy its complete local-ai folder alongside app.py. The app can start with reduced functionality without models. Running tools/prepare.py without --full only prepares the E5 files using pinned downloads if needed. The --full flag also checks the other weights and llama-server executable.

~~~powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe examples.py
.venv\Scripts\python.exe tools/prepare.py --full
.venv\Scripts\python.exe app.py
~~~

## Verify and package

Use a fresh checkout with full assets, Git, Chrome, Node.js and PowerShell. The browser test uses a temporary index and repository. Set APP to an executable to exercise a packaged build. Set CAPTURE=1 to save screenshots locally. Build outputs under release/win are disposable. The build includes the contents of static, generated examples, models and local-ai. Do not put private data in those folders.

~~~powershell
.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests
npm install --no-save --no-package-lock playwright-core
node tests/browser.cjs
.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3
.\tools\build.ps1
~~~

## Credits and licenses

ProjectBrain code and UI are under the MIT License. See notices, licenses and local-ai in the portable build for third-party terms.

* [Multilingual E5 Small](https://huggingface.co/intfloat/multilingual-e5-small) with [Xenova quantized ONNX](https://huggingface.co/Xenova/multilingual-e5-small/tree/761b726dd34fb83930e26aab4e9ac3899aa1fa78).
* [CLIP ViT-B/32](https://huggingface.co/Xenova/clip-vit-base-patch32/tree/6b7c523703ae26e39be4b03774966f8571c7f523) for image similarity. [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) PP-OCRv4 and [RapidOCR](https://github.com/RapidAI/RapidOCR) model assets for text in images.
* [Qwen3-VL-2B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct) Q4_K_M text inference via [llama.cpp](https://github.com/ggml-org/llama.cpp). The vision projector is not used.
* Python, Tk, ONNX Runtime, NumPy, Tokenizers, pypdf, defusedxml, Pillow, Dulwich and Tree-sitter with JavaScript and TypeScript grammars.
* Sample summaries reference [图核](https://github.com/huxinchen/tuhe), [羽迹](https://github.com/huxinchen/shuttle-review) and [单据复核](https://github.com/huxinchen/slip-review). Sample pictures come from the 图核 demonstration set. Versions, code snippets and inventories illustrate the workflow.
