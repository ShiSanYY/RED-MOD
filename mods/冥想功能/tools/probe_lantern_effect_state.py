"""VM_READ-only bounded survey of the current player's effect component."""
import json,struct
from datetime import datetime,timezone
from probe_playback_clock import open_session
from probe_running_game import Reader,ROOT

game,anchor=open_session();r=Reader(*game[:3]);links=[]
def ptr(at):
    value=r.ptr(at);links.append((at,value));return value
try:
    world=ptr(game[1]+anchor);manager=ptr(world+0x30);user=ptr(manager+0x58);actor=ptr(user+0xd8);table=ptr(actor+0x68)
    # Original effect caller 44FA30/44FA41 resolves actor table +60. Do not
    # scan beyond the known component slots into unrelated table data.
    slot=12;c=ptr(table+0x60)
    if r.ptr(c)!=game[1]+0x5470e48:raise ValueError('Unexpected current effect component')
    if ptr(c+8)!=actor:raise ValueError('Foreign effect component')
    header=r.read(c,512);groups=[]
    for offset,stride in [(0x20,0x88),(0x60,0x1e0),(0x80,0x18)]:
        rows=ptr(c+offset);count=int.from_bytes(r.read(c+offset+8,4),'little')
        if count>64:raise ValueError('Effect count bound')
        items=[]
        for i in range(count):
            at=rows+i*stride;raw=r.read(at,stride)
            items.append({'address':hex(at),'raw':raw.hex()})
        groups.append({'offset':hex(offset),'rows':hex(rows),'count':count,'stride':stride,'items':items})
    # The original actor-effect creation path 4530F1 -> 747790 resolves this
    # manager and delegates to its +30 interface. Read method addresses only.
    service=ptr(game[1]+0x6c29788);manager=ptr(service+0x98);interface=ptr(manager+0x30);vtable=ptr(interface)
    methods={hex(off):hex(ptr(vtable+off)-game[1]) for off in [0x78,0x80,0x88,0x90,0x98,0xa0]}
    result={'pid':game[0],'read_only':True,'actor':hex(actor),'slot':slot,'component':hex(c),
            'header':header.hex(),'groups':groups,'manager':{'address':hex(manager),'interface':hex(interface),
            'vtable':hex(vtable-game[1]),'methods':methods},
            'stable':all(r.ptr(at)==v for at,v in links),'bytes':r.bytes_read}
finally:r.close()
path=ROOT/'research/runtime_observations'/('lantern_effect_state_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
path.write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps({'output':str(path),'component':result['component'],'stable':result['stable'],
                  'counts':[(x['offset'],x['count']) for x in result['groups']], 'manager':result['manager']}))
