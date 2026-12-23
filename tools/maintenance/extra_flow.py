from compare_flow import *
import struct
def main():
 old=pefile.PE(str(OLD),fast_load=True);new=pefile.PE(str(NEW),fast_load=True)
 old.parse_data_directories(directories=[3]);starts=sorted(e.struct.BeginAddress for e in old.DIRECTORY_ENTRY_EXCEPTION)
 md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True;newcode=new.sections[0].get_data();mapping={};proof={}
 for n in ENTRIES:
  folder=ROOT/'mods'/n/'research/update-2850'
  for r in json.loads((folder/'flow-comparison.json').read_text('utf8')):
   for k,v in r['calls'].items():
    if len(v)==1:mapping[int(k,16)]=int(v[0],16);proof[int(k,16)]='call in compared flow'
  for k,v in json.loads((folder/'data-map.json').read_text('utf8')).items():
   if v['kind']=='RTTI' and len(v['candidates'])==1:
    a=int(k,16);b=int(v['candidates'][0],16)
    for slot in range(0,0x350,8):
     x=struct.unpack('<Q',old.get_data(a+slot,8))[0]-old.OPTIONAL_HEADER.ImageBase
     y=struct.unpack('<Q',new.get_data(b+slot,8))[0]-new.OPTIONAL_HEADER.ImageBase
     if 0x100000<x<0x50db000 and 0x100000<y<0x50de000 and x not in mapping:
      mapping[x]=y;proof[x]=f'RTTI table slot {hex(a)}+{hex(slot)} (candidate; compare required)'
 for n in ENTRIES:
  folder=ROOT/'mods'/n/'research/update-2850';d=json.loads((folder/'static-audit.json').read_text('utf8'));results=[]
  for k,v in d['code_candidates'].items():
   if len(v['candidate_rvas'])==1:continue
   a=int(k,16)
   if a not in mapping:
    idx=bisect.bisect_left(starts,a);anchors=[]
    for j in range(max(0,idx-8),min(len(starts),idx+9)):
     x=starts[j]
     if abs(x-a)>0x6000 or x==a:continue
     pat,size=masked(md,old.get_data(x,160),x)
     if size<64:continue
     hits=list(re.finditer(pat,newcode,re.S))
     if len(hits)==1:anchors.append((x,hits[0].start()+0x1000-x))
    left=[d for x,d in anchors if x<a];right=[d for x,d in anchors if x>a]
    if left and right and left[-1]==right[0]:mapping[a]=a+left[-1];proof[a]='matching anchors on both sides; candidate only'
   if a in mapping:
    result=compare(old,new,a,mapping[a]);result['anchor']=proof[a];results.append(result)
   else:results.append({'old':k,'unresolved':True})
  (folder/'extra-flow.json').write_text(json.dumps(results,indent=2),encoding='utf8')
  print(n,[(x['old'],x.get('new'),x.get('instructions'),x.get('differences'),x.get('stops')) for x in results],flush=True)
if __name__=='__main__':main()
