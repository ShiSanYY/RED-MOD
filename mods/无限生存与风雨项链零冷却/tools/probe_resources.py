"""Read-only current-character resource survey; no injection or game calls."""
import hashlib
import json
import struct
from datetime import datetime, timezone
from pathlib import Path
from memory_readonly import Reader, find_game
from static_survey import EXPECTED, ROOT

def observe(game=None, verify=True):
    game = game or find_game()
    if not game:
        return {'status':'not_running','read_only':True}
    if verify and hashlib.sha256(Path(game[3]).read_bytes()).hexdigest() != EXPECTED:
        raise ValueError('Unsupported game file')
    reader = Reader(*game[:3])
    links=[]
    def ptr(at):
        value=reader.ptr(at); links.append((at,value)); return value
    def kind(at):
        try:return reader.rtti(at)
        except (ValueError,OSError,UnicodeError):return None
    report={'pid':game[0],'read_only':True,'status':'candidates_only','sha256':EXPECTED}
    try:
        world=ptr(game[1]+0x6c29760); manager=ptr(world+0x30); user=ptr(manager+0x58); actor=ptr(user+0xd8)
        if reader.rtti(user)['type']!='.?AVClientUserActor@pa@@':raise ValueError('User identity changed')
        if reader.rtti(actor)['type']!='.?AVClientChildOnlyInGameActor@pa@@':raise ValueError('Controlled actor identity changed')
        table=ptr(actor+0x68)
        report.update(actor=hex(actor),user=hex(user),components=[],actor_prefix=reader.read(actor,128).hex())
        for slot in range(64):
            component=ptr(table+slot*8)
            if component<0x10000:continue
            info=kind(component)
            if info:
                report['components'].append({'slot':slot,'address':hex(component),'rtti':info,'prefix':reader.read(component,128).hex()})
        # Historical component RTTI and static actor->68->20 agree on slot 4.
        # Require type and reciprocal link again in the current process.
        report['resource_candidates']=[]
        try:
            marker=ptr(table+0x20)
            if reader.rtti(marker)['type']!='.?AVClientStatusActorComponent@pa@@':raise ValueError('Status component type changed')
            root=ptr(marker+0x18)
            if ptr(root)!=marker:raise ValueError('Stat root reciprocal link mismatch')
            health=ptr(root+0x58)
            report.update(marker=hex(marker),stat_root=hex(root),health_candidate=hex(health),root_prefix=reader.read(root,128).hex())
            count=struct.unpack('<I',reader.read(root+0x60,4))[0]
            if not 1<=count<=64:raise ValueError('Resource count outside bound')
            for index in range(count):
                entry=health+index*0x90; raw=reader.read(entry,0x30)
                stat_type=struct.unpack_from('<i',raw)[0]
                current=struct.unpack_from('<q',raw,8)[0]; maximum=struct.unpack_from('<q',raw,0x18)[0]
                report['resource_candidates'].append({'index':index,'address':hex(entry),'type':stat_type,'current':current,'maximum':maximum,'prefix':raw.hex()})
        except (OSError,ValueError) as exc:report['resource_chain_error']=str(exc)
        report['equipment_candidates']=[]
        try:
            equip=ptr(table+7*8)
            if reader.rtti(equip)['type']!='.?AVClientEquipSlotActorComponent@pa@@':raise ValueError('Equipment component changed')
            container=ptr(equip+0x90); records=ptr(container+8)
            count=struct.unpack('<I',reader.read(container+0x10,4))[0]
            if not 1<=count<=128:raise ValueError('Equipment record count outside bound')
            for i in range(count):
                at=records+i*0xd0;raw=reader.read(at,0xd0)
                row=struct.unpack_from('<H',raw,8)[0]
                report['equipment_candidates'].append({'index':i,'address':hex(at),'item_table_row_candidate':row,
                    'rain_necklace_row_match':row==3659,'slot_candidate':struct.unpack_from('<H',raw,0xc8)[0],
                    'cooldown_candidate':raw[0x28:0x40].hex(),'raw':raw.hex()})
            if struct.unpack('<I',reader.read(container+0x10,4))[0]!=count:raise ValueError('Equipment count changed')
        except (OSError,ValueError) as exc:report['equipment_chain_error']=str(exc)
        report['stable']=all(reader.ptr(at)==value for at,value in links)
        report['bytes_read']=reader.bytes_read
    finally:reader.close()
    return report

if __name__=='__main__':
    try:result=observe()
    except Exception as exc:result={'status':'unavailable','read_only':True,'error':str(exc)}
    result['utc']=datetime.now(timezone.utc).isoformat()
    folder=ROOT/'research/runtime';folder.mkdir(exist_ok=True)
    output=folder/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'output':str(output),**{k:v for k,v in result.items() if k not in ('components','actor_prefix','equipment_candidates')}},ensure_ascii=False,indent=2))
