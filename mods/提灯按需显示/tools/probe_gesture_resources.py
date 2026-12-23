"""Read-only evidence for native player, namespace and already loaded clips."""
from observe import *
pid,base,size,path=find_game()
m=Reader(pid,base,size)
def name(w):
    return m.read(m.ptr(w),struct.unpack('<I',m.read(w+8,4))[0]+1).rstrip(b'\0').decode('ascii')
try:
    actor=m.ptr(m.ptr(m.ptr(m.ptr(base+0x6c2d9f0)+0x30)+0x58)+0xd8)
    ctrl=m.ptr(m.ptr(actor+0x68)+0x40)
    state=m.ptr(m.ptr(m.ptr(ctrl+0x130))+8)
    complete=m.ptr(m.ptr(state+0x50)+8)-0x28
    player=m.ptr(complete+0x200)
    pool=m.ptr(state+0x98);vector=m.ptr(pool+0x30);count=struct.unpack('<I',m.read(pool+0x38,4))[0]
    assert 0<count<=4096
    rows=[]
    for i in range(count):
        c=m.ptr(vector+i*8)
        if name(m.ptr(c+0x28))!='upperaction/1_pc/1_phm/basic_upper':continue
        refs=m.ptr(c+0x38);n=struct.unpack('<I',m.read(c+0x40,4))[0];assert 0<n<=16384
        for j in range(n):
            r=m.ptr(refs+j*8);w=m.ptr(r+0x18);s=name(w)
            if s.endswith(('nor_std_idle_00.paa','helloready_r_ing_00.paa','aim_f_5_stt_handr_00.paa')):
                rows.append(dict(path=s,resource=hex(r),vtable=hex(m.ptr(r)-base),key=hex(struct.unpack('<I',m.read(w+12,4))[0]),duration=struct.unpack('<f',m.read(r+0x8c,4))[0]))
        namespace=m.ptr(c+0x28)
        break
    report=dict(pid=pid,base=hex(base),player=hex(player),namespace=hex(namespace),collection=hex(c),collection_vtable=hex(m.ptr(c)-base),clips=rows,access='PROCESS_VM_READ only')
finally:m.close()
(ROOT/'research/gesture-resources-0.1.1.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(json.dumps(report,indent=2))
