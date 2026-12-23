"""Inspect existing chart graph and condition references, no patching."""
from pathlib import Path
import sys,struct,json
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
sys.path.insert(0,str(ROOT/'mods/马上武器安放/research/public/CDMW-Full/tools/placement_studio'))
import paac_layout as l
class Reader(l.Reader):
 def __init__(self,data):super().__init__(data);self.arrays=[];self.takes=[];Reader.last=self
 def take(self,size):
  pos=self.pos;raw=super().take(size);self.takes.append((pos,size));return raw
 def array(self,width,count_code='I'):
  pos=self.pos;raw=super().array(width,count_code);self.arrays.append((width,pos+struct.calcsize('<'+count_code),len(raw)));return raw
l.Reader=Reader
out=[]
for chart in ('basic_upper_interactive','basic_upper'):
 p=next((MOD/'research/extracted').rglob(chart+'.paac'));b=p.read_bytes();a,t,*_=l.read_layout(b);r=Reader.last
 j=next(i for i,x in enumerate(r.arrays) if x[0]==52)
 words,indices,directs=r.arrays[j-2:j+1];inputs=r.arrays[j+2]
 ix=[v[0]*4 for v in struct.iter_unpack('<H',b[indices[1]:indices[1]+indices[2]])]
 ends=dict(zip(sorted(set(ix)),sorted(set(ix))[1:]+[words[2]]))
 tokens=[b[words[1]+o:words[1]+ends[o]].hex() for o in ix]
 links=[]
 for n in range(directs[2]//52):
  o=directs[1]+n*52;raw=b[o:o+52];start=struct.unpack_from('<H',raw,36)[0];count=raw[42]
  assert start+count<=len(tokens)
  links.append({'index':n,'offset':o,'raw':raw.hex(),'target_hash':hex(struct.unpack_from('<I',raw,20)[0]),'tokens':tokens[start:start+count]})
 graphs=[(o,s) for o,s in r.takes if s>=276 and s%276==0 and o>r.arrays[j-2][1]-100000]
 report={'chart':chart,'arrays':r.arrays[-15:],'graph_blocks':graphs,'links':links,'input_offset':inputs,'tokens':tokens}
 out.append(report)
 print(chart,'graph blocks',graphs,'arrays',r.arrays[-15:])
 for h in (0xd346144f,0x5c093287,0xff3448f0):
  print(hex(h),[hex(x) for x in range(len(b)-3) if b[x:x+4]==struct.pack('<I',h)])
(MOD/'research/restore-graph.json').write_text(json.dumps(out,indent=2),encoding='utf8')
