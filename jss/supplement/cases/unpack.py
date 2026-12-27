"""Restore original candidate CSV from the distributed gzip, with an identity check."""
from pathlib import Path
import json,hashlib,gzip
P=Path(__file__).resolve().parent
def unpack():
    f=P/'observations.csv'
    raw=gzip.decompress((P/'observations.csv.gz').read_bytes())
    expected=json.loads((P/'run.json').read_text())['files'][f.name]
    if hashlib.sha256(raw).hexdigest()!=expected: raise ValueError('wrong source bytes')
    if f.exists() and f.read_bytes()!=raw: raise ValueError('existing file differs')
    if not f.exists(): f.write_bytes(raw)
if __name__=='__main__': unpack()
