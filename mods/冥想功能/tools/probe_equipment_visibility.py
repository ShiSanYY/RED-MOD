"""Read-only live enabled/opacity fields for the seven known equipment models."""
import json, struct
from datetime import datetime, timezone
from pathlib import Path
from probe_playback_clock import open_session
from probe_running_game import Reader, ROOT

game, anchor = open_session()
r = Reader(*game[:3])
try:
    world=r.ptr(game[1]+anchor); actors=r.ptr(world+0x30); user=r.ptr(actors+0x58); actor=r.ptr(user+0xd8)
    control=r.ptr(r.ptr(actor+0x68)+0x40); state=r.ptr(r.ptr(r.ptr(control+0x130))+8)-0x28
    amap=r.ptr(state+0xa0); rows=r.ptr(amap+0x58); count=int.from_bytes(r.read(amap+0x60,4),'little')
    pool=r.ptr(game[1]+0x6b4ed70); strings=r.ptr(pool+0x58); limit=int.from_bytes(r.read(pool+0x54,4),'little')
    if not 0<count<=64 or not 0<limit<=0x30000:raise ValueError('Map bound')
    names={'CD_MainWeapon_Sword_R','CD_MainWeapon_Sword_IN_R','CD_TwoHandWeapon_Sword','CD_TwoHandWeapon_Sword_IN','CD_MainWeapon_Shield_L','CD_Lantern','CD_Lantern_Ring'}
    items=[]
    for i in range(count):
        key,_,record=struct.unpack('<IIQ',r.read(rows+i*16,16))
        if key>=limit:raise ValueError('Name bound')
        chars,_,length=struct.unpack_from('<QIH',r.read(strings+key*16,16))
        if not 0<length<240:raise ValueError('Name length')
        name=r.read(chars,length+1)
        if name[-1]:raise ValueError('Name terminator')
        name=name[:-1].decode('ascii')
        if name not in names:continue
        ref=r.ptr(record+0x28); component=r.ptr(ref+8)-0x28
        if r.ptr(component)!=game[1]+0x5a30c48 or r.read(component+0x3d,1)!=b'\0':raise ValueError('Component identity')
        entity=r.ptr(r.ptr(component+0x60)+8)-0x28
        if r.ptr(entity)!=game[1]+0x546c4b0:raise ValueError('Scene identity')
        items.append({'name':name,'record':hex(record),'component':hex(component),'entity':hex(entity),
                      'enabled':r.read(component+0x58,1)[0], 'opacity':struct.unpack('<f',r.read(component+0xf4,4))[0],
                      'scene_flags':r.read(entity+0xfd,2).hex(), 'component_flags':r.read(component+0x18,4).hex(),
                      'record_scene_ref':hex(r.ptr(record+0x38)),
                      'render_callbacks':{hex(off):hex(r.ptr(game[1]+0x5a30c48+off)-game[1]) for off in (0x2e8,0x2f0)}})
        if r.ptr(ref+8)!=component+0x28:raise ValueError('Replaced component')
    if r.ptr(user+0xd8)!=actor:raise ValueError('Actor changed')
    out={'pid':game[0],'read_only':True,'actor':hex(actor),'models':items}
finally:r.close()
path=ROOT/'research/runtime_observations'/('equipment_visibility_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
path.write_text(json.dumps(out,indent=2),encoding='utf-8')
print(json.dumps({'output':str(path),**out},indent=2))
