"""Read-only snapshot of both authoritative and client equipment; exact build only."""
from inspect_live import *
import time
TARGETS={0:[3381],13:[3381],4:[3370,3386]}
KEYS={3381:'Item_Skill_AbyssGear_CresecentAura_3_LV1',3370:'Item_Skill_AbyssGear_LightningBreath_LV1',3386:'Item_Skill_AbyssGear_LightningStab_LV1'}
EXPECTED='6d348be9d52f81bd35cf7c55e73a5dbfc96cc8268438387c91f7f62c82381fa7'

def capture(selection=None):
    g=find_game()
    if not g: raise RuntimeError('Game not running')
    pid,base,size,exe=g
    assert hashlib.sha256(Path(exe).read_bytes()).hexdigest()==EXPECTED
    r=Reader(pid,base,size)
    def num(at,fmt):return struct.unpack(fmt,r.read(at,struct.calcsize(fmt)))[0]
    def typ(at,name):
        assert r.rtti(at)['type']=='.?AV'+name+'@pa@@'
    def item_record(at,raw,tag,location):
        ptr,n,cap=struct.unpack_from('<QII',raw,0x60)
        assert n==cap==5 and raw[0x70]<=5
        row=struct.unpack_from('<H',raw,8)[0];record=r.ptr(definitions+8*row)
        key=r.read(r.ptr(r.ptr(record+8)),128).split(b'\0')[0].decode('ascii')
        return dict(tag=tag,row=row,key=key,instance=struct.unpack_from('<Q',raw)[0],address=hex(at),raw=raw.hex(),unlocked=raw[0x70],socket_address=hex(ptr),sockets=r.read(ptr,30).hex(),location=location)
    def items(actor,realm):
        r.bytes_read=0
        typ(actor,realm+'ChildOnlyInGameActor')
        user=r.ptr(actor+0xa0);typ(user,realm+'UserActor');assert r.ptr(user+0xd0)==actor
        components=r.ptr(actor+0x68);equip=r.ptr(components+0x38)
        typ(equip,realm+'EquipSlotActorComponent');assert r.ptr(equip+8)==actor
        desc=r.ptr(equip+0x90);data=r.ptr(desc+8);count=num(desc+0x10,'<I')
        assert 1<=count<=32
        selected=[]
        for i in range(count):
            at=data+i*0xd0;raw=r.read(at,0xd0);tag=struct.unpack_from('<H',raw,0xc8)[0]
            if tag not in TARGETS:continue
            if selection and struct.unpack_from('<Q',raw)[0] not in selection:continue
            selected.append(item_record(at,raw,tag,'equipped'))
        if selection:
            holder=r.ptr(components+0xb8);typ(holder,realm+'InventoryActorComponent')
            assert r.ptr(holder+8)==actor
            buckets=r.ptr(holder+0x18);nb=num(holder+0x20,'<I');assert nb<=64
            for bi in range(nb):
                bucket=r.ptr(buckets+bi*8)
                if num(bucket+0x10,'<H')!=1:continue
                slots=r.ptr(bucket);ns=num(bucket+8,'<H');assert ns<=4096
                for si in range(ns):
                    r.bytes_read=0
                    at=slots+si*0xc8;identity=num(at,'<Q')
                    if identity in selection:
                        record=item_record(at,r.read(at,0xc8),selection[identity]['tag'],'bag')
                        assert record['row']==selection[identity]['row']
                        record['bag_slot']=si;selected.append(record)
        assert sorted(v['tag'] for v in selected)==[0,4,13]
        assert r.ptr(equip+0x90)==desc and r.ptr(desc+8)==data and r.ptr(user+0xd0)==actor
        return dict(actor=hex(actor),user=hex(user),equip=hex(equip),items=selected)
    try:
        definitions=r.ptr(r.ptr(base+0x6d69ac8)+0x58)
        gear_definitions={}
        for row,key in KEYS.items():
            record=r.ptr(definitions+row*8)
            assert r.read(r.ptr(r.ptr(record+8)),len(key)+1)==key.encode()+b'\0'
            gear_definitions[row]=dict(key=key,endurance=num(record+0x400,'<H'))
        world=r.ptr(base+0x6d691b0);manager=r.ptr(world+0x30);user=r.ptr(manager+0x58);actor=r.ptr(user+0xd8)
        client=items(actor,'Client')
        mgr=r.ptr(r.ptr(base+0x6d69520)+8);count=num(mgr+0x98,'<I');assert count<=65536
        buckets=r.ptr(mgr+0xa8);values=r.ptr(mgr+0xb0);servers=[];seen=set()
        for b in range(count):
            node=buckets+b*0x100;n=num(node,'<I');assert n<=31
            for i in range(n):
                r.bytes_read=0
                index=num(node+12+i*8,'<I');assert index<=1048576
                a=r.ptr(r.ptr(values+index*8)+8)
                if a in seen:continue
                seen.add(a)
                try:
                    u=r.ptr(a+0xa0)
                    if r.rtti(u)['type']!='.?AVServerUserActor@pa@@' or r.ptr(u+0xd0)!=a:continue
                    servers.append(items(a,'Server'))
                except (OSError,ValueError):continue
        assert len(servers)==1
        server=servers[0]
        differences=[]
        for c in client['items']:
            s=next(i for i in server['items'] if i['tag']==c['tag'])
            for field in ['instance','row','unlocked','location']:
                if s[field]!=c[field]:differences.append(dict(tag=c['tag'],field=field,client=c[field],server=s[field]))
            # Constructor writes the first five bytes of six-byte records;
            # byte five is uninitialized padding, not a socket-state flag.
            for slot in range(5):
                cs=bytes.fromhex(c['sockets'])[slot*6:slot*6+5];ss=bytes.fromhex(s['sockets'])[slot*6:slot*6+5]
                if cs!=ss:differences.append(dict(tag=c['tag'],field=f'socket_{slot}',client=cs.hex(),server=ss.hex()))
        assert r.ptr(user+0xd8)==actor
        result=dict(pid=pid,base=hex(base),captured_at=time.time(),sha256=EXPECTED,read_only=True,client=client,server=server,gear_definitions=gear_definitions,differences=differences,write_ready=False)
    finally:r.close()
    out=ROOT/'research';out.mkdir(exist_ok=True)
    p=out/f'targets-{pid}-{time.time_ns()}.json'
    p.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print(p)
    for i in client['items']:print(i['tag'],i['key'],'opened',i['unlocked'],i['sockets'])
    print('Realm differences:',differences)
    return result
if __name__=='__main__':capture()
