"""Broader relocation candidates: operand changes require explicit review."""
from audit_2944 import *
import bisect
def main():
 old=pefile.PE(str(OLD),fast_load=True);new=pefile.PE(str(NEW),fast_load=True)
 old.parse_data_directories(directories=[3]);bounds=sorted((e.struct.BeginAddress,e.struct.EndAddress) for e in old.DIRECTORY_ENTRY_EXCEPTION);starts=[x[0] for x in bounds]
 md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True
 codes=[(s.VirtualAddress,s.get_data()) for s in new.sections if s.Characteristics&0x20000000]
 results=json.loads((OUT/'code-map.json').read_text('utf8'));found={}
 targets={int(k,16) for k,v in results.items() if len(v['candidates'])!=1}
 for addr in list(targets):
  idx=bisect.bisect_right(starts,addr)-1
  if idx>=0 and bounds[idx][0]<=addr<bounds[idx][1]:targets.add(bounds[idx][0])
 for addr in sorted(targets):
  if old.get_data(addr,1)==b'\xe9':continue
  buf=bytearray();mask=set()
  for ins in md.disasm(old.get_data(addr,150),addr):
   pos=len(buf);buf.extend(ins.bytes)
   mask.update(range(pos+ins.disp_offset,pos+ins.disp_offset+ins.disp_size))
   mask.update(range(pos+ins.imm_offset,pos+ins.imm_offset+ins.imm_size))
   if len(buf)>=80:break
  if len(buf)<32:continue
  pat=b''.join(b'.' if i in mask else re.escape(bytes([b])) for i,b in enumerate(buf));hits=[]
  for cr,code in codes:
   for m in re.finditer(pat,code,re.S):
    hits.append(hex(cr+m.start()))
    if len(hits)>40:break
  found[hex(addr)]={'bytes':len(buf),'candidates':hits}
 save(OUT/'structural-candidates.json',found)
 print(json.dumps({k:v for k,v in found.items() if len(v['candidates'])==1},indent=2),flush=True)
if __name__=='__main__':main()
