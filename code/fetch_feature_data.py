"""Reacquire original feature inputs without duplicating archives in the package."""
from pathlib import Path
import hashlib,io,json,urllib.request,zipfile
RAW=Path(__file__).resolve().parents[1]/'data/expanded_raw'
for row in json.loads((RAW/'manifest.json').read_text()):
    dest=RAW/row['dataset'];dest.mkdir(exist_ok=True)
    if not all((dest/f['name']).exists() for f in row['files']):
        with urllib.request.urlopen(row['url'],timeout=120) as response:blob=response.read()
        with zipfile.ZipFile(io.BytesIO(blob)) as outer:
            if row['dataset']=='har':
                nested=next(n for n in outer.namelist() if n.endswith('UCI HAR Dataset.zip'));archive=zipfile.ZipFile(io.BytesIO(outer.read(nested)))
            else:archive=outer
            for f in row['files']:
                member=next(n for n in archive.namelist() if Path(n).name==f['name'])
                (dest/f['name']).write_bytes(archive.read(member))
    for f in row['files']:assert hashlib.sha256((dest/f['name']).read_bytes()).hexdigest()==f['sha256']
    print('verified',row['dataset'],flush=True)
