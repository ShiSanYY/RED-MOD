"""Read-only, PID/identity-bound follow-up of test04 native removal."""
import json,struct
from pathlib import Path
from probe_running_game import Reader,find_game
out=Path(__file__).resolve().parents[1]/'research/campfire-update'
g=find_game()
if not g:raise ValueError('No running game')
logs=[*out.glob(f'native-entity-{g[0]}-*.jsonl'),*out.glob(f'native-interactive-{g[0]}-*.jsonl'),*out.glob(f'native-repeatable-{g[0]}-*.jsonl'),*out.glob(f'native-waitfix-{g[0]}-*.jsonl')]
if len(logs)!=1:raise ValueError('Ambiguous test log')
rows=[json.loads(x) for x in logs[0].read_text().splitlines()]
identity=next(x for x in reversed(rows) if x['event']=='own_actor_protected_before_initialization')
a=int(identity['actor'],16);entity=identity['entity'];r=Reader(*g[:3])
report={'pid':g[0],'identity':identity}
try:
    m=r.ptr(r.ptr(g[1]+0x6c2dd60)+8)
    if r.rtti(m)['vtable_rva']!='0x5a0d528':raise ValueError('Manager changed')
    buckets,used=struct.unpack('<II',r.read(m+0x98,8));tab=r.ptr(m+0xa8);values=r.ptr(m+0xb0)
    if not 0<buckets<=100000:raise ValueError('Invalid buckets')
    key=entity&0xfffff;b=tab+(key%buckets)*0x100;count=struct.unpack('<I',r.read(b,4))[0]
    if count>31:raise ValueError('Invalid bucket')
    matches=[]
    for i in range(count):
        k,index=struct.unpack('<II',r.read(b+8+i*8,8))
        if k==key:
            if index>100000:raise ValueError('Invalid index')
            node=r.ptr(values+index*8);matches.append({'node_key':r.read(node+4,4).hex(),'actor':hex(r.ptr(node+8))})
    report['server_registry_matches']=matches
    report['stable']=r.ptr(m+0xa8)==tab and r.ptr(m+0xb0)==values
    report['registered_at_original_address']=any(x['actor']==hex(a) for x in matches)
    if report['registered_at_original_address']:
        report['actor_type']=r.rtti(a);report['entity_matches']=struct.unpack('<I',r.read(a+0x60,4))[0]==entity
        if not report['entity_matches']:raise ValueError('Actor identity changed')
        report['state']=r.read(a+0x5c,4).hex();report['components_count']=struct.unpack('<I',r.read(a+0x80,4))[0]
        table=r.ptr(a+0x68);report['components']={}
        for offset in [0x20,0x30,0x1a0]:
            ptr=r.ptr(table+offset)
            report['components'][hex(offset)]={'address':hex(ptr)}
            if ptr:
                report['components'][hex(offset)]['type']=r.rtti(ptr)
                if offset==0x1a0:report['transform_field']=hex(r.ptr(ptr+0x4e8))

finally:r.close()
(out/f'entity-removal-{g[0]}.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(json.dumps(report))
