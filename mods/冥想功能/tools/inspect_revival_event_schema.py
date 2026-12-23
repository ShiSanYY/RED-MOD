"""Decode bounded embedded type definitions, not object instances."""
import json
import struct
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
path=ROOT/'research/extracted/0014/sequencer/binary__/stageseq/contents/revivepoint/cd_seq_meditation_revivepoint_00.paseqc'
data=path.read_bytes()
name=b'GameData_TimelineEvent_ApplySkill'
offset=data.index(name)
assert data.count(name)==1
cursor=offset+len(name)
count=struct.unpack_from('<H',data,cursor)[0];cursor+=2
assert count<=32
def string():
    global cursor
    size=struct.unpack_from('<I',data,cursor)[0];cursor+=4
    if not 0<size<=256 or cursor+size>len(data):raise ValueError('Invalid schema string')
    value=data[cursor:cursor+size].decode('ascii');cursor+=size
    return value
fields=[]
for _ in range(count):
    start=cursor
    field=string();kind=string()
    if cursor+8>len(data):raise ValueError('Truncated descriptor')
    descriptor=data[cursor:cursor+8];cursor+=8
    fields.append({'offset':hex(start),'name':field,'type':kind,
                   'descriptor_hex':descriptor.hex(),'descriptor_u16_u16_u32':struct.unpack('<HHI',descriptor)})
report={'source':str(path.relative_to(ROOT)),'schema_type':name.decode(),
    'schema_offset':hex(offset),'schema_end':hex(cursor),'field_count':count,'fields':fields,
    'limitation':'Descriptor meanings and instance encoding not established; no field-value binding'}
(ROOT/'research/revival_apply_skill_schema.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
