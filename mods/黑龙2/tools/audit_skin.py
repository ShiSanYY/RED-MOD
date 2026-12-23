"""Resolve supplied texture names against current archives, read-only."""
from pathlib import Path
import sys,hashlib,json,dataclasses,struct
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1];GAME=Path('E:/Steam/steamapps/common/Crimson Desert');OUT=MOD/'research/native-2976/skin-originals'
sys.path.insert(0,str(MOD/'tools/dependencies'))
from pamt_readonly import parse_pamt
from paz_crypto import decrypt,lz4_decompress
names={p.name:p for p in (MOD/'src/reference-skin').rglob('*.dds')};rows=[]
assert hashlib.sha256((GAME/'bin64/CrimsonDesert.exe').read_bytes()).hexdigest()=='57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
for index in sorted(GAME.glob('*/0.pamt')):
 if index.parent.name=='bin64':continue
 for entry in parse_pamt(index,index.parent):
  name=Path(entry.path).name
  if name not in names:continue
  assert max(entry.orig_size,entry.comp_size)<16*1024*1024
  with Path(entry.paz_file).open('rb') as f:f.seek(entry.offset);data=f.read(entry.comp_size)
  if entry.flags>>20==3:data=decrypt(data,name)
  else:assert entry.flags>>20==0
  if entry.comp_size!=entry.orig_size:
   if data[:4]!=b'DDS ' or data[84:88]!=b'DXT1' or (entry.flags>>16)&15!=1:raise ValueError('Unknown compressed DDS layout')
   height,width=struct.unpack_from('<II',data,12);mips=struct.unpack_from('<I',data,28)[0];stored=struct.unpack_from('<11I',data,32)
   header=bytearray(data[:128]);header[32:76]=bytes(44);decoded=[bytes(header)];cursor=128
   assert 0<mips<=16 and height and width
   for level in range(mips):
    expected=((max(1,width>>level)+3)//4)*((max(1,height>>level)+3)//4)*8
    size=stored[level] if level<len(stored) and stored[level] else expected
    part=data[cursor:cursor+size];assert len(part)==size;cursor+=size
    if size!=expected:part=lz4_decompress(part,expected)
    assert len(part)==expected;decoded.append(part)
   assert cursor==len(data);data=b''.join(decoded)
  assert len(data)==entry.orig_size and data[:4]==b'DDS '
  path=OUT/entry.path;assert path.resolve().is_relative_to(OUT.resolve());path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
  reference=names[name].read_bytes();rows.append({**dataclasses.asdict(entry),'group':index.parent.name,'original_sha256':hashlib.sha256(data).hexdigest(),'reference_sha256':hashlib.sha256(reference).hexdigest(),'header_equal':data[:148]==reference[:148],'original_header':data[:148].hex(),'reference_header':reference[:148].hex()})
 print('Scanned group',index.parent.name,'matched',len(rows),flush=True)
report={'game_source_written':False,'textures':rows,'expected':len(names),'missing':sorted(set(names)-{Path(r['path']).name for r in rows})}
(OUT.parent/'SKIN-AUDIT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
if report['missing']:raise ValueError('Missing source texture mapping')
print('All source texture mappings located:',len(rows))
