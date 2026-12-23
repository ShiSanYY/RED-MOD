"""Relocate referenced callees by unique caller context, retaining all evidence."""
from audit_2944 import *
from capstone.x86 import X86_OP_IMM
from collections import defaultdict
def main():
 old=pefile.PE(str(OLD),fast_load=True);new=pefile.PE(str(NEW),fast_load=True)
 md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True
 results=json.loads((OUT/'code-map.json').read_text('utf8'))
 unresolved={int(k,16) for k,v in results.items() if len(v['candidates'])!=1}
 if len(sys.argv)>1:unresolved={int(k,16) for k in sys.argv[1:]}
 codes=[(s.VirtualAddress,s.get_data()) for s in new.sections if s.Characteristics&0x20000000]
 prior=json.loads((OUT/'xref-short-candidates.json').read_text('utf8')) if (OUT/'xref-short-candidates.json').exists() else {}
 refs=defaultdict(list,{int(k,16):v for k,v in prior.items()})
 for section in old.sections:
  if not section.Characteristics&0x20000000:continue
  code=section.get_data();cr=section.VirtualAddress
  for m in re.finditer(rb'[\xe8\xe9]',code):
   process_match(m,code,cr,unresolved,refs,old,new,md,codes)
 save(OUT/'xref-short-candidates.json',{hex(k):v for k,v in refs.items()})
 print('resolved candidate targets',len(refs),flush=True)
def process_match(m,code,cr,unresolved,refs,old,new,md,codes):
  at=m.start()
  if at+5>len(code):return
  t=cr+at+5+struct.unpack_from('<i',code,at+1)[0]
  if t not in unresolved or len(refs[t])>=4:return
  addr=cr+at;buf=bytearray();mask=set()
  for ins in md.disasm(old.get_data(addr,100),addr):
   pos=len(buf);buf.extend(ins.bytes)
   if any(op.type==X86_OP_MEM and op.mem.base==X86_REG_RIP for op in ins.operands):mask.update(range(pos+ins.disp_offset,pos+ins.disp_offset+ins.disp_size))
   if ins.group(CS_GRP_CALL) or ins.group(CS_GRP_JUMP):mask.update(range(pos+ins.imm_offset,pos+ins.imm_offset+ins.imm_size))
   if len(buf)>=24:break
  if len(buf)<24:return
  pat=b''.join(b'.' if i in mask else re.escape(bytes([b])) for i,b in enumerate(buf));hits=[]
  for nr,nc in codes:
   for h in re.finditer(pat,nc,re.S):
    hits.append(nr+h.start())
    if len(hits)>1:break
   if len(hits)>1:break
  if len(hits)!=1:return
  ins=next(md.disasm(new.get_data(hits[0],5),hits[0]))
  if len(ins.operands)==1 and ins.operands[0].type==X86_OP_IMM:
   refs[t].append({'old_call':hex(addr),'new_call':hex(hits[0]),'target':hex(ins.operands[0].imm),'context_bytes':len(buf)})
   print(hex(t),hex(ins.operands[0].imm),flush=True)
  save(OUT/'xref-short-candidates.json',{hex(k):v for k,v in refs.items()})
if __name__=='__main__':main()
