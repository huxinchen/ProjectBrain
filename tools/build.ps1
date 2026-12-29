$ErrorActionPreference='Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$python=Join-Path $PWD '.venv/Scripts/python.exe'
if (!(Test-Path -LiteralPath $python)){throw "Create .venv and install the build dependencies first"}
& $python tools/prepare.py --full
if($LASTEXITCODE -ne 0){exit 1}
& $python examples.py
if($LASTEXITCODE -ne 0){exit 1}
& $python -m PyInstaller --noconfirm --clean --onedir --distpath release/win-2.1.1 --workpath release/build-2.1.1 --name ProjectBrain --icon static/icon.ico --console --hide-console hide-early --noupx --log-level WARN --exclude-module torch --exclude-module scipy --exclude-module IPython --exclude-module huggingface_hub --exclude-module sympy --exclude-module onnx --collect-all tree_sitter_javascript --collect-all tree_sitter_typescript --add-data "static:static" --add-data "examples:examples" --add-data "models:models" app.py
if($LASTEXITCODE -ne 0){exit 1}
& $python tools/package.py
if($LASTEXITCODE -ne 0){exit 1}
