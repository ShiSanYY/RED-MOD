"""Bounded VM_READ-only snapshot. No game calls, writes, hooks or input."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib
import json
import struct
from probe_running_game import Reader,find_game

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/speed-effects-2850'
def observe():
    try:game=find_game()
    except OSError as e:return {'available':False,'reason':str(e),'read_only':True}
    if not game:return {'available':False,'reason':'No running game','read_only':True}
    if hashlib.sha256(Path(game[3]).read_bytes()).hexdigest()!='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e':raise ValueError('Wrong game version')
    r=Reader(*game[:3]);links=[]
    def ptr(at):
        value=r.ptr(at);links.append((at,value));return value
    report={'available':True,'pid':game[0],'read_only':True}
    try:
        world=ptr(game[1]+0x6c2d9f0);manager=ptr(world+0x30);user=ptr(manager+0x58);actor=ptr(user+0xd8)
        report['actor']=hex(actor);report['actor_type']=r.rtti(actor)
        if report['actor_type']['type']!='.?AVClientChildOnlyInGameActor@pa@@':raise ValueError('Player not loaded')
        table=ptr(actor+0x68);component=ptr(table+0x60)
        report['component_type']=r.rtti(component)
        if 'Effect' not in report['component_type']['type'] or ptr(component+8)!=actor:raise ValueError('Wrong effect component')
        report['component']=hex(component);report['groups']=[]
        for offset,stride in [(0x20,0x88),(0x60,0x1e0),(0x80,0x18)]:
            rows=ptr(component+offset);count=struct.unpack('<I',r.read(component+offset+8,4))[0]
            if count>32:raise ValueError('Too many effect rows for bounded observation')
            group={'offset':hex(offset),'count':count,'stride':stride,'items':[]}
            for i in range(count):
                at=rows+i*stride;raw=r.read(at,stride)
                item={'address':hex(at),'raw':raw.hex()}
                if stride==0x88:
                    item['references']=[]
                    for off in [0,8]:
                        value=struct.unpack_from('<Q',raw,off)[0]
                        ref={'offset':off,'address':hex(value)}
                        try:
                            ref['raw']=r.read(value,128).hex()
                            try:ref['type']=r.rtti(value)
                            except (OSError,ValueError,UnicodeError):pass
                            try:
                                obj=r.ptr(value+8)
                                kind=r.rtti(obj)
                                ref['object']={'address':hex(obj),'type':kind,'raw':r.read(obj,128).hex()}
                                complete=obj-kind['subobject_offset']
                                ref['object']['complete']=hex(complete)
                                ref['object']['complete_raw']=r.read(complete,512).hex()
                                extra=r.read(complete+512,0xb8)
                                ref['object']['extra_raw']=extra.hex()
                                ref['object']['typed_fields']=[]
                                raw_object=bytes.fromhex(ref['object']['complete_raw'])+extra
                                for field in range(0x40,0x2b8,8):
                                    child=struct.unpack_from('<Q',raw_object,field)[0]
                                    if not 0x100000000<child<0x800000000000 or child%8:continue
                                    try:
                                        childtype=r.rtti(child)
                                        ref['object']['typed_fields'].append({'offset':hex(field),'address':hex(child),'type':childtype})
                                    except (OSError,ValueError,UnicodeError):pass
                                components=ptr(complete+0x210)
                                count=struct.unpack('<I',r.read(complete+0x218,4))[0]
                                if count>16:raise ValueError('Scene component bound')
                                ref['object']['components']=[]
                                for ci in range(count):
                                    c=ptr(components+ci*8)
                                    component_info={'address':hex(c),'vtable':hex(r.ptr(c)-game[1])}
                                    try:
                                        wrapper=r.ptr(c+0xd0);chars=r.ptr(wrapper)
                                        name=r.read(chars,160).split(b'\0')[0]
                                        if name and all(32<=v<127 for v in name):
                                            component_info['name_candidate']=name.decode('ascii')
                                            runtime=r.ptr(c+0x250);params=r.ptr(c+0x240)
                                            component_info['runtime']=hex(runtime)
                                            component_info['params']=hex(params)
                                            if params:component_info['params_raw']=r.read(params,0x110).hex()
                                            if runtime:component_info['runtime_raw']=(r.read(runtime,512)+r.read(runtime+512,256)).hex()
                                    except (OSError,ValueError):pass
                                    ref['object']['components'].append(component_info)
                            except (OSError,ValueError,UnicodeError):pass
                            for suboff in [0,8]:
                                try:
                                    chars=r.ptr(value+suboff)
                                    text=r.read(chars,128).split(b'\0')[0]
                                    if text and all(32<=x<127 for x in text):ref[f'text_{suboff}']=text.decode('ascii')
                                except (OSError,ValueError):pass
                        except (OSError,ValueError) as e:ref['unresolved']=str(e)
                        item['references'].append(ref)
                if stride==0x1e0:
                    try:
                        wrapper=r.ptr(at+0xb0);chars=r.ptr(wrapper)
                        item['name_candidate']=r.read(chars,128).split(b'\0')[0].decode('ascii')
                    except (OSError,ValueError,UnicodeError) as e:item['name_unresolved']=str(e)
                group['items'].append(item)
            report['groups'].append(group)
        engine=ptr(game[1]+0x6b52ff0);env=ptr(engine+0x68)
        report['environment']={'address':hex(env),'vtable_rva':hex(r.ptr(env)-game[1]),
                               'clocks':{hex(o):struct.unpack('<f',r.read(env+o,4))[0] for o in [0x248,0x250,0x254,0x258,0x3c0]}}
        report['stable']=all(r.ptr(at)==value for at,value in links)
    except (OSError,ValueError,UnicodeError) as e:
        report['unresolved']=str(e);report['stable']=False
    finally:report['bytes_read']=r.bytes_read;r.close()
    return report
if __name__=='__main__':
    result=observe();OUT.mkdir(exist_ok=True)
    path=OUT/('live-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.json')
    path.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf8')
    print(json.dumps(result,ensure_ascii=True))
