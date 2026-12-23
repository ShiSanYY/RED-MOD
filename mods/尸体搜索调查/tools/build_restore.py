"""Build an experimental restoration from pinned 2976 copies, never deploy."""
from pathlib import Path
import sys, struct, json, hashlib, zipfile, dataclasses
sys.dont_write_bytecode = True
MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
sys.path.insert(0, str(ROOT/'mods/马上武器安放/research/public/CDMW-Full/tools/placement_studio'))
import paac_layout as layout

VERSION = '0.1.0'
UNCHANGED_ACTIONS = 319
DESCRIPTION = '2976 详细搜尸实验：身体检查后尝试原版翻找事件并退出。游戏效果未验收。'
SCOPE = 'Experimental body success + native Search event + release. Original head/hand examination and cancel retained.'
BASELINES = {
 'basic_upper_interactive.paac': '4af83367c99b2710cb7612281af54d19191225132e585132450519393d737250',
 'basic_upper_interactive.paatt': '4096ff9604001055348d339673ee5ef993f23bdeab89bc93dae6757963b84eab',
 'interactioninfo.staticinfobody': '24f20dddeecb1afde8c6d7e7a2172d21afdb84a505c26ba37d91b6e016987cb3',
 'interactioninfo.staticinfoheader': '5baca1ec6ca7cbdf0873d221ec76608e24657a1dbd47dfbc265dcc8ed75fdb27',
}
CHART = 'actionchart/bin__/upperaction/1_pc/1_phm/basic_upper_interactive.paac'
TABLE = 'gamedata/binarystaticinfo__/bin/interactioninfo.staticinfobody'

def require(ok, message):
 if not ok: raise ValueError(message)

def sha(data): return hashlib.sha256(data).hexdigest()

def source(name):
 p = next((MOD/'research/extracted').rglob(name)); data = p.read_bytes()
 require(sha(data) == BASELINES[name], 'Baseline changed: '+name)
 return data

class Reader(layout.Reader):
 def __init__(self, data):
  super().__init__(data); self.arrays=[]; self.takes=[]; self.times=[]; Reader.last=self
 def take(self, size):
  start=self.pos; result=super().take(size); self.takes.append((start,size)); return result
 def array(self, width, count_code='I'):
  start=self.pos; result=super().array(width,count_code)
  self.arrays.append((width,start+struct.calcsize('<'+count_code),len(result))); return result
 def timed(self):
  self.times.append(self.pos); return super().timed()

layout.Reader = Reader

def inspect(data):
 parsed=layout.read_layout(data); r=Reader.last
 j=next(i for i,a in enumerate(r.arrays) if a[0]==52)
 directs=r.arrays[j]; inputs=r.arrays[j+2]
 blocks=[(o,s) for o,s in r.takes if s==330*276]
 require(len(blocks)==1, 'Graph block is ambiguous')
 graphs={}
 for n in range(330):
  o=blocks[0][0]+n*276; key=struct.unpack_from('<I',data,o+24)[0]
  require(key not in graphs,'Duplicate graph key')
  graphs[key]={'offset':o,'state':struct.unpack_from('<I',data,o+84)[0],
               'first':struct.unpack_from('<H',data,o+224)[0],
               'count':struct.unpack_from('<H',data,o+228)[0]}
 return parsed,r,directs,inputs,graphs

