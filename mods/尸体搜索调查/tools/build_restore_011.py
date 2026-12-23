"""0.1.1: complete native release, then native short Search; no transplanted award event."""
import sys,struct
sys.dont_write_bytecode=True
import build_restore as b

RELEASE_KEY=0x456d1fbd  # Adjacent unused key; original cancel release remains 0x456d1fbc.

def build_chart(original):
 b.require(b.sha(original)==b.BASELINES['basic_upper_interactive.paac'],'Unsupported chart')
 parsed,r,directs,inputs,graphs=b.inspect(original)
 b.require(RELEASE_KEY not in graphs,'Private key collision')
 graph_start,graph_size=next((o,s) for o,s in r.takes if s==330*276)
 graph_header=graph_start-10
 b.require(original[graph_header:graph_start]==bytes.fromhex('0000000000004a010000'),'Graph count layout changed')
 edits=[]
 def edit(o,old,new,label):
  b.require(original[o:o+len(old)]==old,'Mismatch: '+label);edits.append((o,old,new,label))
 for idx,old,new in ((313,0x0f9baf24,0xb4a07cef),(316,0xc47d3996,0x2a06f4b3)):
  edit(directs[1]+idx*52+20,struct.pack('<I',old),struct.pack('<I',new),'body confirmation to success')
 completion=bytearray(original[directs[1]+282*52:directs[1]+283*52])
 b.require(struct.unpack_from('<I',completion,20)[0]==0xdfafc6f4,'Completion source changed')
 release_direct=bytearray(completion);struct.pack_into('<I',release_direct,20,RELEASE_KEY)
 search_direct=bytearray(completion);struct.pack_into('<I',search_direct,20,0x5c093287)
 edit(directs[1]-4,struct.pack('<I',331),struct.pack('<I',333),'two private completion links')
 edit(directs[1]+directs[2],b'',release_direct+search_direct,'success -> release -> native short Search')
 for key,state in ((0xb4a07cef,299),(0x2a06f4b3,302)):
  g=graphs[key];b.require(g['state']==state and g['count']==2,'Success descriptor changed')
  edit(inputs[1]+(g['first']+1)*28+12,struct.pack('<H',282),struct.pack('<H',331),'success to private release')
 old_release=graphs[0x456d1fbc]
 b.require(old_release['state']==304 and old_release['first']==1117 and old_release['count']==4,'Release graph changed')
 clone=bytearray(original[old_release['offset']:old_release['offset']+276])
 struct.pack_into('<I',clone,24,RELEASE_KEY);struct.pack_into('<H',clone,224,1154)
 # Sorted keys are retained so native binary search remains valid.
 insertion=next(v['offset'] for k,v in sorted(graphs.items()) if k>RELEASE_KEY)
 edit(graph_header+6,struct.pack('<H',330),struct.pack('<H',331),'one private release descriptor')
 edit(insertion,b'',clone,'clone complete release descriptor without changing original cancel')
 extra=bytearray(original[inputs[1]+1117*28:inputs[1]+1121*28])
 b.require(struct.unpack_from('<H',extra,3*28+12)[0]==1,'Original release exit changed')
 struct.pack_into('<H',extra,3*28+12,332)
 edit(inputs[1]-4,struct.pack('<I',1154),struct.pack('<I',1158),'private release inputs count')
 edit(inputs[1]+inputs[2],b'',extra,'copy release callbacks and complete into short Search')
 result=bytearray(original)
 for o,old,new,label in sorted(edits,reverse=True):result[o:o+len(old)]=new
 result=bytes(result);newparsed=b.layout.read_layout(result)
 b.require(newparsed==parsed,'Original action records/events/strings changed')
 shift=0;shifted=[]
 for o,old,new,label in sorted(edits):shifted.append((o+shift,old,new));shift+=len(new)-len(old)
 back=bytearray(result)
 for o,old,new in sorted(shifted,reverse=True):
  b.require(back[o:o+len(new)]==new,'Reverse patch mismatch');back[o:o+len(new)]=old
 b.require(bytes(back)==original,'Unrelated bytes changed')
 return result,[{'offset':o,'original':bytes(old).hex(),'patched':bytes(new).hex(),'purpose':label} for o,old,new,label in sorted(edits)]

if __name__=='__main__':
 b.VERSION='0.1.1';b.UNCHANGED_ACTIONS=321
 b.DESCRIPTION='2976 测试：身体成功检查后，完整释放尸体，再执行原版简短翻找。物品效果仍待实测。'
 b.SCOPE='Body success -> private clone of original release -> untouched short Search wrapper/actions/events -> original idle. Cancel remains original release -> idle.'
 b.build_chart=build_chart;b.main()
