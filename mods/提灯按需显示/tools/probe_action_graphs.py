from observe import *
pid,base,size,path=find_game();m=Reader(pid,base,size)
try:
    actor=m.ptr(m.ptr(m.ptr(m.ptr(base+0x6c2d9f0)+0x30)+0x58)+0xd8);ctrl=m.ptr(m.ptr(actor+0x68)+0x40)
    holder=m.ptr(m.ptr(ctrl+0xe8)+0x88);slot=m.ptr(holder+0x88);package=m.ptr(slot)
    pname=m.read(m.ptr(m.ptr(package+0x18)),128).split(b'\0',1)[0].decode()
    if pname!='upperaction/1_pc/1_phm/basic_upper':raise ValueError(pname)
    table=m.ptr(package+0x238);rows=[]
    for i in range(8):
        node=m.ptr(table+i*8);raw=m.read(node,0x60);ref=m.ptr(node+0x40)
        row={'index':i,'node':hex(node),'raw':raw.hex(),'cache':hex(ref)}
        if ref:
            row['cache_raw']=m.read(ref,0x80).hex();row['cache_vt']=hex(m.ptr(ref)-base)
        rows.append(row)
finally:m.close()
(ROOT/'research/action-graph-cache-0.1.3.json').write_text(json.dumps({'pid':pid,'read_only':True,'rows':rows},indent=2),encoding='utf8')
print(json.dumps(rows,indent=2))
