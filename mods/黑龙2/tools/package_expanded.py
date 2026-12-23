"""Stage, verify, then deliver one current merged DMM test ZIP."""
from pathlib import Path
import json,hashlib,zipfile,datetime
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1];OUT=MOD/'build/expanded-0.3.0-2976'
def sha(b):return hashlib.sha256(b).hexdigest()
def load(path):return json.loads((MOD/path).read_text('utf8'))
def verified_zip(path,items):
 with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(items.items()):z.writestr(n,b)
 with zipfile.ZipFile(path) as z:
  assert z.testzip() is None and set(z.namelist())==set(items)
  for n,b in items.items():assert z.read(n)==b

def main():
 block=MOD/'research/load-crash-0.3.0/RELEASE-BLOCK.json'
 if block.exists() and json.loads(block.read_text('utf-8-sig'))['status']!='resolved':
  raise RuntimeError('Full 0.3.0 delivery blocked by confirmed game-load crash; see research/load-crash-0.3.0/README.md. Diagnostic packages only until a verified fix.')
 assets=load('build/expanded-0.3.0-2976/ASSET-BUILD.json');tests=load('build/expanded-0.3.0-2976/VERIFICATION.json');engine=load('build/expanded-0.3.0-2976/BUILD.json');compat=load('research/expanded-0.3.0/COMPATIBILITY.json')
 assert tests['passed'] and tests['flight_fixture_checks']==343 and tests['assets']==125 and tests['damage_policy_checks']==227 and not compat['resource_overlaps'] and not compat['known_overlap']
 payload={'HeiLong2.asi':(MOD/'build/expanded-0.3.0-2976/HeiLong2.asi').read_bytes(),'HeiLong2.ini':(MOD/'src/expanded-flight-0.3.0/HeiLong2.ini').read_bytes(),'LICENSE-FlightFreedom.txt':(MOD/'src/expanded-flight-0.3.0/LICENSE').read_bytes(),'LICENSE-HDE64.txt':(MOD/'src/dependencies/hde64/LICENSE.txt').read_bytes(),'使用说明.txt':(MOD/'README.md').read_bytes(),'资源来源与许可.txt':('米黑色模型贴图来自用户提供的Beige Black Variant By KeithVSmith（https://www.nexusmods.com/crimsondesert/mods/3663）；投射物沿用Wyvern Blackstar Powers，作者字段adaptacao local；原始出处与限制保存于本项目。深暗之星皮肤来自用户提供的lemonheads原包（https://www.nexusmods.com/crimsondesert/mods/356）。仅本地私用整合，公开分发另需取得资源许可。Flight Freedom为MIT v1.1.7固定来源，许可证随包保留。\n').encode('utf8')}
 assert sha(payload['HeiLong2.asi'])==engine['asi_sha256']
 for path,digest in engine['sources'].items():assert sha((MOD/path).read_bytes())==digest
 rows=[]
 for row in assets['resources']:
  data=(OUT/'assets'/row['path']).read_bytes();assert sha(data)==row['sha256'];payload['Resources/files/'+row['path']]=data;rows.append({k:row[k] for k in ['path','package_group','size','sha256']});rows[-1]['format']=row['path'].rsplit('.',1)[1]
 assert len({r['path'] for r in rows})==125
 manifest={'format':'v1','schema_version':1,'kind':'mesh_loose_mod','game':'Crimson Desert','name':'黑龙2（合并测试）','version':'0.3.0','description':'飞龙米黑色外观；双坐骑续航、1.5倍飞行及全部攻击50倍；保留吐息分支修补，游戏效果待验收。','files_root':'files','files_dir':'files','manager_targets':['dmm'],'new_paths':[],'game_build':'1.0.0.2976','file_count':125,'files':rows}
 payload['Resources/manifest.json']=json.dumps(manifest,ensure_ascii=False,indent=2).encode('utf8')
 assert {Path(n).stem for n in payload if n.endswith('.ini')}=={Path(n).stem for n in payload if n.endswith('.asi')}
 items={}
 for relative in ['src','tools','tests','research/expanded-0.3.0','research/flight-2976-baseline','research/native-2976','README.md','research/UPDATE-GUIDE.md','build/expanded-0.3.0-2976/BUILD.json','build/expanded-0.3.0-2976/HeiLong2.asi','build/assets-0.1.0-2976','build/expanded-0.3.0-2976/BUILD.json','build/expanded-0.3.0-2976/VERIFICATION.json','build/expanded-0.3.0-2976/ASSET-BUILD.json','build/expanded-0.3.0-2976/DATA-BUILD.json','build/expanded-0.3.0-2976/FIXTURE-RESULTS.json','build/expanded-0.3.0-2976/assets','build/merge-0.2.0-2976/BUILD.json','build/merge-0.2.0-2976/assets','research/COMPATIBILITY-2976.json']:
  p=MOD/relative
  for f in ([p] if p.is_file() else p.rglob('*')):
   if f.is_file() and '__pycache__' not in f.parts:items[f.relative_to(MOD).as_posix()]=f.read_bytes()
 for f in OUT.glob('*.log'):items[f.relative_to(MOD).as_posix()]=f.read_bytes()
 backup=OUT/'maintenance-source.zip';verified_zip(backup,items)
 package=ROOT/'安装包/黑龙2-0.3.0-2976-测试-DMM.zip';stage=OUT/(package.name+'.building');verified_zip(stage,payload);digest=sha(stage.read_bytes());side=OUT/(package.name+'.sha256.building');side.write_text(digest+'  '+package.name+'\n','utf8');assert side.read_text('utf8').split()[0]==digest
 stage.replace(package);side.replace(Path(str(package)+'.sha256'))
 report={'status':'test_gameplay_pending','package':str(package),'sha256':digest,'asi_sha256':engine['asi_sha256'],'resources':125,'zip_crc_ok':True,'all_file_sha256_verified':True,'ini_asi_same_basename':True,'maintenance_backup_sha256':sha(backup.read_bytes()),'maintenance_backup_files':len(items),'files':[{'path':n,'sha256':sha(b),'size':len(b)} for n,b in sorted(payload.items())],'source_hashes':{n:sha(b) for n,b in items.items()},'gameplay_verified':False,'flame_visual_verified':False,'game_source_written':False,'cleanup':[]}
 # Only stale ZIP/sidecars belonging to this Mod, after the new package passed.
 for folder in [ROOT/'安装包',MOD/'dist',MOD/'build/test-delivery']:
  if not folder.exists():continue
  for old in folder.glob('黑龙2-*.zip'):
   if old==package:continue
   assert old.resolve().is_relative_to(ROOT.resolve())
   report['cleanup'].append({'path':str(old),'sha256':sha(old.read_bytes())});old.unlink();oldside=Path(str(old)+'.sha256')
   if oldside.exists():assert oldside.resolve().is_relative_to(ROOT.resolve());oldside.unlink()
 (MOD/'research/expanded-0.3.0/FINAL-DELIVERY.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8');(OUT/'RELEASE.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8');print(json.dumps({k:report[k] for k in ['package','sha256','resources','maintenance_backup_files','cleanup']},ensure_ascii=False))
if __name__=='__main__':main()
