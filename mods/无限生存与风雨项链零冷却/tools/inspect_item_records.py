"""Use the existing MIT table reader on this mod's extracted copies only."""
import json
import re
import sys
import struct
from static_survey import ROOT, PRIOR
sys.path.insert(0,str(PRIOR/'research/third_party/master-looter/scripts'))
from cdtables import load_table, parse_item

folder=ROOT/'research/assets/0008/gamedata/binarystaticinfo__/bin'
items=[]
for row,(key,record) in enumerate(load_table('iteminfo',str(folder))):
    if b'WeatherWeaver' not in record:continue
    item,reader=parse_item(record,trace=True)
    if reader.p!=len(record) or item['key']!=key:raise ValueError('Item parser record boundary mismatch')
    items.append({'row':row,'key':key,'record_size':len(record),'parsed_to_end':True,
                  'item':item,'field_trace':reader.trace})
statuses=[]
for row,(key,record) in enumerate(load_table('statusinfo',str(folder))):
    names=[m.group().decode('ascii') for m in re.finditer(rb'[A-Za-z][A-Za-z0-9_]{1,80}',record)]
    name_length=struct.unpack_from('<I',record,4)[0]
    if not 0<name_length<=100:raise ValueError('Invalid status name length')
    name=record[8:8+name_length].decode('ascii').rstrip('\0')
    index=struct.unpack_from('<I',record,10+name_length)[0]
    if index!=row:raise ValueError('Status row/index mismatch')
    statuses.append({'row':row,'key':key,'name':name,'index':index,'strings':names,'record_prefix':record[:48].hex()})
report={'source':'local extracted assets','reader':'master-looter/scripts/cdtables.py (MIT, Seth 2026)',
        'items':items,'statuses':statuses,'runtime_verified':False}
(ROOT/'research/item_status_records.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'items':[{'key':x['key'],'row':x['row'],'name':x['item']['string_key'],'cooltime':x['item']['cooltime'],'docking':x['item']['docking_child_data']} for x in items],
                  'status_candidates':[x for x in statuses if x['row'] in (0,19,20,22,23,24)]},ensure_ascii=False,indent=2))
