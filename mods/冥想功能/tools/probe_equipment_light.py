"""Read only bounded components on the current character scene and its children."""
import json
import struct
from datetime import datetime, timezone
from probe_playback_clock import open_session
from probe_running_game import Reader, ROOT

game, anchor = open_session()
r = Reader(*game[:3])
links = []
def ptr(at):
    value = r.ptr(at); links.append((at, value)); return value
def types(at):
    try:return r.rtti(at) or r.rtti(at+0x28)
    except (OSError, ValueError, UnicodeError):return None
def array(at, maximum):
    address = ptr(at); count = int.from_bytes(r.read(at+8,4),'little')
    if count>maximum:raise ValueError(f'Array bound at {at:x}: {count}')
    return [ptr(address+i*8) for i in range(count)]
try:
    world=ptr(game[1]+anchor);manager=ptr(world+0x30);user=ptr(manager+0x58)
    actor=ptr(user+0xd8);table=ptr(actor+0x68);control=ptr(table+0x40)
    member=ptr(control+0x130);owner=ptr(member);state=ptr(owner+8)
    amap=ptr(state+0x78);rows=ptr(amap+0x58);count=int.from_bytes(r.read(amap+0x60,4),'little')
    if not 0<count<=64:raise ValueError('Attachment bound')
    pool=ptr(game[1]+0x6b4ed70);names=ptr(pool+0x58)
    name_count=int.from_bytes(r.read(pool+0x54,4),'little')
    if not 0<name_count<=0x30000:raise ValueError('Name pool bound')
    lamp=None
    for i in range(count):
        key,_,record=struct.unpack('<IIQ',r.read(rows+i*16,16))
        if key>=name_count:raise ValueError('Attachment name index')
        chars,_,length,_=struct.unpack('<QIHH',r.read(names+key*16,16))
        if not 0<length<=239:raise ValueError('Attachment name length')
        if r.read(chars,length+1)==b'CD_Lantern\0':
            if lamp is not None:raise ValueError('Ambiguous lantern')
            lamp=record
    if lamp is None:raise ValueError('Current lantern missing')
    component=ptr(ptr(lamp+0x28)+8)-0x28
    entity=ptr(ptr(component+0x60)+8)-0x28
    root=ptr(ptr(entity+0x80)+8)-0x28
    if types(root)['type']!='.?AVSceneObjectClient@pa@@':raise ValueError('Unexpected parent')
    children=array(root+0x230,96)
    # Inspect direct character children and the bounded lantern subtree.
    # Preserve each parent relation so unrelated actor effects are not counted
    # as lamp lighting. All access remains PROCESS_VM_READ only.
    lamp_children=[]; pending=[(entity,0)]; visited={root,*children}
    while pending:
        current,depth=pending.pop(0)
        if depth>=4:continue
        for child in array(current+0x230,16):
            if child in visited:continue
            if len(lamp_children)>=24:raise ValueError('Lantern subtree bound')
            visited.add(child);lamp_children.append(child);pending.append((child,depth+1))
    result=[]
    for scene in [root]+children+lamp_children:
        components=array(scene+0x210,64)
        entries=[]
        for c in components:
            vt=r.ptr(c)-game[1]
            entry={'address':hex(c),'vtable':hex(vt),'type':types(c),'prefix':r.read(c,112).hex()}
            if vt==0x5a7b358:
                # 2ECAB30 constructs this effect component; 2EF3080 copies
                # the resource name into +D0 and native parameters into +240.
                name_object=ptr(c+0xd0);characters=ptr(name_object)
                name=bytearray()
                for j in range(192):
                    b=r.read(characters+j,1)
                    if b==b'\0':break
                    if not 32<=b[0]<127:raise ValueError('Effect name is not bounded ASCII')
                    name.extend(b)
                else:raise ValueError('Effect name bound')
                params=ptr(c+0x240)
                runtime=ptr(c+0x250)
                entry.update(effect_name=name.decode('ascii'),parameter_address=hex(params),
                             parameters=r.read(params,0x110).hex() if params else None,
                             runtime_address=hex(runtime),
                             runtime_state=(r.read(runtime,0x200)+r.read(runtime+0x200,0x100)).hex() if runtime else None,
                             effect_state=(r.read(c,0x200)+r.read(c+0x200,0x80)).hex())
            entries.append(entry)
        parent_ref=ptr(scene+0x80)
        parent_sub=ptr(parent_ref+8) if parent_ref else 0
        result.append({'scene':hex(scene),'parent':hex(parent_sub-0x28) if parent_sub else None,
                       'lantern_descendant':scene in lamp_children,
                       'sockets':list(struct.unpack('<II',r.read(scene+0x258,8))),
                       'scene_state':(r.read(scene,0x200)+r.read(scene+0x200,0x80)).hex() if scene in lamp_children else None,
                       'local_transform':r.read(scene+0x1cc,44).hex(),'components':entries})
    stable=all(r.ptr(at)==value for at,value in links)
    out={'pid':game[0],'read_only':True,'actor':hex(actor),'root':hex(root),'lantern':hex(entity),
         'stable_links':stable,'bytes_read':r.bytes_read,'scenes':result}
finally:r.close()
path=ROOT/'research/runtime_observations'/('equipment_light_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
path.write_text(json.dumps(out,indent=2),encoding='utf-8')
print(json.dumps({'output':str(path),'stable':stable,'scenes':len(result),
    'components':[{k:v for k,v in c.items() if k not in ('prefix','effect_state','runtime_state')} for s in result for c in s['components'] if c['vtable']!='0x5a30c48']},indent=2))


