"""Extract only selected archive slices into this mod, sources read-only."""
import csv
import hashlib
import json
import re
import sys
from pathlib import Path, PurePosixPath
from static_survey import ROOT, PRIOR
sys.path.insert(0,str(PRIOR/'research/third_party/crimson-desert-unpacker/python'))
from paz_crypto import decrypt, lz4_decompress

GAME=Path(r'E:\Steam\steamapps\common\Crimson Desert').resolve()
pattern=re.compile(r'/(?:iteminfo|statusinfo)\.staticinfo(?:body|header)$|/gimmick_equip_weather_change_rainy_hard\.(?:prefab|binarygimmick)$')
manifest=[]
with (PRIOR/'research/asset_catalog.csv').open(encoding='utf-8-sig',newline='') as f:
    rows=[r for r in csv.DictReader(f) if pattern.search(r['path'])]
if len(rows)!=6:raise ValueError(f'Expected exactly six selected assets, got {len(rows)}')
for row in rows:
    source=Path(row['paz_file']).resolve()
    rel=PurePosixPath(row['path'])
    if not source.is_relative_to(GAME) or source.suffix!='.paz' or rel.is_absolute() or '..' in rel.parts or ':' in str(rel):raise ValueError('Invalid path')
    offset,stored,original,flags=(int(row[k]) for k in ('offset','comp_size','orig_size','flags'))
    if min(offset,stored,original)<0 or max(stored,original)>16*1024*1024 or offset+stored>source.stat().st_size:raise ValueError('Invalid asset bounds')
    with source.open('rb') as f:f.seek(offset);raw=f.read(stored)
    if len(raw)!=stored:raise ValueError('Short archive read')
    raw_path=ROOT/'research/raw_slices'/f'{row["group"]}_{source.stem}_{offset:x}.bin'
    raw_path.parent.mkdir(exist_ok=True)
    raw_path.write_bytes(raw)
    data=raw_path.read_bytes()
    encryption,compression=flags>>20,(flags>>16)&15
    if encryption==3:data=decrypt(data,rel.name)
    elif encryption!=0:raise ValueError('Unknown encryption')
    if stored!=original:
        if compression!=2:raise ValueError('Unknown compression')
        data=lz4_decompress(data,original)
    if len(data)!=original:raise ValueError('Decoded size mismatch')
    target=(ROOT/'research/assets'/row['group']/str(rel)).resolve()
    if not target.is_relative_to(ROOT):raise ValueError('Output escapes mod')
    target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
    strings=[{'offset':hex(m.start()),'text':m.group().decode('ascii')} for m in re.finditer(rb'[\x20-\x7e]{4,256}',data)]
    (ROOT/'research'/f'{rel.name}_strings.json').write_text(json.dumps(strings,indent=2),encoding='utf-8')
    manifest.append({**row,'output':str(target.relative_to(ROOT)),'raw_sha256':hashlib.sha256(raw).hexdigest(),'decoded_sha256':hashlib.sha256(data).hexdigest()})
(ROOT/'research/assets_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print(f'Extracted and size-verified {len(manifest)} assets; game files read-only.')
