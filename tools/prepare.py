"""Optional build step only. The app never fetches weights at runtime."""
from pathlib import Path
import hashlib
import urllib.request
import time
import sys

EXTRA={
    'models/ch_PP-OCRv4_det_infer.onnx':'d2a7720d45a54257208b1e13e36a8479894cb74155a5efe29462512d42f49da9',
    'models/ch_PP-OCRv4_rec_infer.onnx':'48fc40f24f6d2a207a2b1091d3437eb3cc3eb6b676dc3ef9c37384005483683b',
    'models/clip-tokenizer.json':'f7f3b7af117d467b58374797691a6438d3e6b9e9cef800dfd5dced7f697a90cd',
    'models/text_model_quantized.onnx':'73baab855d406190da9faa498cfedf65f15cf309f4cc7385b7b032e6d08e5c3a',
    'models/vision_model_quantized.onnx':'583fd1110a514667812fee7d684952aaf82a99b959760c8d7dca7e0ab9839299',
    'local-ai/bin/llama-server.exe':'8f3d4c007ce18d85ceb1258030510c4270a4a6d4cc6273a29ac348d4a580f9a9',
    'local-ai/qwen-vl.gguf':'089d75c52f4b7ffc56ba998ffc50aae89fcafc755f9e7208aacca281dca6c2ae',
}

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://huggingface.co/Xenova/multilingual-e5-small/resolve/761b726dd34fb83930e26aab4e9ac3899aa1fa78/"
ASSETS = {
    "onnx/model_quantized.onnx": "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193",
    "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
}

def prepare():
    (ROOT / "models").mkdir(exist_ok=True)
    for key, expected in ASSETS.items():
        dest = ROOT / "models" / Path(key).name
        if dest.exists() and hashlib.sha256(dest.read_bytes()).hexdigest() == expected:
            continue
        tmp = dest.with_suffix(".part")
        for retry in range(3):
            try:
                with urllib.request.urlopen(BASE + key, timeout=85) as r, open(tmp, "wb") as f:
                    h = hashlib.sha256()
                    while data := r.read(1024*512):
                        h.update(data)
                        f.write(data)
                if h.hexdigest() != expected:
                    raise ValueError("SHA-256 mismatch for " + key)
                tmp.replace(dest)
                print("Verified", dest.name, dest.stat().st_size, flush=True)
                break
            except Exception:
                if retry == 2:
                    raise
                time.sleep(2)
if __name__ == "__main__":
    prepare()
    if '--full' in sys.argv:
        for name,expected in EXTRA.items():
            if not (ROOT/name).is_file():
                raise SystemExit('Copy _internal/models to models and local-ai to local-ai from the v2 portable build. Missing '+name)
            with (ROOT/name).open('rb') as f:
                if hashlib.file_digest(f,'sha256').hexdigest()!=expected:raise SystemExit('SHA-256 mismatch for '+name)
