"""Read-only current-player/server-inventory/allocator ownership survey."""
import hashlib
import json
import struct
import sys
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT.parent / '无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader, find_game

game = find_game()
if not game:
    raise SystemExit('Game not running')
pid, base, size, exe = game
assert hashlib.sha256(Path(exe).read_bytes()).hexdigest() == 'bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
r = Reader(pid, base, size)
def number(at, fmt):
    return struct.unpack(fmt, r.read(at, struct.calcsize(fmt)))[0]
def kind(at):
    try: return r.rtti(at)['type']
    except (OSError, ValueError, UnicodeError, KeyError): return 'unresolved'
def actor_record(actor, key):
    table = r.ptr(actor + 0x68)
    inv = r.ptr(table + 0xb8)
    if inv < 0x10000: return None
    possessor = r.ptr(actor + 0xa0)
    back = r.ptr(possessor + 0xd0) if possessor >= 0x10000 else 0
    record = {'actor':hex(actor), 'key':key, 'type':kind(actor), 'holder':hex(inv), 'holder_type':kind(inv),
              'holder_owner':hex(r.ptr(inv+8)), 'possessor':hex(possessor), 'possessor_type':kind(possessor),
              'possessor_back':hex(back), 'table_allocator':hex(r.ptr(table+0x10)), 'buckets':[]}
    if back != actor: return None
    user_table=r.ptr(possessor+0x68)
    allocator=r.ptr(user_table+0x10)
    record['user_allocator']=hex(allocator)
    record['user_allocator_type']=kind(allocator)
    if allocator>=0x10000: record['allocation_counter']=number(allocator+0x20,'<Q')
    ptr, count = r.ptr(inv+0x18), number(inv+0x20,'<I')
    if count > 64: return None
    for i in range(count):
        bucket = r.ptr(ptr+i*8)
        typ = number(bucket+0x10,'<H')
        if typ != 1: continue
        data = r.ptr(bucket); n = number(bucket+8,'<H')
        if n > 4096: raise ValueError('unbounded bucket')
        charms=[]
        for slot in range(n):
            raw=r.read(data+slot*0xc8,0x18)
            if struct.unpack_from('<H',raw,8)[0]==6221:
                charms.append({'slot':slot,'id':hex(struct.unpack_from('<Q',raw)[0]),'qty':struct.unpack_from('<q',raw,16)[0]})
        record['buckets'].append({'type':typ,'address':hex(bucket),'count':n,'used':number(bucket+0x12,'<H'),'charms':charms})
    return record
try:
    world=r.ptr(base+0x6c2d9f0); manager=r.ptr(world+0x30); user=r.ptr(manager+0x58)
    client=r.ptr(user+0xd8)
    rows=[]
    server_manager=r.ptr(r.ptr(base+0x6c2dd60)+8)
    count=number(server_manager+0x98,'<I'); buckets=r.ptr(server_manager+0xa8); values=r.ptr(server_manager+0xb0)
    assert count <= 65536
    total_read=0
    for b in range(count):
        node=buckets+b*0x100; length=number(node,'<I')
        assert length<=31
        for i in range(length):
            total_read += r.bytes_read
            if total_read > 16*1024*1024: raise ValueError('total read budget exceeded')
            r.bytes_read=0 # Reader's per-observation 64 KiB cap remains for each actor.
            key,index=struct.unpack('<II',r.read(node+8+8*i,8))
            ref=r.ptr(values+index*8); actor=r.ptr(ref+8)
            try:
                row=actor_record(actor,key)
                if row: rows.append(row)
            except (OSError,ValueError,UnicodeError): pass
    r.bytes_read=0
    result={'pid':pid,'utc':datetime.now(timezone.utc).isoformat(),'read_only':True,'client':actor_record(client,'client'),
            'server_manager':hex(server_manager),'server_candidates':rows}
    out=ROOT/'research/runtime-samples/inventory-authority.json'
    out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))
finally:
    r.close()
