"""Find original guarded expressions in current native charts; reject ambiguity."""
from pathlib import Path
import json,struct,sys,hashlib
ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parents[1]
sys.path.insert(0,str(PROJECT/'mods/马上武器安放/research/public/CDMW-Full/tools/placement_studio'))
import paac_layout

class LayoutReader(paac_layout.Reader):
 def __init__(self,data):super().__init__(data);self.arrays=[];LayoutReader.last=self
 def array(self,width,count_code='I'):
  start=self.pos;raw=super().array(width,count_code)
  self.arrays.append((width,start+struct.calcsize('<'+count_code),len(raw)))
  return raw

def main():
 prior=json.loads((ROOT/'research/motion_term_evidence.json').read_text())
 paac_layout.Reader=LayoutReader
 opmap={0x164:0x165,0x199:0x19a,0x210:0x212,0x273:0x275,0x274:0x276,0x275:0x277}
 output=[];packages=[]
 text=['#pragma once','#include <cstdint>','namespace alert {',
 'inline constexpr unsigned char entry_code[]={0x48,0x89,0x5c,0x24,0x08,0x44,0x88,0x4c,0x24,0x20};',
 'struct Guard {unsigned index,offset,size;unsigned char bytes[32];};',
 'struct Package {const char* name;unsigned word_bytes,index_count,channel;bool imported;};',
 'struct Expression {unsigned package,start,count,leaf_index;const Guard* guards;unsigned guard_count;};']
 for package_id,package in enumerate(prior['packages']):
  paths=list((ROOT/'research/update-2944/assets').rglob(package['name'].split('/')[-1]+'.paac'));assert len(paths)==1
  data=paths[0].read_bytes();paac_layout.read_layout(data)
  arrays=LayoutReader.last.arrays;j=next(i for i,a in enumerate(arrays) if a[0]==52)
  words,indices,directs=arrays[j-2:j+1]
  offsets=list(struct.unpack('<'+'H'*(indices[2]//2),data[indices[1]:indices[1]+indices[2]]));offsets=[v*4 for v in offsets]
  unique=sorted(set(offsets));ends=dict(zip(unique,unique[1:]+[words[2]]))
  tokens=[data[words[1]+off:words[1]+ends[off]] for off in offsets]
  refs={}
  for index in range(directs[2]//52):
   raw=data[directs[1]+index*52:directs[1]+(index+1)*52];start=struct.unpack_from('<H',raw,36)[0];count=raw[42]
   refs.setdefault((start,count),[]).append(index)
  for e in [x for x in prior['expressions'] if x['package']==package_id]:
   wanted=[]
   for g in e['guards']:
    raw=bytes.fromhex(g['bytes']);opcode=struct.unpack_from('<I',raw)[0]
    wanted.append(struct.pack('<I',opmap.get(opcode,opcode))+raw[4:])
   matches=[start for start,count in refs if count==len(wanted) and tokens[start:start+count]==wanted]
   if len(matches)>1:
    old_data=(ROOT/package['source']).read_bytes();layout=package['layout']
    def identity(raw):return raw[:36]+raw[38:]
    old_links={identity(old_data[layout['directs']+i*52:layout['directs']+(i+1)*52]) for i in range(layout['direct_count']) if struct.unpack_from('<H',old_data,layout['directs']+i*52+36)[0]==e['start']}
    matches=[s for s in matches if {identity(data[directs[1]+i*52:directs[1]+(i+1)*52]) for i in refs[s,len(wanted)]}==old_links]
   assert len(matches)==1,(package['name'],e['start'],matches)
   start=matches[0];guards=[{'index':start+i,'offset':offsets[start+i],'bytes':raw.hex()} for i,raw in enumerate(wanted)]
   leaf=start+next(i for i,raw in enumerate(wanted) if raw==struct.pack('<5I',0xef,1,0,0,0))
   output.append({'package':package_id,'old_start':e['start'],'start':start,'count':len(wanted),'leaf_index':leaf,'guards':guards,'direct_records':refs[start,len(wanted)]})
   text.append(f'inline constexpr Guard g_{package_id}_{start}[]={{')
   for g in guards:text.append('{'+f"{g['index']},{g['offset']},{len(bytes.fromhex(g['bytes']))},"+'{'+','.join(hex(b) for b in bytes.fromhex(g['bytes']))+'}},')
   text.append('};')
  packages.append({'name':package['name'],'word_bytes':words[2],'index_count':len(offsets),'source':str(paths[0].relative_to(ROOT)),'sha256':hashlib.sha256(data).hexdigest()})
 text.append('inline constexpr Package packages[]={')
 for p in packages:text.append('{"'+p['name']+'",'+f"{p['word_bytes']},{p['index_count']},{int(p['name'].startswith('lower'))},"+('true' if '/common_' in p['name'] else 'false')+'},')
 text.append('};\ninline constexpr Expression expressions[]={')
 for e in output:text.append('{'+f"{e['package']},{e['start']},{e['count']},{e['leaf_index']},g_{e['package']}_{e['start']},{len(e['guards'])}"+'},')
 text.append('};\n}')
 (ROOT/'src/game-2944/motion_evidence.hpp').write_text('\n'.join(text)+'\n',encoding='utf8')
 (ROOT/'research/update-2944/MOTION-EVIDENCE.json').write_text(json.dumps({'packages':packages,'expressions':output,'opcode_map':{hex(k):hex(v) for k,v in opmap.items()}},indent=2),encoding='utf8')
 print('Matched all',len(output),'expressions uniquely; exact EF leaf and all payload bytes retained')

if __name__=='__main__':main()
