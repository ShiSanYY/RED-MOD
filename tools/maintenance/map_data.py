"""Map only source-referenced RTTI tables and globals; retain ambiguity."""
from audit_update import *
import struct, bisect
from collections import defaultdict

def main():
 old=pefile.PE(str(OLD),fast_load=True);new=pefile.PE(str(NEW),fast_load=True)
 md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True
 old.parse_data_directories(directories=[3]);bounds=sorted((e.struct.BeginAddress,e.struct.EndAddress) for e in old.DIRECTORY_ENTRY_EXCEPTION);starts=[b[0] for b in bounds]
 newcode=new.sections[0].get_data();oldcode=old.sections[0].get_data();codebase=0x1000
 raw=new.__data__;base=old.OPTIONAL_HEADER.ImageBase
 sets={n:{int(v,16) for s in closure(ROOT/'mods'/n,e).values() for v in re.findall(r'\b0x([0-9a-fA-F]{5,8})\b',s) if 0x50db000<=int(v,16)<0x7269000} for n,e in ENTRIES.items()}
 targets=set().union(*sets.values());results={};globals=set()
 for rva in sorted(targets):
  try:
   col=struct.unpack('<Q',old.get_data(rva-8,8))[0]-base
   sig,offset,cd,typ,cls,selfr=struct.unpack('<6I',old.get_data(col,24))
   if sig!=1 or selfr!=col:raise ValueError()
   name=old.get_data(typ+16,300).split(b'\0')[0];matches=[]
   for m in re.finditer(re.escape(name+b'\0'),raw):
    td=new.get_rva_from_offset(m.start())-16
    for ref in re.finditer(re.escape(struct.pack('<I',td)),raw):
     at=ref.start()-12
     if at<0:continue
     fields=struct.unpack_from('<6I',raw,at)
     if fields[:3]!=(1,offset,cd) or fields[5]!=new.get_rva_from_offset(at):continue
     for v in re.finditer(re.escape(struct.pack('<Q',base+fields[5])),raw):matches.append(new.get_rva_from_offset(v.start())+8)
   results[hex(rva)]={'kind':'RTTI','name':name.decode(),'candidates':[hex(x) for x in sorted(set(matches))]}
  except (ValueError,struct.error,pefile.PEFormatError):globals.add(rva)
 refs=defaultdict(list);seen=set()
 for m in re.finditer(rb'(?=[\x05\x0d\x15\x1d\x25\x2d\x35\x3d](....))',oldcode,re.S):
  at=codebase+m.start();target=at+5+struct.unpack('<i',m.group(1))[0]
  if target not in globals:continue
  idx=bisect.bisect_right(starts,at)-1
  if idx<0:continue
  begin,end=bounds[idx]
  if at>=end or end-begin>65536 or begin in seen:continue
  seen.add(begin)
  for ins in md.disasm(old.get_data(begin,end-begin),begin):
   for op in ins.operands:
    if op.type!=X86_OP_MEM or op.mem.base!=X86_REG_RIP:continue
    t=ins.address+ins.size+op.mem.disp
    if t not in globals or len(refs[t])>=3:continue
    pattern,size=masked(md,old.get_data(ins.address,160),ins.address)
    if size<64:continue
    hits=list(re.finditer(pattern,newcode,re.S))
    if len(hits)!=1:continue
    ni=next(md.disasm(new.get_data(codebase+hits[0].start(),15),codebase+hits[0].start()))
    for no in ni.operands:
     if no.type==X86_OP_MEM and no.mem.base==X86_REG_RIP:
      refs[t].append({'old_instruction':hex(ins.address),'new_instruction':hex(ni.address),'target':hex(ni.address+ni.size+no.mem.disp)})
 for t in globals:results[hex(t)]={'kind':'RIP-reference','candidates':sorted({x['target'] for x in refs[t]}),'references':refs[t]}
 for n,used in sets.items():
  out=ROOT/'mods'/n/'research/update-2850/data-map.json';selected={hex(t):results[hex(t)] for t in sorted(used)}
  out.write_text(json.dumps(selected,ensure_ascii=False,indent=2),encoding='utf8')
  print(n,len(selected),'data sites',[(k,v) for k,v in selected.items() if len(v['candidates'])!=1],flush=True)

if __name__=='__main__':main()
