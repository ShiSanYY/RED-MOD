"""Extract selected read-only game models and build local preview geometry."""
from pathlib import Path
import sys, struct, json, hashlib, urllib.request, types
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1];OUT=MOD/'preview';ASSETS=OUT/'assets'
ASSETS.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'mods/冥想功能/tools'))
sys.path.insert(0,str(MOD/'research/third_party/crimson-desert-model-browser'))
from pamt_readonly import parse_pamt
def block_decompress(data,uncompressed_size):
 out=bytearray();p=0
 while p<len(data):
  token=data[p];p+=1;n=token>>4
  if n==15:
   while True:
    extra=data[p];p+=1;n+=extra
    if extra!=255:break
  assert p+n<=len(data) and len(out)+n<=uncompressed_size
  out.extend(data[p:p+n]);p+=n
  if p==len(data):break
  distance=int.from_bytes(data[p:p+2],'little');p+=2;assert 0<distance<=len(out)
  n=(token&15)+4
  if (token&15)==15:
   while True:
    extra=data[p];p+=1;n+=extra
    if extra!=255:break
  assert len(out)+n<=uncompressed_size
  for _ in range(n):out.append(out[-distance])
 assert len(out)==uncompressed_size
 return bytes(out)
# Use the bundled Python/Numpy without installing packages into another Mod.
lz4=types.ModuleType('lz4');lz4.block=types.ModuleType('lz4.block');lz4.block.decompress=block_decompress
sys.modules['lz4']=lz4;sys.modules['lz4.block']=lz4.block
from pac_parser import PacParser,decompress_type1_pac
import numpy as np
GAME=Path('E:/Steam/steamapps/common/Crimson Desert')
names={'horse':'cd_r0002_00_horse_body_0002.pac','saddle':'cd_r0002_00_horse_saddle_0001.pac',
 'sword':'cd_phm_02_sword_0001.pac','scabbard':'cd_phm_02_sword_0001_in.pac'}
entries={Path(e.path).name:e for e in parse_pamt(GAME/'0009/0.pamt',GAME/'0009') if e.path.startswith('character/model/') and Path(e.path).name in names.values()}
assert set(entries)==set(names.values())
manifest={'source_build':2850,'models':{},'parser_commit':(MOD/'research/third_party/crimson-desert-model-browser/COMMIT.txt').read_text()}
for role,name in names.items():
 e=entries[name];source=Path(e.paz_file).resolve();assert source.is_relative_to(GAME.resolve()) and e.comp_size<32*1024*1024
 with source.open('rb') as f:f.seek(e.offset);raw=f.read(e.comp_size)
 assert len(raw)==e.comp_size and raw[:4]==b'PAR '
 copy=MOD/'research/preview-source'/name;copy.parent.mkdir(parents=True,exist_ok=True);copy.write_bytes(raw)
 data=decompress_type1_pac(copy.read_bytes(),e.orig_size)
 model=PacParser().parse(data,lods=[0]);binary=bytearray();parts=[];vertices=[]
 for sm in model.submeshes:
  vb,ib=sm.lods[0];pos=vb.positions.astype('<f4');norm=vb.normals.astype('<f4');idx=ib.indices.astype('<u4')
  assert len(idx)%3==0 and idx.max()<len(pos) and np.isfinite(pos).all()
  part={'name':sm.name,'material':sm.material_name,'vertices':len(pos),'indices':len(idx),'offset':len(binary)}
  for array in (pos,norm,idx):binary.extend(array.tobytes())
  vertices.append(pos);parts.append(part)
 bounds=np.concatenate(vertices)
 (ASSETS/(role+'.bin')).write_bytes(binary)
 manifest['models'][role]={'asset':e.path,'source_archive':str(source),'source_offset':e.offset,
  'source_sha256':hashlib.sha256(raw).hexdigest(),'geometry_sha256':hashlib.sha256(binary).hexdigest(),
  'file':role+'.bin','parts':parts,'min':bounds.min(axis=0).tolist(),'max':bounds.max(axis=0).tolist(),'warnings':model.warnings}
 print(role,manifest['models'][role]['min'],manifest['models'][role]['max'],sum(len(v) for v in vertices),model.warnings,flush=True)
(ASSETS/'models.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
vendor=OUT/'vendor';vendor.mkdir(exist_ok=True)
for target,url in [('three.module.js','https://cdn.jsdelivr.net/npm/three@0.160.1/build/three.module.js'),
 ('OrbitControls.js','https://cdn.jsdelivr.net/npm/three@0.160.1/examples/jsm/controls/OrbitControls.js'),
 ('THREE-LICENSE.txt','https://cdn.jsdelivr.net/npm/three@0.160.1/LICENSE')]:
 p=vendor/target
 if not p.exists():p.write_bytes(urllib.request.urlopen(url,timeout=25).read())
print('Preview geometry and pinned viewer dependencies prepared; no game writes.')