def build_chart(original):
 require(sha(original)==BASELINES['basic_upper_interactive.paac'],'Unsupported chart')
 parsed,r,directs,inputs,graphs=inspect(original)
 require(len(parsed[0])==321 and directs[2]//52==331,'Unexpected chart layout')
 edits=[]
 def edit(offset,old,new,label):
  require(original[offset:offset+len(old)]==old,'Mismatch: '+label)
  edits.append((offset,old,new,label))
 # Preserve both input condition spans and their key guides; replace only targets.
 for idx,oldkey,newkey in ((313,0x0f9baf24,0xb4a07cef),(316,0xc47d3996,0x2a06f4b3)):
  edit(directs[1]+idx*52+20,struct.pack('<I',oldkey),struct.pack('<I',newkey),'body-success target')
 # A new completion-only link avoids altering shared return-to-selection links.
 complete=bytearray(original[directs[1]+282*52:directs[1]+283*52])
 require(struct.unpack_from('<I',complete,20)[0]==0xdfafc6f4,'Completion source mismatch')
 struct.pack_into('<I',complete,20,0x456d1fbc)
 edit(directs[1]-4,struct.pack('<I',331),struct.pack('<I',332),'append completion count')
 edit(directs[1]+directs[2],b'',bytes(complete),'append completion to release')
 for key,state in ((0xb4a07cef,299),(0x2a06f4b3,302)):
  g=graphs[key]; require(g['state']==state and g['count']==2,'Success graph changed')
  o=inputs[1]+(g['first']+1)*28
  require(original[o+25]==1,'Unexpected success transition type')
  edit(o+12,struct.pack('<H',282),struct.pack('<H',331),'success exits instead of repeating')
  require(not parsed[0][state].events,'Success already has events')
  # Reuse the exact event used by original short Search; PAATT is unchanged.
  ref=parsed[0][85].events[1]
  require(ref.word_offset==1855 and ref.condition==0xffffffff,'Original search event changed')
  when=parsed[0][state].duration*0.60
  new=b'\x01'+struct.pack('<ffIII',when,-1.0,ref.word_offset,0,ref.condition)
  edit(r.times[state],b'\x00',new,'one original Search event in successful body animation')
 # All offsets are anchored to the original file, so insertions cannot drift edits.
 result=bytearray(original)
 for offset,old,new,label in sorted(edits,reverse=True):result[offset:offset+len(old)]=new
 result=bytes(result); newparsed,nr,nd,ni,ng=inspect(result)
 require(newparsed[1:]==parsed[1:],'String tables/event payload/global events changed')
 for i,(a,b) in enumerate(zip(parsed[0],newparsed[0])):
  require(a==b if i not in (299,302) else dataclasses.replace(b,events=())==a,'Unexpected action changed')
 require(nd[2]==directs[2]+52,'Direct count not rebuilt')
 # Reverse every edit, accounting for insertion shifts; recover all original bytes.
 shift=0; shifted=[]
 for o,old,new,label in sorted(edits):shifted.append((o+shift,old,new,label));shift+=len(new)-len(old)
 back=bytearray(result)
 for o,old,new,label in sorted(shifted,reverse=True):
  require(back[o:o+len(new)]==new,'Reverse validation mismatch')
  back[o:o+len(new)]=old
 require(bytes(back)==original,'Unrelated byte change')
 return result,[{'offset':o,'original':old.hex(),'patched':new.hex(),'purpose':label} for o,old,new,label in sorted(edits)]

def build_interactions(body,header):
 require(sha(body)==BASELINES['interactioninfo.staticinfobody'],'Unsupported interactions')
 require(sha(header)==BASELINES['interactioninfo.staticinfoheader'],'Unsupported interaction header')
 count=struct.unpack_from('<H',header)[0]
 require(count==437 and len(header)==2+count*8,'Interaction header invalid')
 rows=list(struct.iter_unpack('<II',header[2:])); offsets=[o for k,o in rows]+[len(body)]
 require(offsets==sorted(set(offsets)),'Interaction boundaries invalid')
 result=bytearray(body); changes=[]
 for i,(key,o) in enumerate(rows):
  require(struct.unpack_from('<I',body,o)[0]==key,'Interaction key mismatch')
  if key not in (12,1000009):continue
  n=struct.unpack_from('<I',body,o+4)[0];name=body[o+8:o+8+n].decode()
  require(name==({12:'Dead_Loot',1000009:'Dead_Loot_Simple'}[key]),'Interaction name mismatch')
  record=body[o:offsets[i+1]];oldkey={12:0xd346144f,1000009:0x5c093287}[key]
  needle=struct.pack('<QQ',0xff3448f0,oldkey)
  require(record.count(needle)==1,'Ambiguous interaction action reference')
  at=o+record.index(needle)+8
  result[at:at+4]=struct.pack('<I',0xddce0f46)
  changes.append({'key':key,'name':name,'record_offset':o,'record_size':len(record),'offset':at,
                  'original':body[at:at+4].hex(),'patched':result[at:at+4].hex()})
 require(len(changes)==2,'Missing player search entries')
 allowed={c['offset']+i for c in changes for i in range(4)}
 require(all(a==b or i in allowed for i,(a,b) in enumerate(zip(body,result))),'Other interaction changed')
 return bytes(result),changes

def main():
 build=MOD/f'build/restore-{VERSION}';payload=build/'payload';payload.mkdir(parents=True,exist_ok=True)
 originals={n:source(n) for n in BASELINES}
 chart,chart_edits=build_chart(originals['basic_upper_interactive.paac'])
 table,table_edits=build_interactions(originals['interactioninfo.staticinfobody'],originals['interactioninfo.staticinfoheader'])
 # Independent existing long/short Search records have identical payload after key.
 attack=originals['basic_upper_interactive.paatt']
 require(attack[0x468d+4:0x468d+297]==attack[0x52d9+4:0x52d9+297], 'Search event definitions differ')
 rejected=[]
 for label,fn in (
  ('changed chart',lambda:build_chart(originals['basic_upper_interactive.paac'][:-1]+b'\xff')),
  ('truncated chart',lambda:build_chart(originals['basic_upper_interactive.paac'][:-1])),
  ('changed interaction',lambda:build_interactions(b'\xff'+originals['interactioninfo.staticinfobody'][1:],originals['interactioninfo.staticinfoheader'])),
  ('truncated header',lambda:build_interactions(originals['interactioninfo.staticinfobody'],originals['interactioninfo.staticinfoheader'][:-1]))):
  try:fn()
  except ValueError:rejected.append(label)
  else:raise ValueError('Failed to reject '+label)
 files=[]
 for path,group,data in ((CHART,'0010',chart),(TABLE,'0008',table)):
  p=payload/'Resources/files'/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
  files.append({'path':path,'package_group':group,'format':Path(path).suffix[1:],'size':len(data),'sha256':sha(data)})
 manifest={'format':'v1','schema_version':1,'kind':'mesh_loose_mod','game':'Crimson Desert',
  'name':'尸体搜索恢复（测试）','version':VERSION,'description':DESCRIPTION,
  'files_root':'files','files_dir':'files','manager_targets':['dmm'],'new_paths':[],
  'game_build':'1.0.0.2976','file_count':len(files),'files':files}
 (payload/'Resources/manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
 (payload/'使用说明.txt').write_text((MOD/'research/恢复测试说明.md').read_text('utf8'),encoding='utf8')
 # Path-level conflict check against all current deliveries, not just this directory.
 conflicts=[];checked=[]
 delivery=ROOT/'安装包';delivery.mkdir(exist_ok=True)
 for zpath in delivery.glob('*.zip'):
  if zpath.name.startswith('尸体搜索恢复-'):continue
  checked.append(zpath.name)
  with zipfile.ZipFile(zpath) as z:
   for name in z.namelist():
    if name.startswith('Resources/files/') and name.removeprefix('Resources/files/').lower() in (CHART.lower(),TABLE.lower()):conflicts.append([zpath.name,name])
    if name.endswith('.json'):
     data=json.loads(z.read(name))
     for patch in data.get('patches',[]):
      if patch.get('game_file','').lower() in (CHART.lower(),TABLE.lower()):conflicts.append([zpath.name,patch['game_file']])
 require(not conflicts,'Current delivery resource conflicts: '+str(conflicts))
 package=delivery/f'尸体搜索恢复-{VERSION}-2976-测试-DMM.zip'
 with zipfile.ZipFile(package,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for p in sorted(payload.rglob('*')):
   if p.is_file():z.write(p,p.relative_to(payload).as_posix())
 with zipfile.ZipFile(package) as z:
  require(z.testzip() is None,'ZIP CRC error')
  for f in files:require(sha(z.read('Resources/files/'+f['path']))==f['sha256'],'Packaged resource mismatch')
  require(not any(n.endswith(('.asi','.ini')) for n in z.namelist()),'Unexpected runtime module')
 digest=sha(package.read_bytes());package.with_suffix('.zip.sha256').write_text(digest+'  '+package.name+'\n',encoding='utf8')
 report={'version':VERSION,'game_build':2976,'status':'offline_verified_gameplay_unverified',
  'baseline_sha256':BASELINES,'chart_edits':chart_edits,'interaction_edits':table_edits,
  'files':files,'rejected_invalid_inputs':rejected,'checked_delivery_packages':checked,
  'resource_conflicts':conflicts,'native_hooks':[],'package':str(package),'package_sha256':digest,
  'checks':['full PAAC consumption',f'unchanged {UNCHANGED_ACTIONS} action records','unchanged event payload and string tables',
            'byte-exact reverse restoration','only two interaction action keys changed','original long/short search payload equal',
            'ZIP CRC and per-file SHA256'],
  'unverified':['DMM mounting','actual entry and input','paired corpse animation','inventory award and single-use behavior','cancel and interruption cleanup','other protagonists'],
  'scope':SCOPE}
 (build/'VERIFICATION.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps({'package':str(package),'sha256':digest,'chart_size':len(chart),'table_edits':table_edits,'rejection_tests':len(rejected)},ensure_ascii=True))

if __name__=='__main__':main()
