"""Run python verify.py inside a complete, unmodified extraction of FoldLight.
Verifies integrity relative to manifest.json. This is not a digital signature.
"""
from pathlib import Path
import json,hashlib,sys
root=Path(__file__).resolve().parent
manifest=json.loads((root/'manifest.json').read_text(encoding='utf-8'))
entries=manifest['files']
failed=[]
paths=set()
total=0
for row in entries:
    name=row['path']
    p=root/name
    if (p.is_symlink() or not p.resolve().is_relative_to(root) or not p.is_file() or
        p.relative_to(root).as_posix()!=name or '..' in p.parts or name in paths):
        failed.append(name)
        continue
    paths.add(name)
    h=hashlib.sha256()
    with p.open('rb') as src:
        for block in iter(lambda:src.read(1024*1024),b''):
            h.update(block)
    total+=p.stat().st_size
    if h.hexdigest()!=row['sha256'] or p.stat().st_size!=row['bytes']:
        failed.append(name)
expected={'04_render/SH010/%04d.png'%i for i in range(1,241)}
actual={p for p in paths if p.startswith('04_render/')}
if expected!=actual or len(paths)!=manifest['inventory']['count'] or total!=manifest['inventory']['bytes']:
    failed.append('inventory')
if failed:
    print('FAILED',failed)
    sys.exit(1)
extras=[p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and p.relative_to(root).as_posix() not in paths|{'manifest.json'}]
print('VERIFIED',len(paths),'files',total,'bytes, SHA-256 OK, SH010 0001-0240 complete.')
if extras:print('Additional files outside manifest:',extras)
