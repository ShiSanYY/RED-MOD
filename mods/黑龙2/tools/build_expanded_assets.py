"""Build all expanded resources in one candidate, no game deployment."""
from pathlib import Path
import sys,json,hashlib
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1];OUT=MOD/'build/expanded-0.3.0-2976';ROOT=MOD.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def need(c,msg):
 if not c:raise ValueError(msg)
def main():
 OUT.mkdir(exist_ok=True);rows={};data={}
 def add(path,group,b,origin):
  if path in rows:raise ValueError('Conflicting same resource path: '+path)
  rows[path]={'path':path,'package_group':group,'size':len(b),'sha256':sha(b),'origin':origin};data[path]=b
 old=json.loads((MOD/'build/merge-0.2.0-2976/BUILD.json').read_text('utf8'))
 for row in old['resources']:
  if row['origin']!='legacy' or row['path'].endswith(('.dds','.pac','.pac_xml')):continue
  b=(MOD/'build/merge-0.2.0-2976/assets'/row['path']).read_bytes();need(sha(b)==row['sha256'],'Merged logic baseline changed');add(row['path'],row['package_group'],b,'preserved merged logic and native Dragon gates')
 incoming=json.loads((MOD/'src/BEIGE-BLACK-MANIFEST.json').read_text('utf8'))
 for row in incoming['files']:
  group,path=row['path'].split('/',1);b=(MOD/'src/beige-black-3663'/row['path']).read_bytes();need(sha(b)==row['sha256'],'Supplied beige/black input changed');add(path,group,b,'Beige Black Variant By KeithVSmith, Nexus3663')
 skin=json.loads((MOD/'build/assets-0.1.0-2976/SKIN-VERIFICATION.json').read_text('utf8'))
 for row in skin['textures']:add(row['path'],row['group'],(MOD/'src/reference-skin'/row['path']).read_bytes(),'Deepstar accepted original skin input')
 native=json.loads((MOD/'research/native-2976/ASSETS.json').read_text('utf8'))
 profile=json.loads((OUT/'DATA-BUILD.json').read_text('utf8'))
 for row in profile['outputs']:
  b=(OUT/'data'/row['path']).read_bytes();need(sha(b)==row['sha256'],'Expanded data input changed');group=next(x['group'] for x in native['assets'] if x['path']==row['path']);add(row['path'],group,b,'both-mount endurance and 1.5x flight/dive')
 for path,b in data.items():p=OUT/'assets'/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 report={'version':'0.3.0','game_build':2976,'resources':list(rows.values()),'count':len(rows),'whole_old_wyvern_appearance_replaced':True,'deepstar_skin_unchanged':True,'original_dragon_gate_fix_preserved':True,'damage_multiplier':50,'damage_scope':'all negative HP dealt by uniquely owned adult Wyvern or Deepstar source; player/horse/NPC and healing untouched','ini_asi_basename':'HeiLong2','game_source_written':False,'game_effects_verified':False};(OUT/'ASSET-BUILD.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8');print(json.dumps({'resources':len(rows),'incoming_skin_files':len(incoming['files']),'deepstar_textures':len(skin['textures'])},ensure_ascii=False))
if __name__=='__main__':main()
