"""Read active camera entity/components and script modes; never call them."""
import json,struct
from datetime import datetime,timezone
from probe_playback_clock import open_session,observe_clock
from probe_running_game import Reader,ROOT

def main():
    game,anchor=open_session();r=Reader(*game[:3]);out={'pid':game[0],'read_only':True}
    def blob(p,n=0x100):return r.read(p,n).hex()
    try:
        manager=r.ptr(r.ptr(game[1]+0x6c29750));entity=r.ptr(manager+0x40)-0x28
        array=r.ptr(entity+0x210);count=struct.unpack('<I',r.read(entity+0x218,4))[0]
        if count>24:raise ValueError('Component bound exceeded')
        out.update(manager=hex(manager),entity=hex(entity));items=[]
        for i in range(count):
            component=r.ptr(array+i*8)
            if r.ptr(component)!=game[1]+0x54f9880:continue
            script=r.ptr(component+0x340)
            if r.ptr(script)!=game[1]+0x55f06e8:raise ValueError('Camera script type mismatch')
            item={'component':hex(component),'script':hex(script),'prefix':blob(script,0x200),'modes':[]}
            node=r.ptr(script+0x188);seen=set()
            while node and len(seen)<12:
                if node in seen:raise ValueError('Mode cycle')
                seen.add(node);mode=r.ptr(node)
                preset=r.ptr(mode+8)
                item['modes'].append({'node':hex(node),'object':hex(mode),'vtable':hex(r.ptr(mode)-game[1]),'prefix':blob(mode,0x200),'preset':hex(preset),'preset_bytes':blob(preset,0x100)})
                node=r.ptr(node+0x30)
            if node:raise ValueError('Mode bound exceeded')
            items.append(item)
        out['components']=items
    finally:r.close()
    out['body']=observe_clock(game,anchor)
    path=ROOT/'research/runtime_observations'/('player_camera_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    path.write_text(json.dumps(out,indent=2),encoding='utf-8');print(path)
    for item in items:
        for mode in item['modes']:
            print('mode',mode['object'],mode['vtable'],'preset rotation values',struct.unpack_from('<2f',bytes.fromhex(mode['preset_bytes']),0x4c))
if __name__=='__main__':main()
