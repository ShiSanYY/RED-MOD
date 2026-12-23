"""Read-only UI context pointers from getter RVA 0x3D807B0."""
import json
import struct
from datetime import datetime, timezone
from probe_running_game import ROOT,Reader,inspect,find_game
def main():
    initial=inspect();game=find_game()
    if not game or game[0]!=initial.get('pid'):raise ValueError('Verified game required')
    reader=Reader(*game[:3]);checks=[];out={'scope':'Three UI context candidates; no invocation','contexts':[]}
    def read(a,n):
        b=reader.read(a,n);checks.append((a,b));return b
    def ptr(a):return struct.unpack('<Q',read(a,8))[0]
    try:
        system=ptr(game[1]+0x6b50be8);array=ptr(system+0x78)
        for i in range(3):
            context=ptr(array+8*i);entry={'index':i,'address':hex(context)}
            if context:
                try:entry['rtti']=reader.rtti(context)
                except (OSError,ValueError,UnicodeError) as exc:entry['rtti_error']=str(exc)
                entry['prefix']=read(context,256).hex()
                entry['registry_region']=read(context+0x311d0,256).hex()
                memberraw=read(context+0x31000,512);entry['typed_members']=[]
                for offset in range(0,512,8):
                    child=struct.unpack_from('<Q',memberraw,offset)[0]
                    if not 0x10000<=child<0x800000000000:continue
                    try:entry['typed_members'].append({'offset':hex(0x31000+offset),'address':hex(child),'rtti':reader.rtti(child),'bytes':read(child,128).hex()})
                    except (OSError,ValueError,UnicodeError):pass
            out['contexts'].append(entry)
        out['stable']=all(reader.read(a,len(b))==b for a,b in checks);out['bytes_read']=reader.bytes_read
    finally:reader.close()
    path=ROOT/'research/runtime_observations'/('ui_contexts_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    path.write_text(json.dumps(out,indent=2),encoding='utf-8');print(json.dumps({'output':str(path),'stable':out['stable'],'types':[{k:v for k,v in e.items() if k not in ('prefix','registry_region')} for e in out['contexts']]},indent=2))
if __name__=='__main__':main()
