from observe import *
pid,base,size,path=find_game();m=Reader(pid,base,size)
def name(w):return m.read(m.ptr(w),240).split(b'\0',1)[0].decode('ascii')
try:
    actor=m.ptr(m.ptr(m.ptr(m.ptr(base+0x6c2d9f0)+0x30)+0x58)+0xd8)
    ctrl=m.ptr(m.ptr(actor+0x68)+0x40);state=m.ptr(m.ptr(m.ptr(ctrl+0x130))+8)
    pool=m.ptr(state+0x98);vec=m.ptr(pool+0x30);count=int.from_bytes(m.read(pool+0x38,4),'little');assert 0<count<4096
    results=[];wanted=0xf800ea98
    for i in range(count):
        m.bytes_read=0;c=m.ptr(vec+i*8);rvec=m.ptr(c+0x38);n=int.from_bytes(m.read(c+0x40,4),'little');assert 0<=n<16384
        lo,hi=0,n-1
        while lo<=hi:
            mid=(lo+hi)//2;r=m.ptr(rvec+mid*8);w=m.ptr(r+0x18);key=int.from_bytes(m.read(w+12,4),'little')
            if key==wanted:
                results.append({'collection':name(m.ptr(c+0x28)),'path':name(w),'resource':hex(r),'key':hex(key)});break
            if key<wanted:lo=mid+1
            else:hi=mid-1
finally:m.close()
(ROOT/'research/body-rejected-key-0.1.2.json').write_text(json.dumps({'pid':pid,'read_only':True,'results':results},indent=2),encoding='utf8');print(json.dumps(results,indent=2))
