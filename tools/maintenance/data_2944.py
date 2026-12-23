"""Identify RTTI and referenced globals in both local PE files without writes to game."""
from audit_2944 import *
import bisect
from collections import defaultdict
def main():
 old=pefile.PE(str(OLD),fast_load=True);new=pefile.PE(str(NEW),fast_load=True)
 old.parse_data_directories(directories=[3]);bounds=sorted((e.struct.BeginAddress,e.struct.EndAddress) for e in old.DIRECTORY_ENTRY_EXCEPTION);starts=[x[0] for x in bounds]
 md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True
 inventory=json.loads((OUT/'inventory.json').read_text('utf8'))
 code_map=json.loads((OUT/'code-map.json').read_text('utf8'))
 targets={int(x,16) for v in inventory['references'].values() for x in v}
 targets={x for x in targets if (s:=old.get_section_by_rva(x)) and not s.Characteristics&0x20000000}
 raw=new.__data__;base=old.OPTIONAL_HEADER.ImageBase;results={};globals=set()
 for rva in sorted(targets):
  try:
   col=struct.unpack('<Q',old.get_data(rva-8,8))[0]-base
   sig,offset,cd,typ,cls,selfr=struct.unpack('<6I',old.get_data(col,24))
   if sig!=1 or selfr!=col:raise ValueError()
   name=old.get_data(typ+16,400).split(b'\0')[0];matches=[]
   for m in re.finditer(re.escape(name+b'\0'),raw):
    td=new.get_rva_from_offset(m.start())-16
    for ref in re.finditer(re.escape(struct.pack('<I',td)),raw):
     at=ref.start()-12
     if at<0:continue
     fields=struct.unpack_from('<6I',raw,at)
     if fields[:3]!=(1,offset,cd) or fields[5]!=new.get_rva_from_offset(at):continue
     for v in re.finditer(re.escape(struct.pack('<Q',base+fields[5])),raw):matches.append(new.get_rva_from_offset(v.start())+8)
   results[hex(rva)]={'kind':'RTTI','name':name.decode(),'candidates':list(map(hex,sorted(set(matches))))}
  except (ValueError,struct.error,pefile.PEFormatError):globals.add(rva)
 save(OUT/'data-map.json',results);print('RTTI',len(results),'globals',len(globals),flush=True)
 # Reuse unique code anchors and compare relative operands for corresponding first 96 bytes.
 refs=defaultdict(list)
 def compare(addr,newaddr,size):
  a=list(md.disasm(old.get_data(addr,size),addr));b=list(md.disasm(new.get_data(newaddr,size),newaddr))
  for oi,ni in zip(a,b):
   if oi.mnemonic!=ni.mnemonic or oi.size!=ni.size:break
   for oo,no in zip(oi.operands,ni.operands):
    if oo.type==no.type==X86_OP_MEM and oo.mem.base==no.mem.base==X86_REG_RIP:
     t=oi.address+oi.size+oo.mem.disp
     if t in globals:refs[t].append({'old_instruction':hex(oi.address),'new_instruction':hex(ni.address),'target':hex(ni.address+ni.size+no.mem.disp)})
 for a,v in code_map.items():
  if len(v['candidates'])==1:compare(int(a,16),int(v['candidates'][0],16),v['bytes'])
 code=old.sections[0].get_data();newcode=new.sections[0].get_data();cr=old.sections[0].VirtualAddress;nr=new.sections[0].VirtualAddress;seen=set()
 for m in re.finditer(rb'(?=[\x05\x0d\x15\x1d\x25\x2d\x35\x3d](....))',code,re.S):
  at=cr+m.start();t=at+5+struct.unpack('<i',m.group(1))[0]
  if t not in globals or len(refs[t])>=3:continue
  idx=bisect.bisect_right(starts,at)-1
  if idx<0:continue
  begin,end=bounds[idx]
  if at>=end or end-begin>65536 or begin in seen:continue
  seen.add(begin)
  for ins in md.disasm(old.get_data(begin,end-begin),begin):
   for op in ins.operands:
    if op.type!=X86_OP_MEM or op.mem.base!=X86_REG_RIP:continue
    target=ins.address+ins.size+op.mem.disp
    if target not in globals or len(refs[target])>=3:continue
    buf=bytearray();mask=set()
    for i in md.disasm(old.get_data(ins.address,100),ins.address):
     pos=len(buf);buf.extend(i.bytes)
     if any(o.type==X86_OP_MEM and o.mem.base==X86_REG_RIP for o in i.operands):mask.update(range(pos+i.disp_offset,pos+i.disp_offset+i.disp_size))
     if i.group(CS_GRP_CALL) or i.group(CS_GRP_JUMP):mask.update(range(pos+i.imm_offset,pos+i.imm_offset+i.imm_size))
     if len(buf)>=64:break
    if len(buf)<48:continue
    pat=b''.join(b'.' if j in mask else re.escape(bytes([b])) for j,b in enumerate(buf))
    hits=list(re.finditer(pat,newcode,re.S))
    if len(hits)==1:compare(ins.address,nr+hits[0].start(),len(buf))
 for t in globals:results[hex(t)]={'kind':'RIP-reference','candidates':sorted({x['target'] for x in refs[t]}),'references':refs[t]}
 save(OUT/'data-map.json',results)
 print('data',len(results),'unique',sum(len(v['candidates'])==1 for v in results.values()),flush=True)
if __name__=='__main__':main()
