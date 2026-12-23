"""Inspect sequence type metadata and indexed strings without editing it."""
import struct,json,sys
from pathlib import Path
from build_resource_mod import ROOT,json_bytes
import cdmw.core.prefab_binary as p

b=(ROOT/'research/assets/sequencer/binary__/stageseq/memory/cd_seq_memory_hall_0001.paseq').read_bytes()
r=p._Reader(b[16:]);r.pos=18;n=r.u16();types=p._read_types(r,n)
assert r.u32()==0
count=r.u32();pool=[]
for _ in range(count):
    index=r.u32();at=r.pos+16;name=r.text();pool.append(dict(index=index,offset=at,text=name))
report=dict(types=[dict(index=i,name=t.type_name,members=[dict(name=m.name,type=m.type_name,size=m.value_size,flags=m.flags,attr=m.attr_flags) for m in t.members]) for i,t in enumerate(types)],pool=pool,after_pool=r.pos+16)
(ROOT/'research/player-only/MEMORY-SEQUENCE.json').write_bytes(json_bytes(report))
print('after pool',hex(r.pos+16),b[r.pos+16:r.pos+96].hex(' '))
sys.stdout.reconfigure(encoding='utf-8')
print('\n'.join(str((s['index'],hex(s['offset']),s['text'])) for s in pool))
