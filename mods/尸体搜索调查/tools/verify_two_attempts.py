"""Audit final serialized graph independently of the graph-construction decisions."""
from pathlib import Path
import sys,struct,json,collections,hashlib
sys.dont_write_bytecode=True
import build_restore as b
MOD=b.MOD;OUT=MOD/'build/restore-0.2.3'
spec=json.loads((OUT/'GRAPH-SPEC.json').read_text('utf8'))
raw=(OUT/'payload/Resources/files'/b.CHART).read_bytes()
old=b.source('basic_upper_interactive.paac');before=b.layout.read_layout(old);after=b.layout.read_layout(raw);r=b.Reader.last
b.require(after==before,'Original action/event/string definitions differ')
j=next(i for i,v in enumerate(r.arrays) if v[0]==52);words,indices,ds=r.arrays[j-2:j+1];ins=r.arrays[j+2]
go,gl=next((o,n) for o,n in r.takes if n==spec['graph_count']*276)
graphs={}
for o in range(go,go+gl,276):
 key=struct.unpack_from('<I',raw,o+24)[0]
 b.require(key not in graphs,'Duplicate key')
 first,count=struct.unpack_from('<H',raw,o+224)[0],struct.unpack_from('<H',raw,o+228)[0]
 b.require(first+count<=ins[2]//28,'Input bound')
 graphs[key]={'state':struct.unpack_from('<I',raw,o+84)[0],'first':first,'count':count,'bytes':raw[o:o+276]}
b.require(list(graphs)==sorted(graphs),'Native graph lookup order broken')
directs=[raw[ds[1]+i:ds[1]+i+52] for i in range(0,ds[2],52)]
tokens=[struct.unpack_from('<H',raw,indices[1]+i)[0]*4 for i in range(0,indices[2],2)]
for d in directs:
 for pos,npos in ((36,42),(38,43)):
  start=struct.unpack_from('<H',d,pos)[0];count=d[npos];b.require(start+count<=len(tokens),'Condition span outside index table')
b.require(raw[words[1]+tokens[-3]:words[1]+tokens[-2]].hex()==spec['marker_hex'],'Random token malformed')
b.require(raw[words[1]+tokens[-2]:words[1]+tokens[-1]].hex()==spec['has_items_marker_hex'],'Has-items token malformed')
b.require(raw[words[1]+tokens[-1]:words[1]+words[2]].hex()==spec['deliver_marker_hex'],'Delivery token malformed')

def edges(key):
 out=[];g=graphs[key]
 for n in range(g['first'],g['first']+g['count']):
  v=raw[ins[1]+n*28:ins[1]+(n+1)*28];flags=v[25]
  if flags&0x31 and not flags&2:
   ref=struct.unpack_from('<H',v,12)[0];b.require(ref<len(directs),'Invalid direct index');d=directs[ref]
   out.append((ref,struct.unpack_from('<I',d,20)[0],d))
 return out
def complete(key):
 out=[]
 for ref,target,d in edges(key):
  start=struct.unpack_from('<H',d,36)[0]
  if d[42]==1 and struct.unpack_from('<I',raw,words[1]+tokens[start])[0]==0x83 and start<len(tokens)-3:out.append(target)
 b.require(len(out)==1,'Ambiguous completion');return out[0]
phase2={int(k,16):int(v,16) for k,v in spec['phase2'].items()};p2=set(phase2.values())
gates=list(map(lambda v:int(v,16),spec['loot_gates']));empties=list(map(lambda v:int(v,16),spec['empty_failures']))
success={0xb4a07cef,0x2a06f4b3};fail={0x0f9baf24,0xc47d3996};cancel=0x456d1fbc
for key in p2:
 for _,target,d in edges(key):b.require(target in p2|success|{cancel}|set(gates[2:]),'Second phase can escape to a reset/failure path')
for n,gate in enumerate(gates):
 es=edges(gate);b.require(len(es)==2,'Loot gate branch count wrong')
 d=es[0][2];b.require(d[42]==1 and struct.unpack_from('<H',d,36)[0]==len(tokens)-2,'Loot gate lacks has-items condition')
 b.require(es[1][1]==empties[n] and es[1][2][42]==es[1][2][43]==0,'Empty fallback wrong')
 expected_center=0xdfafc6f4 if n<2 else phase2[0xdfafc6f4]
 b.require(complete(empties[n])==expected_center,'Empty search advanced attempts or automatically exited')
for key in fail:b.require(complete(key)==phase2[0xdfafc6f4],'Failure does not advance to guaranteed phase')
for key in success:b.require(complete(key)==int(spec['release'],16),'Success not routed to complete release')
b.require(complete(int(spec['release'],16))==0x662ec8ad,'Original release completion must remain idle')
release_graph=graphs[int(spec['release'],16)];first=release_graph['first']
probe=raw[ins[1]+first*28:ins[1]+(first+1)*28]
ref=struct.unpack_from('<H',probe,12)[0];d=directs[ref]
b.require(probe[25]==1 and d[42]==1 and struct.unpack_from('<H',d,36)[0]==len(tokens)-1,'Get-up delivery must be first before inherited exit inputs')
b.require(struct.unpack_from('<II',d,20)==(0x662ec8ad,0x866c7489),'Inert delivery transition target must remain original idle')
old_inputs=old[225649+1117*28:225649+1121*28]
b.require(release_graph['count']==5 and raw[ins[1]+(first+1)*28:ins[1]+(first+5)*28]==old_inputs,'Successful get-up must preserve all original exit inputs in order')
delivery_refs=[k for k in graphs for _,_,d in edges(k) if d[42]==1 and struct.unpack_from('<H',d,36)[0]==len(tokens)-1]
b.require(delivery_refs==[int(spec['release'],16)],'Delivery leaked into failure or manual cancel')
b.require(all(target!=0x5c093287 for k in graphs if k>=0x53540001 and k<=0x5354ffff for _,target,_ in edges(k)),'Private graph enters forbidden short Search animation')
b.require(complete(cancel)==0x662ec8ad,'Cancel gained loot')
cases=[]
for first_side,selector,success_key,fail_key in zip(('left','right'),map(lambda s:int(s,16),spec['selectors']),(0xb4a07cef,0x2a06f4b3),(0x0f9baf24,0xc47d3996)):
 es=edges(selector);b.require(len(es)==2 and es[0][1]==success_key and es[1][1]==fail_key,'First outcome branches incorrect')
 d=es[0][2];b.require(d[42]==1 and struct.unpack_from('<H',d,36)[0]==len(tokens)-3,'Random is not isolated to first attempt')
 b.require(es[1][2][42]==es[1][2][43]==0,'First failure fallback is not unconditional')
 cases.append({'first':first_side,'random':'success','body_attempts':1})
 for second_side,oldkey,wanted in (('left',0xa41821d1,0xb4a07cef),('right',0xa8fb17d5,0x2a06f4b3)):
  gate=gates[2 if second_side=='left' else 3]
  choices=[target for _,target,d in edges(phase2[oldkey]) if target in gates]
  b.require(choices==[gate] and edges(gate)[0][1]==wanted,'Second populated body confirmation not guaranteed matching success')
  cases.append({'first':first_side,'random':'failure','second':second_side,'body_attempts':2})
# Compare all original graph descriptors and cancel-related inputs from pre-implementation evidence.
saved=json.loads((MOD/'research/restore-graph.json').read_text('utf8'))[0]
for d in saved['links']:
 if d['index'] not in (313,316):b.require(directs[d['index']].hex()==d['raw'],'Unrelated original direct changed')
oldinput=old[saved['input_offset'][1]:saved['input_offset'][1]+saved['input_offset'][2]]
allowed={n*28+12+i for n in (1103,1105,1114,1116) for i in (0,1)}
b.require(all(x==y or i in allowed for i,(x,y) in enumerate(zip(oldinput,raw[ins[1]:ins[1]+len(oldinput)]))),'Unrelated input changed')
out={'case_matrix':cases,'all_321_actions_and_events_unchanged':True,'head_hand_phase_preserved':True,
 'second_phase_closed_except_success_cancel':True,'cancel_bypasses_loot':True,'first_random_marker_references':2,
 'empty_body_attempts_always_fail_return_same_phase':True,'empty_auto_exit':False,'has_items_guards':4,
 'delivery_during_successful_get_up':True,'original_release_inputs_preserved':True,'short_pickup_animation':False,'native_delivery_integrated':True,
 'gameplay_verified':False,'chart_sha256':hashlib.sha256(raw).hexdigest()}
(OUT/'GRAPH-VERIFICATION.json').write_text(json.dumps(out,indent=2),encoding='utf8');print(json.dumps(out))
