"""Read only the stopped handoff's own DLL data, bounded to its .data section.

No writes, hooks, symbol downloads, debugger attachments or native calls.
Uses the original build hash and compiler-checked layout, and unique immutable
identity plus exact known deadline to identify the retained diagnostic state.
"""
import json
import struct
from datetime import datetime,timezone
import pefile
from load_native_trial import modules,sha
from probe_playback_clock import open_session
from probe_running_game import ROOT,Reader

BUILD=ROOT/'build/sequence-sit-trial'
EXPECTED='44c8913bab09c29e4c6203473b59b488fcfa0891a8c72cf09f7c4426959a55bb'


def observe():
    dll=BUILD/'SequenceFullTrial.dll'
    if sha(dll)!=EXPECTED:raise ValueError('Only the original stopped candidate is supported')
    evidence=json.loads((BUILD/'trial-1788841715084017900.json').read_text())
    game,anchor=open_session()
    if game[0]!=evidence['pid']:raise ValueError('Original trial process ended')
    mapped=[m for m in modules(game[0]) if m['path'].resolve()==dll.resolve()]
    if len(mapped)!=1:raise ValueError('Exact candidate is not mapped')
    request=next(r for r in evidence['events'] if r['event']=='native_request_returned')
    armed=next(r for r in evidence['events'] if r['event']=='sit_handoff_armed')
    reader=Reader(*game[:3])
    try:
        world=reader.ptr(game[1]+anchor)
        actors=reader.ptr(world+0x30);user=reader.ptr(actors+0x58);actor=reader.ptr(user+0xd8)
        table=reader.ptr(actor+0x68);component=reader.ptr(table+21*8);manager=reader.ptr(component+0x18)
        root=reader.ptr(game[1]+0x6c297b0);system=reader.ptr(root+0x120)
        handle=struct.unpack('<I',reader.read(actor+0x60,4))[0]
        if (actor,manager,system)!=tuple(int(request[k],16) for k in ('actor','manager','system')):
            raise ValueError('Current trial owner changed')
        pe=pefile.PE(str(dll),fast_load=True)
        data=[s for s in pe.sections if s.Name.rstrip(b'\0')==b'.data']
        if len(data)!=1 or not 64<=data[0].Misc_VirtualSize<=30000:raise ValueError('Unexpected own .data bounds')
        start=mapped[0]['base']+data[0].VirtualAddress;size=data[0].Misc_VirtualSize
        raw=b''.join(reader.read(start+i,min(512,size-i)) for i in range(0,size,512))
        pattern=struct.pack('<QQQQI',actor,world,manager,system,handle)
        candidates=[]
        for offset in range(8,len(raw)-55,8):
            if raw[offset:offset+len(pattern)]!=pattern:continue
            record=raw[offset-8:offset-8+64]
            state=struct.unpack_from('<I',record,0)[0]
            deadline,attempts,channels=struct.unpack_from('<QII',record,48)
            if state!=4 or deadline!=armed['tick']+10000:continue
            if reader.read(start+offset-8,64)!=record:raise ValueError('Own terminal record changed')
            candidates.append({'rva':hex(start+offset-8-mapped[0]['base']),'state':state,
                               'deadline':deadline,'attempts':attempts,'channels':channels,'bytes':record.hex()})
        if len(candidates)!=1:raise ValueError('Own terminal state is not unique')
        if reader.ptr(game[1]+anchor)!=world or reader.ptr(user+0xd8)!=actor:
            raise ValueError('World changed during observation')
        return {'pid':game[0],'dll_sha256':EXPECTED,'candidate':candidates[0],
                'identity_unique':True,'links_stable':True,'bytes_read':reader.bytes_read,
                'function_called':False,'debugger_started':False,'memory_written':False}
    finally:reader.close()


if __name__=='__main__':
    report=observe()
    path=BUILD/('terminal-state-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'report':str(path),**report},indent=2))
