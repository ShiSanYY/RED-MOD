from pathlib import Path
import sys,json,hashlib,struct
sys.dont_write_bytecode=True
M=Path(__file__).resolve().parents[1];B=M/'build/attack-refine-0.3.3-2976';D=M/'research/attack-refine-0.3.3';B.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(M/'tools'));import build_merge as layout
P='actionchart/bin__/upperaction/2_mon/m0004_ride_dragon_upper.paac'
def sha(b):return hashlib.sha256(b).hexdigest()
def patch(raw):
 baseline=json.loads((M/'build/load-fix-0.3.2-2976/ASSET-BUILD.json').read_text('utf8'));assert sha(raw)==next(r['sha256'] for r in baseline['resources'] if r['path']==P),'unknown chart'
 parsed,reader,arrays,inputs=layout.inspect(raw);start=inputs[1];count=inputs[2]//28;assert count==239
 rows=[raw[start+i*28:start+(i+1)*28] for i in range(count)]
 assert [(struct.unpack_from('<H',rows[i],12)[0],rows[i][25],rows[i][27]) for i in [0,1,12,14]]==[(0,16,4),(1,16,2),(0,16,5),(1,16,2)]
 assert struct.unpack_from('<H',rows[8],12)[0]==6 and struct.unpack_from('<H',rows[22],12)[0]==12 and rows[8][25]==rows[22][25]==1
 # Adopt the SAME native breath input nodes from the Dragon branches. No new
 # unqualified vehicle gate, condition bytecode, animation or effect definition.
 inserted={3:rows[8],16:rows[22]};parents={0:3,1:3,12:16,14:16};newrows=[]
 for i,row in enumerate(rows):
  if i in inserted:newrows.append(inserted[i])
  b=bytearray(row)
  if i in parents:assert i<parents[i]<=i+row[27];b[27]+=1
  newrows.append(bytes(b))
 result=bytearray(raw);struct.pack_into('<I',result,start-4,count+2)
 chunks=[(p,n) for p,n in reader.takes if n>0 and n%276==0 and arrays[0][1]>p and p>29000];assert len(chunks)==1
 graphstart,length=chunks[0];graphmeta=json.loads((M/'research/merge-0.2.0/GRAPH-TRACE.json').read_text('utf8'))['graphs'];relocations=[]
 for pos in range(graphstart,graphstart+length,276):
  key=hex(struct.unpack_from('<I',raw,pos+24)[0]);first=struct.unpack_from('<H',raw,pos+224)[0];n=struct.unpack_from('<H',raw,pos+228)[0]
  assert key in graphmeta and (first,n)==(graphmeta[key]['first'],graphmeta[key]['count']) and first+n<=count
  shift=sum(first>=where for where in inserted)
  if shift:struct.pack_into('<H',result,pos+224,first+shift);relocations.append({'key':key,'offset':pos+224,'old_first':first,'new_first':first+shift,'count_unchanged':n})
 result[start:start+count*28]=b''.join(newrows)
 post,pr,pa,pi=layout.inspect(result);assert post==parsed and pi[2]==241*28 and len(result)==len(raw)+56
 # All records and gate conditions must survive, except 4 bounded parent spans
 # and the independently anchored graph input-start relocation.
 resultrows=[bytes(result[pi[1]+i*28:pi[1]+(i+1)*28]) for i in range(241)]
 for i,row in enumerate(rows):
  j=i+sum(i>=k for k in inserted);expected=bytearray(row)
  if i in parents:expected[27]+=1
  assert resultrows[j]==bytes(expected)
 for index,value in inserted.items():assert resultrows[index+sum(index>k for k in inserted)]==value
 assert bytes(result[pa[2][1]:pa[2][1]+pa[2][2]])==raw[arrays[2][1]:arrays[2][1]+arrays[2][2]],'all direct predicates unchanged'
 return bytes(result),{'inserted_native_breath_inputs':[{'old_insert_before':k,'clone_original_input':8 if k==3 else 22,'native_direct_index':6 if k==3 else 12} for k in inserted],'parents_extended':list(parents),'graph_start_relocations':relocations,'old_inputs':239,'new_inputs':241,'growth':56,'all_original_actions_effects_and_predicates_unchanged':True,'native_dragon_gates_unchanged':True,'game_breath_verified':False}
def main():
 old=M/'build/load-fix-0.3.2-2976';assets=json.loads((old/'ASSET-BUILD.json').read_text('utf8'));outputs=[]
 for row in assets['resources']:
  data=(old/'assets'/row['path']).read_bytes();assert sha(data)==row['sha256']
  if row['path']==P:data,report=patch(data);row=dict(row,sha256=sha(data),size=len(data),origin='native Wyvern branch extended with existing Dragon breath input')
  p=B/'assets'/row['path'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);outputs.append(row)
 assets.update(version='0.3.3',resources=outputs,wyvern_breath_input_extension=True);(B/'ASSET-BUILD.json').write_text(json.dumps(assets,ensure_ascii=False,indent=2),'utf8');(B/'BREATH-BUILD.json').write_text(json.dumps(report,indent=2),'utf8');(D/'BREATH-BUILD.json').write_text(json.dumps(report,indent=2),'utf8');print(json.dumps({k:v for k,v in report.items() if k!='graph_start_relocations'}))
if __name__=='__main__':main()
