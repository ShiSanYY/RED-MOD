"""Read-only camera input/time manager snapshot from verified frame-event paths."""
import json,struct
from datetime import datetime,timezone
from probe_playback_clock import open_session,observe_clock
from probe_running_game import ROOT,Reader
def main():
    g,a=open_session();r=Reader(*g[:3]);root=r.ptr(g[1]+0x6c29790);out={'pid':g[0],'root':hex(root),'objects':[],'read_only':True}
    try:
        for slot in (0x10,0x38):
            obj=r.ptr(root+slot);entry={'slot':hex(slot),'address':hex(obj)}
            try:entry['type']=r.rtti(obj)
            except (OSError,ValueError) as e:entry['type_error']=str(e)
            entry['bytes_60']=r.read(obj+0x60,0xe0).hex()
            if slot==0x38:
                entry['children']=[]
                entry['prefix']=r.read(obj,0x60).hex()
                for off in (0x8,0x10,0x18,0x30,0x38,0x40,0x48,0x50,0x58,0x60,0x68,0x80,0x88):
                    try:
                        ptr=r.ptr(obj+off);kind=r.rtti(ptr)
                        entry['children'].append({'offset':hex(off),'address':hex(ptr),'type':kind,'bytes':r.read(ptr,0x120).hex()})
                    except (OSError,ValueError):pass
                container=r.ptr(obj+0x80)
                entry['container']=[]
                for off in range(0,0x2a0,8):
                    try:
                        ptr=r.ptr(container+off);kind=r.rtti(ptr)
                        entry['container'].append({'offset':hex(off),'address':hex(ptr),'type':kind})
                    except (OSError,ValueError):pass
            if slot==0x10:
                entry['scales']=[{'offset':hex(off),'address':hex(r.ptr(obj+off)),'values':struct.unpack('<5f',r.read(r.ptr(obj+off),20))} for off in (0xcc0,0xcd0)]
            out['objects'].append(entry)
        out['stable']=r.ptr(g[1]+0x6c29790)==root
    finally:r.close()
    out['body']=observe_clock(g,a)
    path=ROOT/'research/runtime_observations'/('camera_time_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    path.write_text(json.dumps(out,indent=2),encoding='utf-8');print(json.dumps({'output':str(path),'objects':out['objects'],'stable':out['stable']},indent=2))
if __name__=='__main__':main()
