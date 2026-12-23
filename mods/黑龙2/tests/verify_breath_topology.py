from pathlib import Path
import json,struct,sys
sys.dont_write_bytecode=True
M=Path('E:/RED MOD/mods/黑龙2');D=M/'research/attack-refine-0.3.3';B=M/'build/attack-refine-0.3.3-2976'
graphs=json.loads((M/'research/merge-0.2.0/GRAPH-TRACE.json').read_text('utf8'))['graphs'];details=[]
# Independent stored native layout: input array starts after unchanged label
# shortening; native capture says graph rows are 276 bytes, first/count at224/228.
start=54757;graphstart=29995;directstart=49273
for name,path in [('old',M/'build/load-fix-0.3.2-2976/assets/actionchart/bin__/upperaction/2_mon/m0004_ride_dragon_upper.paac'),('new',B/'assets/actionchart/bin__/upperaction/2_mon/m0004_ride_dragon_upper.paac')]:
 raw=path.read_bytes();count=struct.unpack_from('<I',raw,start-4)[0];assert count==({'old':239,'new':241}[name]);rows=[raw[start+i*28:start+(i+1)*28] for i in range(count)]
 def family(index):
  target=hex(struct.unpack_from('<I',raw,directstart+index*52+20)[0]);clip=graphs.get(target,{}).get('clip','')
  return 'breath' if 'firebreath_stt' in clip else 'fireball' if 'fireball' in clip else None
 def walk(first,last,vehicle,attack):
  i=first;out=[]
  while i<last:
   row=rows[i];index=struct.unpack_from('<H',row,12)[0];kind=row[25]
   if kind==16:
    child_end=i+row[27]+1;assert child_end<=last
    enabled=(vehicle=='wyvern') if index==0 else (vehicle=='dragon') if index==4 else True
    if enabled:out.extend(walk(i+1,child_end,vehicle,attack))
    i=child_end
   else:
    if kind==1 and family(index)==attack:out.append(index)
    i+=1
  return out
 for mode,(first,last) in {'ground':(0,11 if name=='old' else 12),'aim':(12 if name=='old' else 13,25 if name=='old' else 27)}.items():
  for vehicle in ['wyvern','dragon','horse']:
   for attack in ['fireball','breath']:
    reached=walk(first,last,vehicle,attack);wanted=vehicle in ['wyvern','dragon'] and not(name=='old' and vehicle=='wyvern' and attack=='breath');assert bool(reached)==wanted,(name,mode,vehicle,attack,reached);details.append({'version':name,'mode':mode,'vehicle':vehicle,'attack':attack,'reachable_native_directs':reached,'passed':True})
 for i in range(66):
  pos=graphstart+i*276;key=hex(struct.unpack_from('<I',raw,pos+24)[0]);original=graphs[key];first=struct.unpack_from('<H',raw,pos+224)[0];n=struct.unpack_from('<H',raw,pos+228)[0];expected=original['first']+(sum(original['first']>=k for k in [3,16]) if name=='new' else 0);assert first==expected and n==original['count'] and first+n<=count
report={'passed':True,'topology_cases':len(details),'native_graph_ranges_verified':132,'details':details,'original_Wyvern_breath_not_reachable_reproduced':True,'Dragon_routes_unchanged':True,'horse_type_no_routes':True,'scope':'Offline topology with existing native predicates enabled; not native interpreter execution or key/visual gameplay acceptance','game_breath_verified':False};(B/'BREATH-TOPOLOGY-VERIFICATION.json').write_text(json.dumps(report,indent=2),'utf8');print(json.dumps({k:v for k,v in report.items() if k!='details'}))
