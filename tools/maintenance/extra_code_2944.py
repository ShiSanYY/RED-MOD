from audit_2944 import *
def main():
 old=pefile.PE(str(OLD),fast_load=True);new=pefile.PE(str(NEW),fast_load=True)
 md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True
 codes=[(s.VirtualAddress,s.get_data()) for s in new.sections if s.Characteristics&0x20000000]
 results={k:{'candidates':[]} for k in sys.argv[1:]}
 for key,v in results.items():
  if len(v['candidates'])==1:continue
  addr=int(key,16)
  # Protected jump stubs cannot be relocated by their arbitrary obfuscation padding.
  if old.get_data(addr,1)==b'\xe9':continue
  trials=[]
  for size in (256,48,32):
   buf=bytearray();mask=set()
   for ins in md.disasm(old.get_data(addr,size+16),addr):
    pos=len(buf);buf.extend(ins.bytes)
    if any(op.type==X86_OP_MEM and op.mem.base==X86_REG_RIP for op in ins.operands):mask.update(range(pos+ins.disp_offset,pos+ins.disp_offset+ins.disp_size))
    if ins.group(CS_GRP_CALL) or ins.group(CS_GRP_JUMP):mask.update(range(pos+ins.imm_offset,pos+ins.imm_offset+ins.imm_size))
    if len(buf)>=size:break
   if len(buf)<min(32,size):continue
   pat=b''.join(b'.' if i in mask else re.escape(bytes([b])) for i,b in enumerate(buf));hits=[]
   for cr,code in codes:
    for m in re.finditer(pat,code,re.S):
     hits.append(hex(cr+m.start()))
     if len(hits)>40:break
   trials.append({'bytes':len(buf),'candidates':hits})
   if len(hits)==1:
    v.update(candidates=hits,bytes=len(buf),refined=True);break
  v['trials']=trials
 save(OUT/'extra-code-map.json',results)
 print('unique',sum(len(v['candidates'])==1 for v in results.values()),'of',len(results),flush=True)
 print('unresolved',[k for k,v in results.items() if len(v['candidates'])!=1],flush=True)
if __name__=='__main__':main()
