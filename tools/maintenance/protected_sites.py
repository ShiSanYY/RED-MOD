from compare_flow import *
import struct
def main():
 old=pefile.PE(str(OLD),fast_load=True);new=pefile.PE(str(NEW),fast_load=True)
 md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True
 for n,entries in ENTRIES.items():
  sources=closure(ROOT/'mods'/n,entries);needed={int(v,16) for s in sources.values() for v in re.findall(r'\b0x([0-9a-fA-F]{7,8})\b',s) if 0x7269000<int(v,16)<0x16000000}
  if n=='冥想功能':needed|={0x2cb9220}
  results=[]
  for a in sorted(needed):
   candidates=[];size=0
   for length in [128,64,32]:
    pat,size=masked(md,old.get_data(a,length),a)
    if size<24:continue
    candidates=[]
    for m in re.finditer(pat,new.__data__,re.S):
     candidates.append(new.get_rva_from_offset(m.start()))
     if len(candidates)>20:break
    if len(candidates)==1:break
   if len(candidates)==1:
    r=compare(old,new,a,candidates[0]);r['pattern_bytes']=size;results.append(r)
   else:results.append({'old':hex(a),'candidate_count':len(candidates),'pattern_bytes':size})
  folder=ROOT/'mods'/n/'research/update-2850';(folder/'protected-flow.json').write_text(json.dumps(results,indent=2),encoding='utf8')
  print(n,[(r['old'],r.get('new'),r.get('instructions'),len(r.get('differences',[])),r.get('candidate_count')) for r in results],flush=True)
if __name__=='__main__':main()
