"""Bounded PROCESS_VM_READ-only equipment and mount discovery for build 2850."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
sys.path.insert(0, str(ROOT/'mods/冥想功能/tools'))
from probe_running_game import Reader, find_game, inspect_actor
import argparse, json, struct, time
from datetime import datetime, timezone

def name(r, key):
    pool=r.ptr(r.base+0x6b52e30)
    limit=int.from_bytes(r.read(pool+0x54,4),'little')
    if not 0<=key<limit<=0x30000: return None
    row=r.read(r.ptr(pool+0x58)+key*16,16)
    chars,_,length=struct.unpack_from('<QIH',row)
    if not 0<length<240:return None
    return r.read(chars,length+1).split(b'\0')[0].decode('ascii','replace')

def weak(r, ref):
    sub=r.ptr(ref+8)
    if r.read(sub+0x15,1)!=b'\0':raise ValueError('dead weak reference')
    return sub-0x28

def scene(r, entity):
    sockets=struct.unpack('<II',r.read(entity+0x258,8))
    parent_ref=r.ptr(entity+0x80)
    return {'entity':hex(entity),'vtable':hex(r.ptr(entity)-r.base),
        'scene_id':r.read(entity+0x200,8).hex(), 'parent_ref':hex(parent_ref),
        'parent':hex(weak(r,parent_ref)) if parent_ref else None,
        'sockets':[name(r,k) for k in sockets], 'socket_keys':list(sockets),
        'inherit':list(r.read(entity+0x1a0,3)),
        'local':struct.unpack('<10f2h',r.read(entity+0x1cc,44)),
        'bounds':struct.unpack('<6f',r.read(entity+0xe0,24))}

def capture(r, survey=False):
    world=r.ptr(r.base+0x6c2d9f0);manager=r.ptr(world+0x30)
    user=r.ptr(manager+0x58);actor=r.ptr(user+0xd8);table=r.ptr(actor+0x68)
    control=r.ptr(table+0x40)
    identity=inspect_actor(r,user,actor)
    if identity['identity']!='Kliff' or not identity['stable']:raise ValueError('not stable Kliff')
    state=r.ptr(r.ptr(r.ptr(control+0x130))+8)-0x28
    amap=r.ptr(state+0xa0);rows=r.ptr(amap+0x58);count=int.from_bytes(r.read(amap+0x60,4),'little')
    if not 0<count<=64:raise ValueError('attachment count')
    out={'actor':hex(actor),'control':hex(control),'root':hex(weak(r,r.ptr(state+0x60))),
        'identity':identity,'attachments':[]}
    for i in range(count):
        key,_,record=struct.unpack('<IIQ',r.read(rows+i*16,16))
        label=name(r,key)
        if not label or not any(x in label for x in ('Weapon','Shield')):continue
        row={'name':label,'record':hex(record),'alternative':hex(r.ptr(record+0x78))}
        try:
            component=weak(r,r.ptr(record+0x28));entity=weak(r,r.ptr(component+0x60))
            row.update(component=hex(component),enabled=r.read(component+0x58,1)[0],
                opacity=struct.unpack('<f',r.read(component+0xf4,4))[0],scene=scene(r,entity))
        except (OSError,ValueError) as e:row['error']=str(e)
        out['attachments'].append(row)
    if survey:
        out['component_headers']=[]
        for c in identity['components']:
            address=int(c['address'],16)
            out['component_headers'].append({'slot':c['slot'],'type':c['rtti']['type'],
                'address':c['address'],'raw':r.read(address,512).hex()})
        out['related']=[]
        for label,address in [('controller',r.ptr(control+0x40)),('model_state',state),('root',weak(r,r.ptr(state+0x60))),('control',control)]:
            raw=b''.join(r.read(address+off,512) for off in range(0,0x600,512))
            typed=[]
            for off in range(0,len(raw),8):
                value=struct.unpack_from('<Q',raw,off)[0]
                if not 0x10000<=value<0x800000000000:continue
                try:kind=r.rtti(value)
                except (ValueError,OSError,UnicodeError):continue
                typed.append({'offset':hex(off),'address':hex(value),'type':kind})
            out['related'].append({'label':label,'address':hex(address),'raw':raw.hex(),'typed':typed})
    if r.ptr(user+0xd8)!=actor or r.ptr(state+0xa0)!=amap:raise ValueError('identity changed')
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument('--label',default='standing')
    p.add_argument('--seconds',type=int,default=1);p.add_argument('--survey',action='store_true');a=p.parse_args()
    if not 1<=a.seconds<=60:raise ValueError('capture duration 1..60 seconds')
    if not a.label.replace('-','').replace('_','').isalnum():raise ValueError('invalid label')
    game=find_game()
    if not game:raise RuntimeError('game not running')
    out=MOD/'research';out.mkdir(exist_ok=True)
    path=out/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+a.label+'.jsonl')
    errors=0
    with path.open('x',encoding='utf8') as f:
        f.write(json.dumps({'header':True,'pid':game[0],'base':hex(game[1]),'read_only':True})+'\n')
        for i in range(a.seconds*5):
            r=Reader(*game[:3])
            try:row=capture(r,a.survey and i==0)
            except (OSError,ValueError) as e:row={'error':str(e)};errors+=1
            finally:r.close()
            row['sample']=i;f.write(json.dumps(row)+'\n');f.flush()
            if i==0: print(json.dumps({'actor':row.get('actor'),'error':row.get('error'),
                'weapons':[x for x in row.get('attachments',[]) if 'TwoHandWeapon' in x['name']]},ensure_ascii=False),flush=True)
            time.sleep(.2)
    print(json.dumps({'output':str(path),'errors':errors,'samples':a.seconds*5}),flush=True)
if __name__=='__main__':main()
