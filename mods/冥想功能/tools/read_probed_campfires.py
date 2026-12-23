"""Read current identities of native actors already captured by the probe."""
import json
import math
import struct
from pathlib import Path
from probe_running_game import Reader, find_game

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/campfire-update'


def pos(r, table):
    tf=r.ptr(table+0x1a0)
    raw=r.read(tf+0x98,44)
    x,y,z,tx,tz=struct.unpack_from('<3f2h',raw,28)
    return [x+1000*tx,y,z+1000*tz]


def main():
    game=find_game()
    if not game:raise ValueError('No game')
    logs=[*OUT.glob(f'native-probe-{game[0]}-*.jsonl'),*OUT.glob(f'native-probe-v2-{game[0]}-*.jsonl')]
    if len(logs)!=1:raise ValueError('Expected one current process log')
    rows=[]
    for line in logs[0].read_text().splitlines():
        try:row=json.loads(line)
        except json.JSONDecodeError:continue
        if 'sample' in row and row.get('kind',0)==0:rows.append(row)
    r=Reader(*game[:3])
    try:
        world=r.ptr(game[1]+0x6c2d9f0);user=r.ptr(r.ptr(world+0x30)+0x58)
        actor=r.ptr(user+0xd8);player=pos(r,r.ptr(actor+0x68))
    finally:r.close()
    output={'pid':game[0],'player':player,'source':logs[0].name,'nearby':[],'examined':0,'stale':0}
    for row in rows[:2048]:
        r=Reader(*game[:3])
        try:
            obj=int(row['actor'],16);old=bytes.fromhex(row['actor_bytes'])
            if r.read(obj+0x60,4)!=old[0x60:0x64] or r.ptr(obj)!=game[1]+0x5477468:
                output['stale']+=1;continue
            table=r.ptr(obj+0x68);where=pos(r,table);distance=math.dist(where,player)
            output['examined']+=1
            if not math.isfinite(distance) or distance>12:continue
            component=r.ptr(table+0x30)
            item={'sample':row['sample'],'actor':hex(obj),'position':where,'distance':distance,
                  'component':hex(component),'type':r.rtti(component),'fields':[]}
            raw=b''.join(r.read(component+off,256) for off in (0,256))
            item['raw']=raw.hex()
            for off in range(0,512,8):
                pointer=struct.unpack_from('<Q',raw,off)[0]
                if not 0x10000<=pointer<0x800000000000:continue
                try:
                    data=r.read(pointer,128)
                    field={'offset':hex(off),'pointer':hex(pointer),'raw':data.hex()}
                    try:field['rtti']=r.rtti(pointer)
                    except (OSError,ValueError,UnicodeError):pass
                    item['fields'].append(field)
                except (OSError,ValueError):pass
            output['nearby'].append(item)
        except (OSError,ValueError,UnicodeError):output['stale']+=1
        finally:r.close()
    target=OUT/f'probed-live-{game[0]}.json'
    target.write_text(json.dumps(output,indent=2),encoding='utf8')
    print(json.dumps({**{k:v for k,v in output.items() if k!='nearby'},'nearby':[{k:v for k,v in x.items() if k not in ('fields','raw')} for x in output['nearby']]}))


if __name__=='__main__':main()
