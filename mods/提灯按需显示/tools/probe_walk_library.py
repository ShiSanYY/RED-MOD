from observe import *
pid,base,size,path=find_game();m=Reader(pid,base,size)
def name(w):return m.read(m.ptr(w),240).split(b'\0',1)[0].decode('ascii')
try:
    actor=m.ptr(m.ptr(m.ptr(m.ptr(base+0x6c2d9f0)+0x30)+0x58)+0xd8)
    ctrl=m.ptr(m.ptr(actor+0x68)+0x40);state=m.ptr(m.ptr(m.ptr(ctrl+0x130))+8)
    pool=m.ptr(state+0x98);vec=m.ptr(pool+0x30);count=int.from_bytes(m.read(pool+0x38,4),'little');assert 0<count<4096
    results=[]
    for i in range(count):
        m.bytes_read=0;c=m.ptr(vec+i*8);label=name(m.ptr(c+0x28))
        if '1_pc/1_phm' not in label:continue
        if not any(x in label for x in ('basic_lower','move','lantern','basic_upper')):continue
        rvec=m.ptr(c+0x38);n=int.from_bytes(m.read(c+0x40,4),'little');assert 0<n<16384
        clips=[]
        for j in range(n):
            m.bytes_read=0;r=m.ptr(rvec+j*8);p=name(m.ptr(r+0x18))
            if ('walk' in p and not any(x in p for x in ['walkfast','crank','sword','crouch','shield'])) or p.endswith('nor_std_idle_00.paa'):
                clips.append({'path':p,'key':hex(int.from_bytes(m.read(m.ptr(r+0x18)+12,4),'little')),'resource':hex(r),'duration':struct.unpack('<f',m.read(r+0x8c,4))[0]})
        results.append({'collection':label,'namespace':hex(m.ptr(c+0x28)),'clips':clips})
finally:m.close()
(ROOT/'research/walk-library-0.1.2.json').write_text(json.dumps({'pid':pid,'read_only':True,'collections':results},indent=2),encoding='utf8')
print(json.dumps(results,indent=2))
