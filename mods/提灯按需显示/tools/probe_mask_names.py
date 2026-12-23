from observe import *
pid,base,size,path=find_game();m=Reader(pid,base,size)
try:
    pool=m.ptr(base+0x6b52e30);strings=m.ptr(pool+0x58);n=int.from_bytes(m.read(pool+0x54,4),'little');out={}
    for key in (0x1571,0x1570,0xb9c7):
        if key>=n:continue
        raw=m.read(strings+key*16,16);chars=struct.unpack_from('<Q',raw)[0];length=struct.unpack_from('<H',raw,12)[0]
        if not 0<length<240:continue
        out[hex(key)]=m.read(chars,length+1).rstrip(b'\0').decode('ascii')
finally:m.close()
(ROOT/'research/mask-names-0.1.2.json').write_text(json.dumps({'pid':pid,'read_only':True,'names':out},indent=2),encoding='utf8');print(out)
