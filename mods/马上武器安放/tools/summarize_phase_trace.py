"""Decode 0.2.5 read-only event/frame phase records. Does not access a process."""
import argparse
import collections
import json
import struct
from pathlib import Path

PHASES={1:'before_restore',2:'after_restore',3:'after_native_frame',4:'after_placement',
        5:'before_socket_event',6:'after_socket_event',7:'after_event_placement'}

def decode(data):
    if len(data)>300000*96:raise ValueError('file exceeds capture cap')
    counts=collections.Counter();changes=[];previous={};events=set()
    for offset in range(0,len(data)-95,96):
        tick,frame,tag,entity,sockets,flags=struct.unpack_from('<6Q',data,offset)
        index=tag>>32;phase=tag&0xffffffff;mesh=phase>=16
        phase=phase-16 if mesh else phase
        if phase not in PHASES or index>1:raise ValueError('unknown phase/index')
        values=struct.unpack_from('<10f2h',data,offset+48)
        key=(index,phase,mesh);raw=data[offset+24:offset+92]
        counts[f'{index}:{"mesh" if mesh else "scene"}:{PHASES[phase]}']+=1
        if phase in (5,6):events.add(frame)
        if previous.get(key)!=raw:
            changes.append({'frame':frame,'tick_ms':tick,'model':index,'layer':'mesh' if mesh else 'scene',
                'phase':PHASES[phase],'entity':hex(entity),'socket_keys':[sockets&0xffffffff,sockets>>32],
                'inherit':[(flags>>n)&255 for n in (0,8,16)],'scale':values[:3],
                'rotation':values[3:7],'position':values[7:10],'tile':values[10:]})
        previous[key]=raw
    return {'records':len(data)//96,'tail_bytes':len(data)%96,'at_cap':len(data)//96==300000,
        'counts':dict(counts),'socket_event_frames':sorted(events),'changes':changes,
        'world_space':False,'render_submission_observed':False,
        'limits':'Local scene/mesh transforms; unchanged records omitted only from changes. Check runtime dropped/other_thread counters. Mesh tile is zero padding, not world tile.'}

def main():
    p=argparse.ArgumentParser();p.add_argument('path',type=Path,nargs='?');p.add_argument('--self-test',action='store_true');a=p.parse_args()
    if a.self_test:
        raw=struct.pack('<6Q10f2h4x',10,20,5,0x12345,3|(4<<32),0x10101,1,1,1,0,0,0,1,.5,2,-3,-1,2)
        r=decode(raw+raw+b'\0');assert r['records']==2 and r['tail_bytes']==1 and len(r['changes'])==1
        assert r['socket_event_frames']==[20] and r['changes'][0]['position']==(.5,2.,-3.) and r['changes'][0]['tile']==(-1,2)
        assert decode(b'')['records']==0
        try:decode(struct.pack('<6Q',0,0,99,0,0,0)+bytes(48))
        except ValueError:pass
        else:raise AssertionError('bad phase accepted')
        print('PASS phase decoder: binary layout, repeated records, signed tiles, partial tail, empty/unknown records')
    if a.path:
        out=a.path.with_suffix('.summary.json');result=decode(a.path.read_bytes())
        out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
        print(json.dumps({k:v for k,v in result.items() if k!='changes'},ensure_ascii=False));print(out)
    if not a.self_test and not a.path:p.error('path or --self-test required')

if __name__=='__main__':main()
