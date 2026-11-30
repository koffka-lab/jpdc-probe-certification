"""Fetch precisely hashed source files; no authentication is needed."""
from pathlib import Path
import hashlib,json,urllib.request
ROOT=Path(__file__).resolve().parents[1];RAW=ROOT/'data/vision_raw'
for row in json.loads((RAW/'manifest.json').read_text()):
    p=RAW/row['path'];p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists():urllib.request.urlretrieve(row['url'],p)
    assert p.stat().st_size==row['bytes'],p
    assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'],p
    print('verified',row['path'],flush=True)
