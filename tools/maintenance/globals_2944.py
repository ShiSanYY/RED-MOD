from audit_2944 import *
from collections import defaultdict
def main():
 old=pefile.PE(str(OLD),fast_load=True);new=pefile.PE(str(NEW),fast_load=True)
 md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True
 data=json.loads((OUT/'data-map.json').read_text('utf8'));targets={int(k,16) for k,v in data.items() if not v['candidates']}
 codes=[(s.VirtualAddress,s.get_data()) for s in new.sections if s.Characteristics&0x20000000];refs=defaultdict(list)
 for s in old.sections:
  if not s.Characteristics&0x20000000:continue
  raw=s.get_data();rva=s.VirtualAddress
  for match in re.finditer(rb'[\x48\x4c][\x8b\x8d][\x05\x0d\x15\x1d\x25\x2d\x35\x3d](....)',raw,re.S):
   at=rva+match.start();target=at+7+struct.unpack('<i',match.group(1))[0]
   if target not in targets or len(refs[target])>=3:continue
   for length in (64,32):
    buf=bytearray();mask=set()
    for ins in md.disasm(old.get_data(at,length+16),at):
     pos=len(buf);buf.extend(ins.bytes)
     if any(o.type==X86_OP_MEM and o.mem.base==X86_REG_RIP for o in ins.operands):mask.update(range(pos+ins.disp_offset,pos+ins.disp_offset+ins.disp_size))
     if ins.group(CS_GRP_CALL) or ins.group(CS_GRP_JUMP):mask.update(range(pos+ins.imm_offset,pos+ins.imm_offset+ins.imm_size))
     if len(buf)>=length:break
    if len(buf)<length:continue
    pat=b''.join(b'.' if i in mask else re.escape(bytes([b])) for i,b in enumerate(buf));hits=[]
    for nr,nc in codes:
     for m in re.finditer(pat,nc,re.S):
      hits.append(nr+m.start())
      if len(hits)>1:break
     if len(hits)>1:break
    if len(hits)==1:
     ins=next(md.disasm(new.get_data(hits[0],15),hits[0]));op=next(o for o in ins.operands if o.type==X86_OP_MEM and o.mem.base==X86_REG_RIP)
     refs[target].append({'old_instruction':hex(at),'new_instruction':hex(hits[0]),'target':hex(ins.address+ins.size+op.mem.disp),'context_bytes':len(buf)})
     print(hex(target),refs[target][-1]['target'],flush=True);break
 for k,v in refs.items():
  candidates=sorted({x['target'] for x in v});data[hex(k)]={'kind':'short direct RIP-reference','candidates':candidates,'references':v}
 save(OUT/'data-map.json',data)
if __name__=='__main__':main()
