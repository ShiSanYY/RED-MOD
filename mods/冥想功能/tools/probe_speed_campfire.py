"""Read the PID-bound Mod campfire through live entity registries, never stale pointers."""
from pathlib import Path
from datetime import datetime,timezone
import os,json,struct,hashlib,time
from probe_running_game import Reader,find_game
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research/speed-effects-2850'
g=find_game()
if not g:raise ValueError('No game')
if hashlib.sha256(Path(g[3]).read_bytes()).hexdigest()!='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e':raise ValueError('Wrong game')
logs=list((Path(os.environ['LOCALAPPDATA'])/'CrimsonMeditation').glob(f'Campfire-1.3.5-{g[0]}-*.jsonl'))
if len(logs)!=1:raise ValueError('Ambiguous current process log')
rows=[json.loads(s) for s in logs[0].read_text().splitlines()]
identity=next(x for x in reversed(rows) if x['event']=='own_actor_protected_before_initialization')
entity=identity['entity'];r=Reader(*g[:3]);links=[]
def ptr(at):
    value=r.ptr(at);links.append((at,value));return value
def lookup(manager,offset=0x98):
    buckets,used=struct.unpack('<II',r.read(manager+offset,8));table=ptr(manager+offset+16);values=ptr(manager+offset+24)
    if not 0<buckets<=100000 or not used:raise ValueError('Registry layout not confirmed')
    key=entity&0xfffff;bucket=table+(key%buckets)*0x100;count=struct.unpack('<I',r.read(bucket,4))[0]
    if count>31:raise ValueError('Registry bucket bound')
    matches=[]
    for i in range(count):
        k,index=struct.unpack('<II',r.read(bucket+8+i*8,8))
        if k!=key:continue
        if index>100000:raise ValueError('Registry index bound')
        node=ptr(values+index*8)
        if struct.unpack('<I',r.read(node+4,4))[0]!=key:raise ValueError('Registry key changed')
        actor=ptr(node+8)
        if struct.unpack('<I',r.read(actor+0x60,4))[0]!=entity:raise ValueError('Entity generation changed')
        matches.append(actor)
    if len(matches)!=1:raise ValueError('No unique registered campfire')
    return matches[0]
def array(at,maximum):
    values=ptr(at);count=struct.unpack('<I',r.read(at+8,4))[0]
    if count>maximum:raise ValueError('Scene array bound')
    return [ptr(values+i*8) for i in range(count)]
def client_lookup(container):
    matches=set();details=[]
    for offset in [0x88,0xa8,0xc8]:
        buckets,used=struct.unpack('<II',r.read(container+offset,8));table=ptr(container+offset+16);values=ptr(container+offset+24)
        if not 0<buckets<=64:raise ValueError('Client bucket scan bound')
        keys=[]
        for bi in range(buckets):
            bucket=table+bi*0x100;count=struct.unpack('<I',r.read(bucket,4))[0]
            if count>31:raise ValueError('Client bucket size bound')
            for i in range(count):
                key,index=struct.unpack('<II',r.read(bucket+8+i*8,8));keys.append(key)
                if key not in [entity,entity&0xfffff]:continue
                if index>100000:raise ValueError('Client node bound')
                node=ptr(values+index*8);actor=ptr(node+8)
                if struct.unpack('<I',r.read(actor+0x60,4))[0]==entity:matches.add(actor)
        details.append({'offset':hex(offset),'buckets':buckets,'used':used,'sample_keys':list(map(hex,keys[:12])),
                        'target_key_present':entity in keys or entity&0xfffff in keys})
    report['client_map_scan']=details
    if len(matches)!=1:raise ValueError('No unique campfire in bounded client maps')
    return matches.pop()
