"""VM_READ-only, bounded equipment snapshot. Never overwrite the first capture."""
import sys, json, struct, hashlib
from pathlib import Path
from datetime import datetime, timezone
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent/'无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader, find_game, inspect_actor

def main():
    game = find_game()
    if game is None: raise RuntimeError('Game must already be running')
    digest = hashlib.sha256(Path(game[3]).read_bytes()).hexdigest()
    if digest != 'bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e':
        raise RuntimeError('Unverified executable; refusing known-build offsets')
    r = Reader(*game[:3])
    out = dict(timestamp=datetime.now(timezone.utc).isoformat(), pid=game[0], sha256=digest,
               read_only=True, layouts=[], status='unverified_capture')
    try:
        world=r.ptr(game[1]+0x6c2d9f0);manager=r.ptr(world+0x30);user=r.ptr(manager+0x58);actor=r.ptr(user+0xd8)
        out['actor']=inspect_actor(r,user,actor)
        if not out['actor']['stable']:raise RuntimeError('Unstable actor')
        comps=[c for c in out['actor']['components'] if c['rtti']['type']=='.?AVClientEquipSlotActorComponent@pa@@']
        if len(comps)!=1:raise RuntimeError('Expected one equipment component')
        comp=int(comps[0]['address'],16)
        out['component_header']=r.read(comp,0xb0).hex()
        for offset in (0x88,0x90):
            for stride in (0xc8,0xd0):
                attempt={'container_offset':hex(offset),'stride':hex(stride),'entries':[]}
                try:
                    container=r.ptr(comp+offset);arr=r.ptr(container+8);count=struct.unpack('<I',r.read(container+16,4))[0]
                    if not 1<=count<=32:raise ValueError('Invalid bounded count')
                    def read_block():return b''.join(r.read(arr+i*stride,stride) for i in range(count))
                    block=read_block()
                    for i in range(count):
                        raw=block[i*stride:(i+1)*stride]
                        item=struct.unpack_from('<H',raw,8)[0];tag=struct.unpack_from('<h',raw,stride-8)[0]
                        entry={'item_id':item,'tag':tag,'raw':raw.hex()}
                        if tag==3 and item not in (0,65535):
                            entry['dye_candidates']=[]
                            for v in (0x70,0x78):
                                ptr,n,cap=struct.unpack_from('<QII',raw,v)
                                dye={'offset':hex(v),'count':n,'capacity':cap}
                                if 0<=n<=16 and n<=cap<=64:
                                    data=r.read(ptr,n*16) if n else b''
                                    dye['raw']=data.hex()
                                    dye['records']=[dict(group_hash=hex(struct.unpack_from('<I',data,j)[0]),material_id=struct.unpack_from('<H',data,j+4)[0],channel=data[j+6],rgb=list(data[j+7:j+10]),repair_byte=data[j+11]) for j in range(0,len(data),16)]
                                entry['dye_candidates'].append(dye)
                        attempt['entries'].append(entry)
                    attempt['stable']=read_block()==block and r.ptr(container+8)==arr and r.ptr(user+0xd8)==actor
                    attempt['plausible']=all(0<=e['tag']<=32 and e['item_id'] not in (0,65535) for e in attempt['entries'])
                except (OSError,ValueError) as exc:attempt['error']=str(exc)
                out['layouts'].append(attempt)
    finally:r.close()
    folder=ROOT/'research/current-helmet';folder.mkdir(parents=True,exist_ok=True)
    path=folder/('capture-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    with path.open('x',encoding='utf-8') as f:json.dump(out,f,ensure_ascii=False,indent=2)
    print(json.dumps({'path':str(path),'identity':out['actor']['identity'],'layouts':[{k:v for k,v in x.items() if k!='entries'}|{'items':[(e['tag'],e['item_id']) for e in x['entries']],'helmets':[e for e in x['entries'] if e['tag']==3]} for x in out['layouts']]},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
