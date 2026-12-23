"""Read current indices and only the assets required by the four mods."""
from audit_update import ROOT,ENTRIES,closure
import sys,csv,json,hashlib,re
from pathlib import Path
sys.path.insert(0,str(ROOT/'mods/冥想功能/tools'))
sys.path.insert(0,str(ROOT/'mods/冥想功能/research/third_party/crimson-desert-unpacker/python'))
from pamt_readonly import parse_pamt
from paz_crypto import decrypt,lz4_decompress
GAME=Path('E:/Steam/steamapps/common/Crimson Desert')
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 selected={n:{} for n in ENTRIES}
 for n,names in [('火枪免装弹',['sub_pistol_upper.paac']),('取消收武器警惕状态',['basic_upper.paac','basic_lower.paac','common_upper_branchset.paac','common_lower_branchset.paac'])]:
  for p in (ROOT/'mods'/n/'research/extracted').rglob('*.paac'):
   if p.name in names:
    rel=p.relative_to(ROOT/'mods'/n/'research/extracted');selected[n][(rel.parts[0],'/'.join(rel.parts[1:]))]=p
 n='无限生存与风雨项链零冷却'
 for row in json.loads((ROOT/'mods'/n/'research/assets_manifest.json').read_text('utf8')):selected[n][(row['group'],row['path'])]=ROOT/'mods'/n/row['output']
 n='冥想功能';texts='\n'.join(closure(ROOT/'mods'/n,ENTRIES[n]).values())
 manifest=json.loads((ROOT/'mods'/n/'research/extraction_manifest.json').read_text('utf8'))
 for row in manifest.values():
  name=Path(row['path']).name
  if name in texts or 'cd_seq_skill_learned_sword' in name:
   selected[n][(row['group'],row['path'])]=ROOT/'mods'/n/row['output']
 groups={g for d in selected.values() for g,p in d};indices={};indexsha={}
 for g in sorted(groups):
  indices[g]={}
  for p in sorted((GAME/g).glob('*.pamt')):
   indexsha[str(p)]=sha(p.read_bytes())
   indices[g].update({e.path:e for e in parse_pamt(p,str(p.parent))})
 for n,files in selected.items():
  out=ROOT/'mods'/n/'research/update-2850';reports=[]
  for (g,path),prior in files.items():
   e=indices[g].get(path)
   if not e:reports.append({'path':path,'missing':True});continue
   if max(e.orig_size,e.comp_size)>32*1024*1024:raise ValueError('Oversized asset')
   with open(e.paz_file,'rb') as f:f.seek(e.offset);b=f.read(e.comp_size)
   assert len(b)==e.comp_size
   if e.flags>>20==3:b=decrypt(b,Path(path).name)
   else:assert e.flags>>20==0
   if e.comp_size!=e.orig_size:
    assert (e.flags>>16)&15==2;b=lz4_decompress(b,e.orig_size)
   assert len(b)==e.orig_size
   same=prior.read_bytes()==b
   if not same:
    p=out/'assets'/g/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
   reports.append({'path':path,'same':same,'old_sha256':sha(prior.read_bytes()),'new_sha256':sha(b),'archive':e.paz_file,'offset':e.offset,'size':len(b)})
  (out/'resources.json').write_text(json.dumps({'indices':indexsha,'assets':reports},ensure_ascii=False,indent=2),encoding='utf8')
  print(n,len(reports),'assets; changed/missing:',[r['path'] for r in reports if not r.get('same')],flush=True)
if __name__=='__main__':main()
