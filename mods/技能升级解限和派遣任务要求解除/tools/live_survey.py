"""Bounded PROCESS_VM_READ only. Never calls game functions or writes game memory."""
from pathlib import Path
import sys,struct,json,ctypes as c,hashlib
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader,find_game,K
class SurveyReader(Reader):
 def read(self,address,length):
  if address<0x10000 or address+length>0x800000000000 or not 0<length<=65536:raise ValueError('bounds')
  if self.bytes_read+length>16*1024*1024:raise ValueError('budget')
  buf=c.create_string_buffer(length);done=c.c_size_t()
  if not K.ReadProcessMemory(self.handle,address,buf,length,c.byref(done)) or done.value!=length:raise c.WinError(c.get_last_error())
  self.bytes_read+=length;return buf.raw
def main():
 g=find_game();assert g,'Game not running'
 assert hashlib.sha256(Path(g[3]).read_bytes()).hexdigest()==json.loads((ROOT/'research/host.json').read_text())['sha256']
 r=SurveyReader(*g[:3]);out={'read_only':True,'pid':g[0],'base':hex(g[1]),'tables':{}}
 try:
  candidates=[]
  for glob in (0x6c30308,0x6c3bd18):
   try:
    t=r.ptr(g[1]+glob);h=r.read(t,0xa0);n=struct.unpack_from('<I',h,8)[0]
    if n in (31,1119):candidates.append({'global':hex(glob),'count':n,'header':h.hex()})
   except (ValueError,OSError):pass
  out['candidates']=candidates
  print('candidates',[(x['global'],x['count']) for x in candidates])
  tables=[('skill',0x6c2e330,0x130),('knowledge',0x6c2e2d8,0x140)]
  for cand in candidates:
   if cand['count']==31:tables.append(('tree-'+cand['global'],int(cand['global'],16),0xa8))
   if cand['count']==1119:tables.append(('faction-'+cand['global'],int(cand['global'],16),0x240))
  for name,glob,size in tables:
   t=r.ptr(g[1]+glob);head=r.read(t,0xa0);count=struct.unpack_from('<I',head,8)[0];assert 0<count<10000
   array=r.ptr(t+0x58)
   if count*8>65536:
    buf=b''.join(r.read(array+i,min(65536,count*8-i)) for i in range(0,count*8,65536))
   else:buf=r.read(array,count*8)
   ptrs=struct.unpack('<'+'Q'*count,buf);entries=[]
   for i,p in enumerate(ptrs):
    if p:
     b=r.read(p,size);entry={'row':i,'address':hex(p),'key':struct.unpack_from('<I',b)[0],'raw':b.hex()}
     if name.startswith(('tree-','faction-')):
      offset,stride=(0x58,0x98) if name.startswith('tree-') else (0xa0,0x120)
      vp,vn,vc=struct.unpack_from('<QII',b,offset);assert vn<=vc<1000
      entry['children']=[{'address':hex(vp+j*stride),'raw':r.read(vp+j*stride,stride).hex()} for j in range(vn)]
     if name=='knowledge' and i in {struct.unpack_from('<H',bytes.fromhex(x['raw']),0xa0)[0] for x in out['tables']['skill']['entries']}:
      lp,ln,lc=struct.unpack_from('<QII',b,0x88);assert ln<=lc<100
      entry['levels']=[]
      for j in range(ln):
       lb=r.read(lp+j*0xe8,0xe8);ap,an,ac=struct.unpack_from('<QII',lb,0x78);assert an<=ac<100
       level={'address':hex(lp+j*0xe8),'raw':lb.hex(),'learn':[]}
       for k in range(an):
        ab=r.read(ap+k*0x58,0x58);level['learn'].append({'address':hex(ap+k*0x58),'raw':ab.hex()})
       entry['levels'].append(level)
     entries.append(entry)
   out['tables'][name]={'address':hex(t),'header':head.hex(),'count':count,'loaded':len(entries),'entries':entries}
  out['bytes_read']=r.bytes_read
 finally:r.close()
 (ROOT/'research/live-tables.json').write_text(json.dumps(out,indent=2))
 print({n:{k:v for k,v in d.items() if k not in ('entries','header')} for n,d in out['tables'].items()})
if __name__=='__main__':main()
