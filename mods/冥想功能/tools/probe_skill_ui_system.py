"""One small read-only survey of the global referenced by skill UI code."""
import json
import struct
from datetime import datetime, timezone
from probe_running_game import ROOT, Reader, inspect, find_game

def main():
    initial=inspect();game=find_game()
    if not game or game[0]!=initial.get('pid'):raise ValueError('Verified game required')
    reader=Reader(*game[:3]);report={'scope':'Uninterpreted UI global links, no invocation','objects':[]}
    checks=[]
    def read(a,n):
        b=reader.read(a,n);checks.append((a,b));return b
    try:
        global_address=game[1]+0x6c297b8
        root=struct.unpack('<Q',read(global_address,8))[0]
        report['global_rva']='0x6c297b8';report['root']=hex(root)
        raw=read(root,512);report['root_bytes']=raw.hex()
        try:report['root_rtti']=reader.rtti(root)
        except (OSError,ValueError,UnicodeError) as exc:report['root_rtti_error']=str(exc)
        for off in range(0,512,8):
            pointer=struct.unpack_from('<Q',raw,off)[0]
            if pointer<0x10000 or pointer>=0x800000000000:continue
            try:
                kind=reader.rtti(pointer)
                item={'offset':hex(off),'address':hex(pointer),'rtti':kind,'bytes':read(pointer,128).hex()}
                if off in (0,0x38,0xa0):
                    childraw=read(pointer,512);item['children']=[];item['survey_bytes']=childraw.hex()
                    for childoff in range(0,512,8):
                        child=struct.unpack_from('<Q',childraw,childoff)[0]
                        if not 0x10000<=child<0x800000000000:continue
                        try:item['children'].append({'offset':hex(childoff),'address':hex(child),'rtti':reader.rtti(child)})
                        except (OSError,ValueError,UnicodeError):pass
                    if off==0x38:
                        # Stage 66: C294D0 -> A578310 destroys a condition at
                        # entry+0 and a name at entry+10. These are phase
                        # definitions, not polymorphic sequence players. The
                        # old 256-byte candidate survey walked beyond the
                        # demonstrated entry fields and must not be reused.
                        item['phase_entries_are_not_players']=True
                        item['player_probe']='probe_sequence_players.py'
                report['objects'].append(item)
            except (OSError,ValueError,UnicodeError):pass
        report['stable']=all(reader.read(a,len(b))==b for a,b in checks)
        report['bytes_read']=reader.bytes_read
    finally:reader.close()
    path=ROOT/'research/runtime_observations'/('skill_ui_system_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'output':str(path),'stable':report['stable'],'bytes_read':report['bytes_read'],'sequences':[o.get('sequence_candidates') for o in report['objects'] if 'sequence_candidates' in o]},indent=2))

if __name__=='__main__':main()
