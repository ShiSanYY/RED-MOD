"""Merge pinned project resources; preserve original Dragon gates. Never deploy."""
from pathlib import Path
import json,hashlib,struct,sys,shutil,dataclasses
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1];OLD=ROOT/'archive/retired-mods/黑龙'
OUT=MOD/'build/merge-0.2.0-2976';SOURCE=MOD/'src/legacy-resources'
sys.path.insert(0,str(MOD/'tools/dependencies'));import paac_layout as layout

def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
 if not ok:raise ValueError(msg)
class Reader(layout.Reader):
 def __init__(self,b):super().__init__(b);self.arrays=[];self.takes=[];Reader.last=self
 def take(self,n):p=self.pos;v=super().take(n);self.takes.append((p,n));return v
 def array(self,w,count_code='I'):p=self.pos;v=super().array(w,count_code);self.arrays.append((w,p+struct.calcsize('<'+count_code),len(v)));return v
layout.Reader=Reader

def inspect(b):
 p=layout.read_layout(b);r=Reader.last;j=next(i for i,x in enumerate(r.arrays) if x[0]==52)
 return p,r,r.arrays[j-2:j+1],r.arrays[j+2]
def fix_chart(native,legacy):
 need(sha(native)=='69e8dfb43cf829568899f79be7e952efa4604f1f8086f762eb1a08b07dc837eb','Native upper chart changed')
 need(sha(legacy)=='53fd2bab1f55875e03e4d526d103767a65ad3bd472be71f86b73650f6f3cab94','Legacy upper chart changed')
 pn,rn,an,insn=inspect(native);pl,rl,al,insl=inspect(legacy)
 need(pn[0]==pl[0] and pn[2:]==pl[2:],'Legacy altered original animations or event definitions')
 need(pn[1][0][0]=='keyguide_wyvern_windball' and pl[1][0][0]=='keyguide_fireball','Key guide edit identity changed')
 need(al[2][2]==an[2][2] and insn[2]==insl[2],'Graph array count changed')
 fixed=bytearray(legacy);edits=[]
 # Input type 0x10 uses direct condition index. Original direct 4 checks the
 # exact lower-case vehicle name hash for dragon; legacy 3 is unconditional.
 words,indices,directs=an;ds=directs[1]
 d3=native[ds+3*52:ds+4*52];d4=native[ds+4*52:ds+5*52]
 need(d3[42]==0 and d4[42]==1,'Direct gate condition arity changed')
 ti=struct.unpack_from('<H',d4,36)[0];token=struct.unpack_from('<H',native,indices[1]+ti*2)[0]*4
 expected=bytes.fromhex('360100000000000071c6256c0000000000000000')
 need(native[words[1]+token:words[1]+token+len(expected)]==expected,'Original Dragon gate changed')
 for index in (5,18):
  a=insn[1]+index*28;b=insl[1]+index*28
  need(native[a+25]==legacy[b+25]==0x10,'Expected conditioned input changed')
  need(native[a+12:a+14]==b'\x04\x00' and legacy[b+12:b+14]==b'\x03\x00','Original/legacy gate index changed')
  need(native[a:a+12]==legacy[b:b+12] and native[a+14:a+28]==legacy[b+14:b+28],'Unexpected input changes')
  fixed[b+12:b+14]=b'\x04\x00';edits.append({'input':index,'offset':b+12,'from_direct':3,'to_direct':4,'vehicle_hash':'0x6c25c671'})
 pf,rf,af,inf=inspect(fixed);need(pf==pl,'Fix changed animation/event/string definitions')
 expected_native=native.replace(b'\x19keyguide_wyvern_windball\0',b'\x12keyguide_fireball\0')
 need(bytes(fixed)==expected_native,'Fix has changes beyond guide label and two restored gates')
 return bytes(fixed),edits

def main():
 OUT.mkdir(parents=True,exist_ok=True);payload={};rows=[]
 owned_manifest=MOD/'src/LEGACY-MANIFEST.json'
 manifest=json.loads((owned_manifest if owned_manifest.exists() else OLD/'src/SOURCE-MANIFEST.json').read_text('utf8'))
 saved=[]
 for entry in manifest['resources']:
  rel=entry['path'];owned=SOURCE/rel;data=(owned if owned.exists() else OLD/'src/resources'/rel).read_bytes();need(sha(data)==entry['sha256'],'Legacy input changed: '+rel)
  target=SOURCE/rel;target.parent.mkdir(parents=True,exist_ok=True)
  if target.exists():need(target.read_bytes()==data,'Owned legacy input changed')
  else:target.write_bytes(data)
  saved.append(entry)
 (MOD/'src/LEGACY-MANIFEST.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),'utf8')
 def add(path,group,data,origin):
  if path in payload:
   need(payload[path]==data,'Conflicting duplicate resource: '+path);return
  payload[path]=data;rows.append({'path':path,'package_group':group,'size':len(data),'sha256':sha(data),'origin':origin})
 edits=[]
 for entry in saved:
  group,rel=entry['path'].split('/',1);data=(SOURCE/entry['path']).read_bytes()
  if rel.endswith('.paproj'):rel=rel.replace('actionchart/bin__/','actionchart/bin__/projectileinfo/',1)
  if rel.endswith('m0004_ride_dragon_upper.paac'):
   native_copy=MOD/'research/merge-0.2.0/native-upper.paac'
   native=(native_copy if native_copy.exists() else OLD/'research/clean-2976'/entry['path']).read_bytes();data,edits=fix_chart(native,data)
   if not native_copy.exists():native_copy.write_bytes(native)
  add(rel,group,data,'legacy')
 assets=json.loads((MOD/'build/assets-0.1.0-2976/BUILD.json').read_text('utf8'));native=json.loads((MOD/'research/native-2976/ASSETS.json').read_text('utf8'))
 for row in assets['outputs']:
  data=(MOD/'build/assets-0.1.0-2976'/row['path']).read_bytes();need(sha(data)==row['sha256'],'HeiLong2 built assets drift')
  group=next(x['group'] for x in native['assets'] if x['path']==row['path']);add(row['path'],group,data,'HeiLong2')
 skin=json.loads((MOD/'build/assets-0.1.0-2976/SKIN-VERIFICATION.json').read_text('utf8'))
 for row in skin['textures']:add(row['path'],row['group'],(MOD/'src/reference-skin'/row['path']).read_bytes(),'HeiLong2 skin')
 for path,data in payload.items():
  p=OUT/'assets'/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
 report={'version':'0.2.0','game_build':2976,'resources':rows,'duplicates_removed':50+28-len(rows),'dragon_gate_restorations':edits,'asi_unchanged':True,'asi_sha256':sha((MOD/'build/heilong2-0.1.0-2976/HeiLong2.asi').read_bytes()),'new_hook_entries':0,'legacy_resources_preserved_except_two_gate_bytes':True,'gameplay_verified':False,'game_source_written':False}
 (OUT/'BUILD.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
 print(json.dumps({'resources':len(rows),'duplicates_removed':report['duplicates_removed'],'restored_gates':edits,'asi_sha256':report['asi_sha256']},ensure_ascii=False))
if __name__=='__main__':main()