report={'pid':g[0],'read_only':True,'identity':identity}
try:
    server_manager=ptr(ptr(g[1]+0x6c2dd60)+8)
    server=lookup(server_manager)
    if server!=int(identity['actor'],16):raise ValueError('Campfire server address changed')
    report['server']=hex(server)
    client_manager=ptr(ptr(g[1]+0x6c2dd58)+8)
    report['client_manager_type']=r.rtti(client_manager)
    report['client_manager_header']=r.read(client_manager,512).hex()
    report['registry_candidates']=[]
    for off in [8,0x40]:
        p=ptr(client_manager+off)
        item={'offset':off,'address':hex(p),'raw':r.read(p,256).hex()}
        try:item['type']=r.rtti(p)
        except (OSError,ValueError,UnicodeError):pass
        report['registry_candidates'].append(item)
    container=ptr(client_manager+8)
    if r.rtti(container)['type']!='.?AVClientActorContainer@pa@@':raise ValueError('Wrong client container')
    client=client_lookup(container)
    report['client']=hex(client);report['client_type']=r.rtti(client)
    table=ptr(client+0x68);component=ptr(table+0x30)
    if r.rtti(component)['type']!='.?AVClientGimmickActorComponent@pa@@':raise ValueError('Not gimmick')
    if struct.unpack('<H',r.read(component+0x48,2))[0]!=12793:raise ValueError('Wrong campfire chart')
    sub=ptr(component+0x18);kind=r.rtti(sub);root=sub-kind['subobject_offset']
    report['root']=hex(root);report['scenes']=[]
    pending=[(root,0)];seen=set()
    while pending:
        scene,depth=pending.pop(0)
        if scene in seen:continue
        seen.add(scene)
        if len(seen)>24:raise ValueError('Campfire subtree bound')
        item={'scene':hex(scene),'depth':depth,'type':r.rtti(scene),'components':[]}
        for c in array(scene+0x210,16):
            vt=r.ptr(c)-g[1];entry={'address':hex(c),'vtable':hex(vt)}
            if vt==0x5a7e0b8:
                chars=ptr(ptr(c+0xd0));name=r.read(chars,160).split(b'\0')[0].decode('ascii')
                runtime=ptr(c+0x250);params=ptr(c+0x240)
                entry.update(name=name,runtime=hex(runtime),params=hex(params))
                if runtime:entry['runtime_raw']=(r.read(runtime,512)+r.read(runtime+512,256)).hex()
                entry['component_raw']=(r.read(c,512)+r.read(c+512,128)).hex()
            item['components'].append(entry)
        report['scenes'].append(item)
        if depth<4:pending.extend((child,depth+1) for child in array(scene+0x230,16))
    report['stable']=all(r.ptr(at)==value for at,value in links)
    if report['stable']:
        fires=[c for s in report['scenes'] for c in s['components'] if c.get('name')=='fx_fire_wood_b__start1.action.effect']
        if len(fires)!=1:raise ValueError('No unique fire for time sample')
        fire=int(fires[0]['runtime'],16);comp=int(fires[0]['address'],16)
        env=r.ptr(r.ptr(g[1]+0x6b52ff0)+0x68);effects=r.ptr(g[1]+0x6b53188)
        report['effect_manager_header']=r.read(effects,64).hex()
        report['fire_flags']=r.read(fire+0x20,4).hex()
        report['fire_mode']=list(r.read(fire+0x70,2))
        report['time_samples']=[]
        for _ in range(40):
            if r.ptr(comp+0x250)!=fire or r.ptr(fire+0x28)!=comp:raise ValueError('Fire replaced during timing')
            report['time_samples'].append({'wall':time.perf_counter(),'fire_time':struct.unpack('<d',r.read(fire+0x170,8))[0],
                'environment':struct.unpack('<5f',r.read(env+0x248,20)),
                'effect_delta':struct.unpack('<4f',r.read(effects+0x18,16))})
            time.sleep(.1)
except (OSError,ValueError,UnicodeError) as e:report['unresolved']=str(e);report['stable']=False
finally:report['bytes_read']=r.bytes_read;r.close()
path=OUT/('campfire-live-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.json')
path.write_text(json.dumps(report,indent=2),encoding='utf8')
print(json.dumps(report))
