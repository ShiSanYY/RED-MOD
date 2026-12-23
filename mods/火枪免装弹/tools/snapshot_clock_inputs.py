"""Read only the eight already identified reload clock inputs; no game writes."""
import json,struct,sys
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT.parent/'冥想功能/tools'))
from probe_running_game import find_game,Reader

def main():
    game=find_game()
    if not game:raise ValueError('Game not running')
    r=Reader(*game[:3])
    try:
        world=r.ptr(game[1]+0x6c29760);manager=r.ptr(world+0x30);user=r.ptr(manager+0x58);actor=r.ptr(user+0xd8)
        components=r.ptr(actor+0x68);controller=r.ptr(components+64);control=r.ptr(controller+0xe8);holder=r.ptr(control+0x88);slot=r.ptr(holder+0x88)
        package=r.ptr(slot);name=r.read(r.ptr(r.ptr(package+0x18)),128).split(b'\0')[0].decode('ascii')
        if name!='upperaction/1_pc/2_phw/sub_pistol_upper':raise ValueError(name)
        table=r.ptr(package+0x238);count=struct.unpack('<I',r.read(package+0x240,4))[0]
        if count!=868:raise ValueError('Unexpected table count')
        rows=[]
        for i,anim in enumerate([336,337,336,337,338,339,338,339],615):
            state=r.ptr(table+i*8);owner=r.ptr(state+0x10);config=r.ptr(state+0x38);data=r.ptr(state+0x48)
            if owner!=package:raise ValueError('Owner mismatch')
            raw=r.read(config,0xa0)
            if struct.unpack_from('<HH',raw,0x90)!=(anim,anim):raise ValueError('Animation mismatch')
            offset=struct.unpack_from('<H',raw,0x6c)[0];n=raw[0x6e]
            if n>32:raise ValueError('Segment count outside bounded capture')
            segments=r.read(data+offset,n*16) if n else b''
            scale=r.read(owner+0x27c,4)
            rows.append(dict(index=i,animation=anim,config_hex=raw.hex(),segments_hex=segments.hex(),segment_count=n,segment_offset=offset,owner_scale_hex=scale.hex(),owner_scale=struct.unpack('<f',scale)[0]))
            if r.ptr(table+i*8)!=state or r.read(config,len(raw))!=raw:raise ValueError('Changed during snapshot')
        if r.ptr(user+0xd8)!=actor or r.ptr(slot)!=package:raise ValueError('Player association changed')
    finally:r.close()
    out=ROOT/'research/runtime_observations'/('clock_inputs_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    out.write_text(json.dumps(dict(pid=game[0],chart=name,entries=rows),indent=2),encoding='utf-8')
    print(str(out))
    print(json.dumps([{k:v for k,v in x.items() if k not in ('config_hex',)} for x in rows],indent=2))

if __name__=='__main__':main()
