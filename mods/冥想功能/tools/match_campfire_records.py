"""Match captured live chart ordinals against the current native table."""
import json
import re
import struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/campfire-update'
table=OUT/'research/extracted/0008/gamedata/binarystaticinfo__/bin'
h=(table/'gimmickinfo.staticinfoheader').read_bytes()
b=(table/'gimmickinfo.staticinfobody').read_bytes()
count=struct.unpack_from('<H',h)[0]
prefix=len(h)-count*8
if prefix not in (2,4):raise ValueError('Unknown table header')
entries=[struct.unpack_from('<II',h,prefix+i*8) for i in range(count)]
if [x[1] for x in entries]!=sorted(x[1] for x in entries):raise ValueError('Invalid record offsets')
report=[]
for source in sorted(OUT.glob('probed-live-*.json')):
    live=json.loads(source.read_text())
    for row in live['nearby']:
        ordinal=struct.unpack_from('<H',bytes.fromhex(row['raw']),0x48)[0]
        if ordinal>=count:continue
        key,offset=entries[ordinal]
        data=b[offset:entries[ordinal+1][1] if ordinal+1<count else len(b)]
        names=re.findall(rb'[ -~]{8,200}',data)
        item={'pid':live['pid'],'actor':row['actor'],'component':row['component'],
              'distance':row['distance'],'ordinal':ordinal,'table_key':hex(key),
              'names':[x.decode('ascii') for x in names[:3]]}
        report.append(item)
        if names and names[0]==b'gimmick_craft_cook_campfire_05':
            start=data.find(b'<Root>');end=data.find(b'</Root>',start)
            if start>=0 and end>start:
                (OUT/'native-campfire-state-handlers.xml').write_bytes(data[start:end+7])
(OUT/'matched-campfires.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(json.dumps(report))
