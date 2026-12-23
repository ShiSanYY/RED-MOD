"""Read current item descriptors and referenced visual names. No game calls/writes."""
from pathlib import Path
import sys,json,struct,hashlib
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader,find_game
g=find_game()
assert g and hashlib.sha256(Path(g[3]).read_bytes()).hexdigest()=='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
out={'pid':g[0],'read_only':True,'item_holder_rva':'0x6c2e2e8','string_holder_rva':'0x6c2e2c0','items':[]}
for idx in [5592,*range(2271,2282)]:
 r=Reader(*g[:3]);row={'id':idx}
 try:
  ir=r.ptr(g[1]+0x6c2e2e8);ia=r.ptr(ir+0x58);ic=struct.unpack('<I',r.read(ir+8,4))[0]
  sr=r.ptr(g[1]+0x6c2e2c0);sa=r.ptr(sr+0x58);sc=struct.unpack('<I',r.read(sr+8,4))[0]
  assert idx<ic<65536 and 0<sc<200000
  def stringref(ref):
   p=r.ptr(ref);n=struct.unpack('<I',r.read(ref+8,4))[0]
   assert 0<n<240
   return r.read(p,n).decode('utf-8')
  def stringinfo(slot):
   assert slot<sc
   return stringref(r.ptr(r.ptr(sa+8*slot)+0x18))
  desc=r.ptr(ia+idx*8);raw=b''.join(r.read(desc+i,0x100) for i in range(0,0x500,0x100))
  row.update(address=hex(desc),name=stringref(r.ptr(desc+8)),raw=raw.hex())
  icon=r.ptr(desc+0x90);slot=struct.unpack('<H',r.read(icon,2))[0]
  row['icon']={'slot':slot,'name':stringinfo(slot),'meta_raw':r.read(icon,64).hex()}
  arr=r.ptr(desc+0x248);n=struct.unpack('<I',r.read(desc+0x250,4))[0];assert n<=64
  row['rules']=[]
  for j in range(n):
   rr=r.read(arr+j*0x38,0x38);p,c=struct.unpack_from('<QI',rr);assert c<=32
   slots=struct.unpack('<'+'H'*c,r.read(p,2*c)) if c else []
   row['rules'].append({'raw':rr.hex(),'slots':list(slots),'names':[stringinfo(s) for s in slots]})
  row['variant_candidates']=[]
  for off in range(0x380,0x481,8):
   p,c=struct.unpack_from('<QI',raw,off)
   if not 0x10000<p<0x800000000000 or not 1<=c<=16:continue
   candidate={'offset':hex(off),'count':c,'entries':[]}
   try:
    for j in range(c):
     vr=r.read(p+j*0x58,0x58);mp=struct.unpack_from('<Q',vr,0x10)[0];slot=struct.unpack('<H',r.read(mp,2))[0]
     candidate['entries'].append({'raw':vr.hex(),'slot':slot,'name':stringinfo(slot)})
   except (OSError,ValueError,AssertionError) as e:candidate['error']=str(e)
   row['variant_candidates'].append(candidate)
 except (OSError,ValueError,AssertionError) as e:row['error']=str(e)
 finally:r.close()
 out['items'].append(row)
(ROOT/'research/live-catalog.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'items':[{k:v for k,v in row.items() if k not in ('raw','rules','variant_candidates')}|{'rules':[x['names'] for x in row.get('rules',[])],'variants':[{k:v for k,v in x.items() if k!='entries'}|{'names':[e['name'] for e in x['entries']]} for x in row.get('variant_candidates',[])]} for row in out['items']]},ensure_ascii=False,indent=2))
