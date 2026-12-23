"""Two-body-attempt graph; first outcome supplied by a scoped random condition ASI."""
import sys,struct,json
sys.dont_write_bytecode=True
import build_restore as b
MARKER=struct.pack('<4I',0x83,0x53484353,0x524e4732,0x29760200)
HAS_ITEMS_MARKER=struct.pack('<4I',0x83,0x53484353,0x524e4732,0x29760201)
DELIVER_MARKER=struct.pack('<4I',0x83,0x53484353,0x524e4732,0x29760202)

def build_chart(original):
 b.require(b.sha(original)==b.BASELINES['basic_upper_interactive.paac'],'Unsupported chart')
 parsed,r,ds,ins,gs=b.inspect(original);j=next(i for i,x in enumerate(r.arrays) if x[0]==52)
 ws,ix=r.arrays[j-2:j];go,gl=next(x for x in r.takes if x[1]==330*276)
 graphs={k:bytearray(original[v['offset']:v['offset']+276]) for k,v in gs.items()}
 directs=[bytearray(original[ds[1]+i:ds[1]+i+52]) for i in range(0,ds[2],52)]
 inputs=[bytearray(original[ins[1]+i:ins[1]+i+28]) for i in range(0,ins[2],28)]
 serial=0
 def key():
  nonlocal serial
  while True:
   serial+=1;k=0x53540000+serial
   if k not in graphs:return k
 def direct(target,template=282,random=False,has_items=False,deliver=False):
  d=bytearray(directs[template]);struct.pack_into('<II',d,20,target,0)
  if random or has_items or deliver:
   struct.pack_into('<H',d,36,ix[2]//2+(2 if deliver else int(has_items)));d[42]=1
  n=len(directs);directs.append(d);return n
 def setref(inp,ref):struct.pack_into('<H',inp,12,ref)
 def clone(k,newkey,newinputs):
  g=bytearray(graphs[k]);struct.pack_into('<I',g,24,newkey)
  struct.pack_into('<H',g,224,len(inputs));struct.pack_into('<H',g,228,len(newinputs))
  graphs[newkey]=g;inputs.extend(newinputs)
 def original_inputs(k):
  v=gs[k];return [bytearray(inputs[i]) for i in range(v['first'],v['first']+v['count'])]
 # Phase two has its own selection/head/hand cycle. It cannot return to phase one.
 phase2={k:key() for k,v in gs.items() if 282<=v['state']<=303 and v['state'] not in (299,300,302,303)}
 for k,newkey in phase2.items():
  newinputs=original_inputs(k)
  for inp in newinputs:
   flags=inp[25]
   if flags&0x31 and not flags&2:
    ref=struct.unpack_from('<H',inp,12)[0];old=directs[ref];target=struct.unpack_from('<I',old,20)[0]
    if ref in (313,316):target={313:0xb4a07cef,316:0x2a06f4b3}[ref]
    else:target=phase2.get(target,target)
    if target!=struct.unpack_from('<I',old,20)[0]:setref(inp,direct(target,ref))
  clone(k,newkey,newinputs)
 for fail in (0x0f9baf24,0xc47d3996):
  setref(inputs[gs[fail]['first']+1],direct(phase2[0xdfafc6f4]))
 # First confirmation resolves immediately: random success, otherwise failure.
 selectors=[]
 for ref,success,fail in ((313,0xb4a07cef,0x0f9baf24),(316,0x2a06f4b3,0xc47d3996)):
  selector=key();selectors.append(selector)
  pair=original_inputs(0xddce0f46)
  setref(pair[0],direct(success,277,True));setref(pair[1],direct(fail,278))
  clone(0xddce0f46,selector,pair);struct.pack_into('<I',directs[ref],20,selector)
 # Empty/unknown corpses never reach a success animation. Their failure copies
 # return to the SAME phase indefinitely; only a real populated RNG failure advances.
 gates=[];empty_failures=[]
 for phase,center in ((1,0xdfafc6f4),(2,phase2[0xdfafc6f4])):
  for side,selection,fail,success in ((0,0xa41821d1,0x0f9baf24,0xb4a07cef),(1,0xa8fb17d5,0xc47d3996,0x2a06f4b3)):
   empty=key();ei=original_inputs(fail);setref(ei[-1],direct(center));clone(fail,empty,ei);empty_failures.append(empty)
   gate=key();pair=original_inputs(0xddce0f46)
   setref(pair[0],direct(selectors[side] if phase==1 else success,277,has_items=True))
   setref(pair[1],direct(empty,278));clone(0xddce0f46,gate,pair);gates.append(gate)
   if phase==1:struct.pack_into('<I',directs[(313,316)[side]],20,gate)
   else:
    g=graphs[phase2[selection]];first,count=struct.unpack_from('<H',g,224)[0],struct.unpack_from('<H',g,228)[0]
    changed=0
    for n in range(first,first+count):
     inp=inputs[n];flags=inp[25]
     if flags&0x31 and not flags&2:
      ref=struct.unpack_from('<H',inp,12)[0]
      if struct.unpack_from('<I',directs[ref],20)[0]==success:setref(inp,direct(gate,ref));changed+=1
    b.require(changed==1,'Second-phase confirmation ambiguous')
 # User permits delivery during the successful get-up animation. Evaluate the
 # private side-effect gate BEFORE inherited exits; it always returns failure,
 # so no transition is selected and the original release continues unchanged.
 release=key();release_inputs=original_inputs(0x456d1fbc)
 probe=original_inputs(0xddce0f46)[0]
 ref=direct(0x662ec8ad,277,deliver=True);struct.pack_into('<I',directs[ref],24,0x866c7489);setref(probe,ref)
 clone(0x456d1fbc,release,[probe]+release_inputs)
 for success in (0xb4a07cef,0x2a06f4b3):setref(inputs[gs[success]['first']+1],direct(release))
 edits=[]
 def edit(o,old,new,label):
  b.require(original[o:o+len(old)]==old,'Source changed: '+label);edits.append((o,old,bytes(new),label))
 edit(go-4,struct.pack('<H',330),struct.pack('<H',len(graphs)),'graph count')
 edit(go,original[go:go+gl],b''.join(graphs[k] for k in sorted(graphs)),'first random choice and second guaranteed phase')
 edit(ws[1]-4,struct.pack('<I',ws[2]),struct.pack('<I',ws[2]+48),'condition word bytes')
 edit(ws[1]+ws[2],b'',MARKER+HAS_ITEMS_MARKER+DELIVER_MARKER,'private random and has-items tokens')
 edit(ix[1]-4,struct.pack('<I',ix[2]//2),struct.pack('<I',ix[2]//2+3),'condition index count')
 edit(ix[1]+ix[2],b'',struct.pack('<3H',ws[2]//4,ws[2]//4+4,ws[2]//4+8),'private condition offsets')
 for section,items,label in ((ds,directs,'directs'),(ins,inputs,'inputs')):
  edit(section[1]-4,struct.pack('<I',section[2]//section[0]),struct.pack('<I',len(items)),label+' count')
  edit(section[1],original[section[1]:section[1]+section[2]],b''.join(items),label)
 result=bytearray(original)
 for o,old,new,label in sorted(edits,reverse=True):result[o:o+len(old)]=new
 result=bytes(result);b.require(b.layout.read_layout(result)==parsed,'Action events/animations changed')
 shifted=[];delta=0
 for o,old,new,label in sorted(edits):shifted.append((o+delta,old,new));delta+=len(new)-len(old)
 back=bytearray(result)
 for o,old,new in sorted(shifted,reverse=True):
  b.require(back[o:o+len(new)]==new,'Reverse mismatch');back[o:o+len(new)]=old
 b.require(bytes(back)==original,'Unrelated change')
 spec={'version':'0.2.3','marker_hex':MARKER.hex(),'has_items_marker_hex':HAS_ITEMS_MARKER.hex(),'deliver_marker_hex':DELIVER_MARKER.hex(),'marker_offset':ws[2],'word_bytes':ws[2]+48,
       'index_count':ix[2]//2+3,'phase2':{hex(k):hex(v) for k,v in phase2.items()},
       'loot_gates':[hex(k) for k in gates],'empty_failures':[hex(k) for k in empty_failures],
       'selectors':[hex(k) for k in selectors],'release':hex(release),'release_key':release,'delivery_timing':'during_successful_get_up','graph_count':len(graphs),
       'direct_count':len(directs),'input_count':len(inputs),'chart_sha256':b.sha(result),
       'short_pickup_animation':False,'native_delivery_integrated':True}
 folder=b.MOD/'build/restore-0.2.3';folder.mkdir(parents=True,exist_ok=True)
 (folder/'GRAPH-SPEC.json').write_text(json.dumps(spec,indent=2),encoding='utf8')
 return result,[{'offset':o,'original':old.hex(),'patched':new.hex(),'purpose':label} for o,old,new,label in sorted(edits)]

if __name__=='__main__':
 b.VERSION='0.2.3';b.UNCHANGED_ACTIONS=321
 raise SystemExit('Use tools/package_fanzhao.py to rebuild, verify and package the complete resource + ASI mod.')
