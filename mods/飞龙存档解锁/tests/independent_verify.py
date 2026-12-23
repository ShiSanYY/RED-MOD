"""Independent Python SAVE crypto and raw PARC byte-preservation audit."""
from pathlib import Path
import sys,struct,json,hashlib
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1];OUT=MOD/'build/0.1.0-2976'
sys.path.insert(0,str(MOD/'tests/dependencies'));import save_crypto
schema=json.loads((MOD/'research/SCHEMA-2976.json').read_text('utf8'));types={t['index']:t for t in schema}

def read_record(b,start=0,origin=0):
 n=struct.unpack_from('<H',b,start)[0];ti=struct.unpack_from('<H',b,start+2+n)[0];t=types[ti];assert n==(len(t['fields'])+7)//8
 mask=b[start+2:start+2+n];sentinel=start+5+n;payload=sentinel+12
 assert b[sentinel:sentinel+8]==b'\xff'*8 and b[start+4+n]==0
 assert struct.unpack_from('<I',b,sentinel+8)[0]==origin+payload
 assert b[payload:payload+4]==b'\0'*4;p=payload+4;values={};markers=[]
 for i,f in enumerate(t['fields']):
  present=bool(mask[i//8]&(1<<(i%8)))
  if f['meta_kind'] in [3,6,7,9,10]:
   assert b[p] in [0,1];markers.append(p);defaulted=bool(b[p]);p+=1;assert defaulted==(not present)
   if defaulted:continue
  if not present:continue
  kind=f['meta_kind'];size=f['meta_size']
  if kind==0:
   assert p+size<=len(b);values[f['name']]=int.from_bytes(b[p:p+size],'little');p+=size
  elif kind==1:
   count=struct.unpack_from('<I',b,p)[0];p+=4;assert p+count*size<=len(b);values[f['name']]=b[p:p+count*size].hex();p+=count*size
  elif kind==4:values[f['name']],p,_=read_record(b,p,origin)
  else:raise AssertionError('outside independently audited sparse wire profile')
 assert struct.unpack_from('<I',b,p)[0]==p-payload
 return values,p+4,markers

def records(b,typename):
 result=[];cursor=0;t=next(t for t in schema if t['name']==typename);width=(len(t['fields'])+7)//8
 while True:
  sentinel=b.find(b'\xff'*8,cursor)
  if sentinel<0:break
  cursor=sentinel+1;start=sentinel-5-width
  if start<0 or b[start:start+2]!=struct.pack('<H',width) or b[start+2+width:start+4+width]!=struct.pack('<H',t['index']):continue
  try:v,end,markers=read_record(b,start)
  except (AssertionError,struct.error,IndexError,KeyError):continue
  result.append((v,start,end,markers))
 return result

def table(b):
 matches=[];cursor=0;needle=struct.pack('<I',len(b))
 while True:
  sizepos=b.find(needle,cursor)
  if sizepos<0:break
  cursor=sizepos+1;base=sizepos-8
  if base<18 or struct.unpack_from('<I',b,base)[0]!=0:continue
  count=struct.unpack_from('<I',b,base+4)[0]
  if not 1<=count<=1000 or base+12+count*20>len(b):continue
  entries=[struct.unpack_from('<5I',b,base+12+20*i) for i in range(count)]
  if all(e[3]>=base+12+count*20 and e[3]+e[4]<=len(b) for e in entries):matches.append((base,entries))
 assert len(matches)==1;return matches[0]

def verify_all_bytes(old,new,insertions,counters):
 insertions=sorted(insertions);growth=sum(len(v) for p,v in insertions)
 assert len(new)==len(old)+growth
 base,entries=table(old);newbase,newentries=table(new);assert base==newbase
 expected=bytearray(old);struct.pack_into('<I',expected,base+8,len(new))
 def shift(x):return sum(len(v) for p,v in insertions if x>=p)
 for i,e in enumerate(entries):
  offset=e[3]+shift(e[3]);size=e[4]+sum(len(v) for p,v in insertions if e[3]<=p<e[3]+e[4]);assert newentries[i]==(*e[:3],offset,size)
  struct.pack_into('<II',expected,base+12+20*i+12,offset,size)
 for pos,before,after in counters:
  assert int.from_bytes(old[pos:pos+3],'little')==before;expected[pos:pos+3]=after.to_bytes(3,'little')
 relocations=0
 for needle in [b'\xff'*8,b'\0'*8]:
  cursor=0
  while True:
   sentinel=old.find(needle,cursor)
   if sentinel<0 or sentinel+12>len(old):break
   cursor=sentinel+1;pointer=sentinel+8
   if struct.unpack_from('<I',old,pointer)[0]!=pointer+4 or not shift(pointer):continue
   if needle==b'\0'*8:
    valid=False
    for width in range(1,17):
     start=sentinel-5-width
     if start>=0 and struct.unpack_from('<H',old,start)[0]==width and struct.unpack_from('<H',old,sentinel-3)[0] in types:valid=True
    if not valid:continue
   struct.pack_into('<I',expected,pointer,pointer+4+shift(pointer));relocations+=1
 for pos,value in reversed(insertions):expected[pos:pos]=value
 assert bytes(expected)==new,'Unexpected changes to quests, other mounts, other knowledge or opaque progress bytes'
 return relocations

def main():
 results=[];required={1000175,*range(1004189,1004200)}
 for label,before,after,fresh in [('existing',MOD/'research/samples/baseline-2976.save',OUT/'test-copies/existing-completed.save',False),('fresh',OUT/'test-copies/fresh-before.save',OUT/'test-copies/首次添加飞龙.save',True)]:
  old=save_crypto.load_save_file(str(before)).decompressed_blob;new=save_crypto.load_save_file(str(after)).decompressed_blob
  oldk=records(old,'KnowledgeElementSaveData');newk=records(new,'KnowledgeElementSaveData');assert [v for v,*_ in newk[:len(oldk)]]==[v for v,*_ in oldk]
  added=newk[len(oldk):];assert {v['_key'] for v,*_ in added}==required-{v['_key'] for v,*_ in oldk if v.get('_level',0)>0};assert all(v['_level']==1 for v,*_ in added)
  template=oldk[-1][0]
  for v,a,b,markers in added:
   expected=dict(template);expected.update(_key=v['_key'],_level=1);assert v==expected and b-a==43
  kb=next(e for e in table(old)[1] if e[0]==34);parent=kb[3];n=struct.unpack_from('<H',old,parent)[0];assert n==1 and old[parent+2:parent+3]==b'\x2d'
  counter=parent+2+n+4+1;assert int.from_bytes(old[counter:counter+3],'little')==len(oldk)
  knowledge_insert=oldk[-1][2];knowledge_size=sum(b-a for v,a,b,markers in added);first=added[0][1];insertions=[(knowledge_insert,new[first:first+knowledge_size])];counters=[(counter,len(oldk),len(newk))]
  newadult=[x for x in records(new,'MercenarySaveData') if x[0].get('_characterKey')==1004233];assert len(newadult)==1
  if fresh:
   v,a,b,markers=newadult[0];assert b-a==110 and len(markers)==6 and v['_levelData']=={'_level':3,'_exp':0} and v['_currentHp']==1200 and v['_currentMp']==0 and v['_isMainMercenary']==1 and v['_isInitialize']==1 and v['_lastSummoned']==0
   mount_insert=a;assert mount_insert<knowledge_insert and first==knowledge_insert+110
   mb=next(e for e in table(old)[1] if e[0]==32);parent=mb[3];assert old[parent:parent+10]==bytes.fromhex('02002201000000000100');counter=parent+10;mount_count=int.from_bytes(old[counter:counter+3],'little');assert mount_count==18
   counters.append((counter,mount_count,mount_count+1));insertions.append((mount_insert,new[a:b]))
  else:
   assert first==knowledge_insert;oldadult=[x for x in records(old,'MercenarySaveData') if x[0].get('_characterKey')==1004233];assert len(oldadult)==1 and oldadult[0][:3]==newadult[0][:3]
  count=verify_all_bytes(old,new,insertions,counters)
  results.append({'case':label,'passed':True,'new_mount_records':int(fresh),'new_knowledge_records':len(added),'growth':len(new)-len(old),'relocated_original_metadata':count,'all_original_progress_bytes_preserved':True,'before_sha256':hashlib.sha256(before.read_bytes()).hexdigest(),'after_sha256':hashlib.sha256(after.read_bytes()).hexdigest(),'fresh_scenario_uses_synthetic_project_fixture':fresh})
 report={'passed':True,'independent_python_crypto':True,'independent_native_wire_reader':True,'cases':results,'gameplay_verified':False,'real_save_written':False}
 (OUT/'INDEPENDENT-VERIFICATION.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
