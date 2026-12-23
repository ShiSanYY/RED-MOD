"""Compare reachable instructions, preserving registers, fields and constants.

Direct jump trampolines are followed. Calls/RIP targets are recorded separately;
this comparison alone does not establish their identities or resource layouts.
"""
from audit_update import *
from capstone import CS_GRP_RET
from capstone.x86 import X86_OP_IMM
import bisect

def compare(old,new,a,b,limit=6000):
 md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True
 queue=[(a,b)];seen=set();calls={};rip={};mapping={};differences=[];stops=[]
 def ins(pe,at):return next(md.disasm(pe.get_data(at,15),at,count=1),None)
 def skip(pe,at):
  passed=set()
  while at not in passed:
   passed.add(at);i=ins(pe,at)
   if i and i.mnemonic=='jmp' and i.operands[0].type==X86_OP_IMM:at=i.operands[0].imm
   else:return at,i
  return at,None
 def signature(i):
  result=[i.mnemonic]
  for op in i.operands:
   if op.type==X86_OP_MEM:
    result.append(('mem',op.size,op.mem.segment,op.mem.base,op.mem.index,op.mem.scale,None if op.mem.base==X86_REG_RIP else op.mem.disp))
   elif op.type==X86_OP_IMM and (i.group(CS_GRP_CALL) or i.group(CS_GRP_JUMP)):result.append(('branch',))
   else:result.append((op.type,op.size,op.imm if op.type==X86_OP_IMM else op.reg))
  return result
 while queue and len(seen)<limit:
  oa,na=queue.pop()
  while (oa,na) not in seen and len(seen)<limit:
   oa,oi=skip(old,oa);na,ni=skip(new,na)
   if (oa,na) in seen:break
   seen.add((oa,na));mapping[hex(oa)]=hex(na)
   if not oi or not ni:stops.append([hex(oa),hex(na),'decode/loop']);break
   if signature(oi)!=signature(ni):
    differences.append({'old':hex(oa),'new':hex(na),'old_instruction':oi.mnemonic+' '+oi.op_str,'new_instruction':ni.mnemonic+' '+ni.op_str});break
   for oo,no in zip(oi.operands,ni.operands):
    if oo.type==X86_OP_MEM and oo.mem.base==X86_REG_RIP:
     rip.setdefault(hex(oa+oi.size+oo.mem.disp),set()).add(hex(na+ni.size+no.mem.disp))
   if oi.group(CS_GRP_CALL) and oi.operands[0].type==X86_OP_IMM:calls.setdefault(hex(oi.operands[0].imm),set()).add(hex(ni.operands[0].imm))
   if oi.group(CS_GRP_RET):break
   if oi.group(CS_GRP_JUMP):
    if oi.operands[0].type==X86_OP_IMM:queue.append((oi.operands[0].imm,ni.operands[0].imm))
    else:stops.append([hex(oa),hex(na),'indirect branch']);break
   oa+=oi.size;na+=ni.size
 return {'old':hex(a),'new':hex(b),'instructions':len(seen),'differences':differences,'stops':stops,'limited':len(seen)>=limit,
   'calls':{k:sorted(v) for k,v in calls.items()},'rip':{k:sorted(v) for k,v in rip.items()},'instruction_map':mapping}

def main():
 old=pefile.PE(str(OLD),fast_load=True);new=pefile.PE(str(NEW),fast_load=True)
 old.parse_data_directories(directories=[3]);bounds=sorted((e.struct.BeginAddress,e.struct.EndAddress) for e in old.DIRECTORY_ENTRY_EXCEPTION);starts=[b[0] for b in bounds]
 for n in ENTRIES:
  folder=ROOT/'mods'/n/'research/update-2850';d=json.loads((folder/'static-audit.json').read_text('utf8'));results=[]
  for a,v in d['code_candidates'].items():
   if len(v['candidate_rvas'])!=1:continue
   r=int(a,16);dest=int(v['candidate_rvas'][0],16);idx=bisect.bisect_right(starts,r)-1
   begin,end=bounds[idx] if idx>=0 else (r,r)
   if begin<=r<end:r,dest=begin,dest-(r-begin)
   if any(x['old']==hex(r) for x in results):continue
   results.append(compare(old,new,r,dest))
  (folder/'flow-comparison.json').write_text(json.dumps(results,indent=2),encoding='utf8')
  print(n,[(r['old'],r['instructions'],len(r['differences']),len(r['stops'])) for r in results],flush=True)
if __name__=='__main__':main()
