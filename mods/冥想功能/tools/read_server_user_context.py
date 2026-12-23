"""VM_READ-only lookup following ServerActorManager::slot30's verified table layout."""
import json,struct
from pathlib import Path
from probe_running_game import Reader,find_game
OUT=Path(__file__).resolve().parents[1]/'research/campfire-update'
game=find_game()
if not game:raise ValueError('Game unavailable')
r=Reader(*game[:3])
try:
    client_manager=r.ptr(r.ptr(game[1]+0x6c2dd58)+8)
    user=r.ptr(client_manager+0x58)
    if r.rtti(user)['type']!='.?AVClientUserActor@pa@@':raise ValueError('Client user type changed')
    entity=r.read(user+0x60,4);key=struct.unpack('<I',entity)[0]&0xfffff
    manager=r.ptr(r.ptr(game[1]+0x6c2dd60)+8)
    if r.rtti(manager)['type']!='.?AVServerActorManager@pa@@':raise ValueError('Server manager type changed')
    buckets,used=struct.unpack('<II',r.read(manager+0x98,8))
    if not 0<buckets<=100000 or used==0:raise ValueError('Invalid table')
    table=r.ptr(manager+0xa8);values=r.ptr(manager+0xb0)
    bucket=table+(key%buckets)*0x100
    count=struct.unpack('<I',r.read(bucket,4))[0]
    if count>31:raise ValueError('Bucket too large')
    result={'pid':game[0],'client_user':hex(user),'entity':entity.hex(),'lookup_key':key,'matches':[]}
    for i in range(count):
        candidate,index=struct.unpack('<II',r.read(bucket+8+i*8,8))
        if candidate!=key:continue
        if index>100000:raise ValueError('Value index outside research bound')
        node=r.ptr(values+index*8)
        if struct.unpack('<I',r.read(node+4,4))[0]!=key:raise ValueError('Table changed')
        server_user=r.ptr(node+8);kind=r.rtti(server_user)
        match={'address':hex(server_user),'type':kind,
                                  'entity':r.read(server_user+0x60,4).hex(),
                                  'slot88_rva':hex(r.ptr(r.ptr(server_user)+0x88)-game[1])}
        player=r.ptr(server_user+0xd0)
        match['player']={'address':hex(player),'type':r.rtti(player)}
        transform=r.ptr(r.ptr(player+0x68)+0x1a0)
        match['transform_contexts']=[]
        for offset in (0x510,0x518,0x520,0x528):
            try:
                pointer=r.ptr(transform+offset)
                match['transform_contexts'].append({'offset':hex(offset),'address':hex(pointer),'type':r.rtti(pointer)})
            except (OSError,ValueError,UnicodeError):pass
        field=r.ptr(transform+0x528)
        match['sector']={'address':hex(field),'type':r.rtti(field),'pointers':[]}
        for offset in range(8,0x78,8):
            try:
                pointer=r.ptr(field+offset)
                match['sector']['pointers'].append({'offset':hex(offset),'address':hex(pointer),'type':r.rtti(pointer)})
            except (OSError,ValueError,UnicodeError):pass
        result['matches'].append(match)
    result['stable']=r.read(user+0x60,4)==entity and r.ptr(manager+0xa8)==table and r.ptr(manager+0xb0)==values
finally:r.close()
(OUT/f'server-user-context-{game[0]}.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps(result))
