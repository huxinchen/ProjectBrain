"""Optional build step only. The app never fetches weights at runtime."""
from pathlib import Path
import hashlib
import urllib.request
import time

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
