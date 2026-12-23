"""Bounded read-only client actor registry and nearby mount candidates."""
from probe_mount import *
def main():
    g=find_game();r=Reader(*g[:3]);out={'pid':g[0],'read_only':True,'actors':[]}
    try:
        manager=r.ptr(r.ptr(g[1]+0x6c2dd58)+8)
        buckets,used=struct.unpack('<II',r.read(manager+0x98,8))
        if not 0<buckets<=1000 or not 0<used<=5000:
            out.update(manager=hex(manager),manager_type=r.rtti(manager),raw=r.read(manager,512).hex())
            user=r.ptr(manager+0x58);player=r.ptr(user+0xd8)
            hierarchy=r.ptr(r.ptr(player+0x68)+55*8)
            parent_id=int.from_bytes(r.read(hierarchy+0x1c,4),'little')
            out['parent_id']=hex(parent_id);out['candidates']=[]
            for off in (0x40,0x128,0x138,0x148,0x158,0x168,0x198,0x1a8):
                r.bytes_read=0
                array=r.ptr(manager+off)
                for index in (parent_id&0xfffff,0,1,2,3):
                    try:
                        candidate=r.ptr(array+index*8);kind=r.rtti(candidate)
                        item={'offset':hex(off),'index':index,'address':hex(candidate),'type':kind,
                            'raw':r.read(candidate,256).hex()}
                        out['candidates'].append(item)
                        if kind['type'].endswith('Actor@pa@@'):
                            at=r.ptr(candidate+0x68);control=r.ptr(at+0x40)
                            item['components']=[{'slot':slot,'address':hex(r.ptr(at+slot*8)),
                                'raw':r.read(r.ptr(at+slot*8),512).hex()} for slot in (8,9,52,55) if r.ptr(at+slot*8)]
                            holder=r.ptr(control+0x40);chars=r.ptr(r.ptr(holder+0x38))
                            item['appearance']=r.read(chars,160).split(b'\0')[0].decode('ascii','replace')
                            state=r.ptr(r.ptr(r.ptr(control+0x130))+8)-0x28
                            root=weak(r,r.ptr(state+0x60));item['root']=scene(r,root)
                            item['model_state']=hex(state);item['model_state_raw']=r.read(state,512).hex()
                    except (OSError,ValueError):pass
            dest=MOD/'research/client-manager.json';dest.write_text(json.dumps(out,indent=2),encoding='utf8')
            print('Manager layout differs; saved bounded header',str(dest));return
        table=r.ptr(manager+0xa8);values=r.ptr(manager+0xb0)
        out['manager_type']=r.rtti(manager)
        for b in range(buckets):
            count=int.from_bytes(r.read(table+b*256,4),'little')
            if count>31:raise ValueError('bucket bounds')
            for j in range(count):
                r.bytes_read=0
                key,index=struct.unpack('<II',r.read(table+b*256+8+j*8,8))
                if index>100000:raise ValueError('index bounds')
                node=r.ptr(values+index*8)
                if int.from_bytes(r.read(node+4,4),'little')!=key:raise ValueError('registry changed')
                actor=r.ptr(node+8)
                try:
                    typ=r.rtti(actor);at=r.ptr(actor+0x68);control=r.ptr(at+0x40)
                    holder=r.ptr(control+0x40);pathptr=r.ptr(holder+0x38);chars=r.ptr(pathptr)
                    appearance=r.read(chars,160).split(b'\0')[0].decode('ascii','replace')
                    if not any(s in appearance.lower() for s in ('horse','macduff','equus')):continue
                    row={'key':key,'actor':hex(actor),'type':typ,'appearance':appearance,
                        'actor_raw':r.read(actor,256).hex(),'components':[]}
                    for slot in (8,9,46,52,55):
                        c=r.ptr(at+slot*8)
                        if not c:continue
                        row['components'].append({'slot':slot,'address':hex(c),'type':r.rtti(c),
                            'raw':b''.join(r.read(c+o,512) for o in range(0,1024,512)).hex()})
                    state=r.ptr(r.ptr(r.ptr(control+0x130))+8)-0x28
                    root=weak(r,r.ptr(state+0x60));row['root']=scene(r,root)
                    row['model_state']=hex(state);row['model_state_raw']=r.read(state,512).hex()
                    out['actors'].append(row)
                except (OSError,ValueError) as e:continue
        if r.ptr(manager+0xa8)!=table:raise ValueError('registry replaced')
    finally:r.close()
    dest=MOD/'research'/('horses-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.json')
    dest.write_text(json.dumps(out,indent=2),encoding='utf8')
    print(json.dumps({'output':str(dest),'actors':[{k:x[k] for k in ('key','actor','appearance')} for x in out['actors']]}))
if __name__=='__main__':main()
