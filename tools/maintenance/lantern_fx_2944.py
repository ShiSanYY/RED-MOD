"""Read the current lantern scene subtree and component identities only."""
from live_2944 import *
import time
def main():
 g=find_game();assert g;r=Reader(*g[:3]);base=g[1];scenes=[]
 def u(a):return struct.unpack('<I',r.read(a,4))[0]
 def weak(a):return r.ptr(a+8)-0x28
 def array(a,maximum):
  p=r.ptr(a);n=u(a+8);assert n<=maximum
  return [r.ptr(p+8*i) for i in range(n)]
 try:
  actor=r.ptr(r.ptr(r.ptr(r.ptr(base+0x6d691b0)+0x30)+0x58)+0xd8);control=r.ptr(r.ptr(actor+0x68)+0x40)
  state=r.ptr(r.ptr(r.ptr(control+0x130))+8)-0x28;amap=r.ptr(state+0xa0);rows=r.ptr(amap+0x58);n=u(amap+0x60);assert n<=64
  pool=r.ptr(base+0x6c8cce8);strings=r.ptr(pool+0x58);lamp=0
  for i in range(n):
   key,_,rec=struct.unpack('<IIQ',r.read(rows+i*16,16));chars=r.ptr(strings+16*key);length=struct.unpack('<H',r.read(strings+16*key+12,2))[0]
   if length==10 and r.read(chars,11)==b'CD_Lantern\0':lamp=weak(r.ptr(weak(r.ptr(rec+0x28))+0x60));break
  assert lamp;pending=[(lamp,0)];seen=set()
  while pending:
   scene,depth=pending.pop(0);assert len(seen)<24 and depth<5
   if scene in seen:continue
   seen.add(scene);entry={'scene':hex(scene),'depth':depth,'components':[]}
   for c in array(scene+0x210,64):
    try:kind=r.rtti(c)
    except (ValueError,OSError):
     try:kind=r.rtti(c+0x28)
     except (ValueError,OSError):kind={'type':'unresolved','vtable':hex(r.ptr(c)-base)}
    v={'address':hex(c),'type':kind,'prefix':r.read(c,128).hex()}
    if 'Effect' in kind.get('type','') or r.ptr(c)-base==0x5b96800:
     v['raw']=(r.read(c,512)+r.read(c+512,128)).hex()
     try:
      chars=r.ptr(r.ptr(c+0xd0));v['name']=r.read(chars,192).split(b'\0')[0].decode('ascii')
      runtime=r.ptr(c+0x250);v['runtime_address']=hex(runtime)
      if runtime:
       raw=r.read(runtime,512)+r.read(runtime+512,208);v['runtime_raw']=raw.hex()
       ptr,count=struct.unpack_from('<QI',raw,0x2b0);v['emitter_count']=count
       if count<=8 and ptr>=0x10000:v['emitter_raw']=[(r.read(ptr+i*0x2f8,512)+r.read(ptr+i*0x2f8+512,248)).hex() for i in range(count)]

     except (OSError,ValueError,UnicodeError):pass
    entry['components'].append(v)
   scenes.append(entry)
   for child in array(scene+0x230,16):pending.append((child,depth+1))
  out={'pid':g[0],'actor':hex(actor),'lantern':hex(lamp),'scenes':scenes,'read_only':True,'bytes':r.bytes_read}
 finally:r.close()
 save(ROOT/'mods/提灯按需显示/research/feedback2-2944'/f'LIVE-FX-{g[0]}-{time.time_ns()}.json',out)
 print(json.dumps(out,ensure_ascii=False))
if __name__=='__main__':main()
