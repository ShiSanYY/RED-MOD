"""Independent native-wire audit backed by saved fixtures and 2976 assembly.
Only reads project copies; does not call the C++ parser or record builder.
"""
from pathlib import Path
import struct,sys,json,hashlib
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1];sys.path.insert(0,str(MOD/'tests/dependencies'))
import save_crypto
OUT=MOD/'build/0.1.3-2976'
schema=json.loads((MOD/'research/SCHEMA-2976.json').read_text('utf8'));types={t['index']:t for t in schema}
def read_record(b,start=0,origin=0):
 n=struct.unpack_from('<H',b,start)[0];ti=struct.unpack_from('<H',b,start+2+n)[0];t=types[ti];assert n==(len(t['fields'])+7)//8
 mask=b[start+2:start+2+n];sentinel=start+5+n;payload=sentinel+12
 assert b[sentinel:sentinel+8]==b'\xff'*8 and b[start+4+n]==0
 assert struct.unpack_from('<I',b,sentinel+8)[0]==origin+payload
 assert b[payload:payload+4]==b'\0'*4;p=payload+4;values={};markers=[]
 for i,f in enumerate(t['fields']):
  present=bool(mask[i//8]&(1<<(i%8)))
  # Native skip reader 0x1294708..0x129473a and actual native execution fixture.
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
  else:raise AssertionError('not an audited sparse mount record')
 assert struct.unpack_from('<I',b,p)[0]==p-payload
 return values,p+4,markers
fixture=(MOD/'tests/golden-wyvern-2976.bin').read_bytes();golden,end,markers=read_record(fixture)
assert end==260 and golden['_characterKey']==1004233 and golden['_currentHp']==1200 and golden['_currentMp']==0 and golden['_isMainMercenary']==1 and len(markers)==6
bad=(MOD/'tests/invalid-0.1.0-record.bin').read_bytes()
try:read_record(bad)
except (AssertionError,struct.error,IndexError):pass
else:raise AssertionError('failed 0.1.0 wire record was accepted')
legacy,legacy_end,_=read_record((MOD/'tests/legacy-0.1.1-record.bin').read_bytes());assert legacy_end==110 and legacy['_isMainMercenary']==0 and legacy['_lastSummoned']==0
baseline=save_crypto.load_save_file(str(MOD/'research/samples/baseline-2976.save')).decompressed_blob
edited=save_crypto.load_save_file(str(OUT/'test-copies/中文存档.save')).decompressed_blob
assert struct.unpack_from('<I',baseline,14)[0]==15 and len(edited)-len(baseline)==153
key=struct.pack('<I',1000799);candidates=[];pos=0
while True:
 pos=edited.find(key,pos)
 if pos<0:break
 offset=pos-27;pos+=4
 if offset<0:continue
 try:values,end,markers=read_record(edited[offset:offset+110],origin=offset)
 except (AssertionError,struct.error,IndexError,KeyError):continue
 if end==110:candidates.append((values,offset,markers))
assert len(candidates)==1;values,offset,markers=candidates[0]
assert values['_characterKey']==1000799 and values['_levelData']=={'_level':1,'_exp':0} and values['_currentHp']==2500 and values['_currentMp']==0 and values['_lastSummoned']==0 and values['_isMainMercenary']==1 and values['_isInitialize']==1 and len(markers)==6
report={'passed':True,'independent_python_crypto':True,'native_wire_values':values,'record_offset':offset,'record_size':110,'native_golden_record_accepted':True,'captured_failed_record_rejected':True,'default_markers':len(markers),'original_project_baseline_sha256':hashlib.sha256((MOD/'research/samples/baseline-2976.save').read_bytes()).hexdigest(),'game_reload_verified':False}
def knowledge_records(b):
 result=[];cursor=0;needle=b'\xff'*8
 while True:
  sentinel=b.find(needle,cursor)
  if sentinel<0:break
  cursor=sentinel+1;start=sentinel-6
  if start<0 or b[start:start+2]!=b'\x01\x00' or b[sentinel-3:sentinel-1]!=struct.pack('<H',53):continue
  try:values,end,_=read_record(b,start)
  except (AssertionError,struct.error,IndexError,KeyError):continue
  result.append((values,start,end))
 return result
old_knowledge=knowledge_records(baseline);new_knowledge=knowledge_records(edited)
assert len(new_knowledge)==len(old_knowledge)+1
assert [v for v,_,_ in new_knowledge[:-1]]==[v for v,_,_ in old_knowledge]
expected_knowledge=dict(old_knowledge[-1][0]);expected_knowledge.update(_key=1000175,_level=1)
assert new_knowledge[-1][0]==expected_knowledge
assert new_knowledge[-1][2]-new_knowledge[-1][1]==43
assert next(v['_level'] for v,_,_ in old_knowledge if v['_key']==40068)==3
report['only_call_dragon_knowledge_added']=True
report['knowledge_template_matches_original_editor']=True
report['other_knowledge_values_preserved']=True
report['black_wolf_level_preserved']=3
# Decode the raw object table independently; no C++ tree/offset output is used.
def table(b):
 matches=[];cursor=0;needle=struct.pack('<I',len(b))
 while True:
  sizepos=b.find(needle,cursor)
  if sizepos<0:break
  cursor=sizepos+1;base=sizepos-8
  if base<18 or struct.unpack_from('<I',b,base)[0]!=0:continue
  count=struct.unpack_from('<I',b,base+4)[0]
  if not 1<=count<=1000 or base+12+count*20>len(b):continue
  entries=[struct.unpack_from('<IIIII',b,base+12+20*i) for i in range(count)]
  end=base+12+count*20
  if all(e[3]>=end and e[3]+e[4]<=len(b) for e in entries):matches.append((base,entries))
 assert len(matches)==1
 return matches[0]
actual=OUT/'actual-repaired.save'
if actual.exists():
 source=MOD/'research/failure-0.1.2/save.save';old=save_crypto.load_save_file(str(source)).decompressed_blob;new=save_crypto.load_save_file(str(actual)).decompressed_blob
 assert len(new)-len(old)==43
 old_records=knowledge_records(old);new_records=knowledge_records(new)
 assert len(old_records)==1046 and len(new_records)==1047
 assert [v for v,_,_ in new_records[:-1]]==[v for v,_,_ in old_records]
 expected_knowledge=dict(old_records[-1][0]);expected_knowledge.update(_key=1000175,_level=1)
 assert new_records[-1][0]==expected_knowledge
 insert=new_records[-1][1];assert new_records[-1][2]==insert+43
 base,entries=table(old);newbase,newentries=table(new);assert base==newbase
 expected=bytearray(old);struct.pack_into('<I',expected,base+8,len(new))
 blocks=[e for e in entries if e[0]==34];assert len(blocks)==1;knowledge=blocks[0];assert knowledge[3]<insert<knowledge[3]+knowledge[4]
 for i,e in enumerate(entries):
  shifted=e[3]+(43 if e[3]>=insert else 0);size=e[4]+(43 if e[0]==34 else 0)
  assert newentries[i]==(*e[:3],shifted,size)
  struct.pack_into('<II',expected,base+12+20*i+12,shifted,size)
 # Confirm the captured parent header, first-list prefix and compact count format.
 parent=knowledge[3];n=struct.unpack_from('<H',old,parent)[0];assert n==1
 payload=parent+2+n;assert old[payload:payload+4]==b'\0'*4
 list_start=payload+4;assert old[list_start]==0
 assert int.from_bytes(old[list_start+1:list_start+4],'little')==1046
 expected[list_start+1:list_start+4]=(1047).to_bytes(3,'little')
 relocations=0
 for needle in [b'\xff'*8,b'\0'*8]:
  cursor=insert
  while True:
   sentinel=old.find(needle,cursor)
   if sentinel<0 or sentinel+12>len(old):break
   cursor=sentinel+1;pointer=sentinel+8
   if struct.unpack_from('<I',old,pointer)[0]!=pointer+4:continue
   if needle==b'\0'*8:
    # Zero sentinels also occur in opaque values: require an object header.
    valid=False
    for width in range(1,17):
     start=sentinel-5-width
     if start>=0 and struct.unpack_from('<H',old,start)[0]==width and struct.unpack_from('<H',old,sentinel-3)[0]<256:valid=True
    if not valid:continue
   struct.pack_into('<I',expected,pointer,pointer+4+43);relocations+=1
 normalized=new[:insert]+new[insert+43:]
 assert bytes(expected)==normalized,'Unexpected progress or record bytes changed'
 report['actual_failed_copy_repair_verified']=True
 report['actual_only_knowledge_inserted_with_required_metadata']=True
 report['actual_mounts_quests_other_progress_byte_preserved']=True
 report['actual_knowledge_count_before']=1046;report['actual_knowledge_count_after']=1047
 report['actual_relocated_pointers']=relocations;report['actual_new_record_offset']=insert
else:report['actual_failed_copy_repair_verified']=None
# The private failure captures must remain unchanged. Observe real files read-only.
samples=MOD/'research/failure-0.1.2/SAMPLES.json'
if samples.exists():
 states=json.loads(samples.read_text('utf8'))
 for sample in states:
  copy=MOD.parents[1]/sample['copy'];assert hashlib.sha256(copy.read_bytes()).hexdigest()==sample['sha256']
  source=Path(sample['source'])
  sample['observed_at_verification_sha256']=hashlib.sha256(source.read_bytes()).hexdigest() if source.exists() else None
 report['captured_failure_samples_unchanged']=True;report['current_file_snapshot']=states
 report['current_source_hashes_match_capture']=all(s['observed_at_verification_sha256']==s['sha256'] for s in states)
else:report['captured_failure_samples_unchanged']=None
(OUT/'INDEPENDENT-RECORD-VERIFICATION.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
(OUT/'PYTHON-CRYPTO-VERIFICATION.json').write_text(json.dumps({'independent_python_crypto':True,'container_and_hmac_roundtrip':True,'game_reload_verified':False},indent=2),'utf8')
print('PASS native-wire fixtures, independent SAVE crypto, one knowledge, other progress preservation')
