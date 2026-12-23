from pathlib import Path
import json,hashlib,zipfile
M=Path(__file__).resolve().parents[1];R=M.parents[1];B=M/'build/load-fix-0.3.2-2976';D=M/'research/load-crash-0.3.0';S=M/'src/load-fix-0.3.2'
def sha(b):return hashlib.sha256(b).hexdigest()
def checkzip(p,items):
 with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(items.items()):z.writestr(n,b)
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None and set(z.namelist())==set(items)
  assert all(z.read(n)==b for n,b in items.items())
def main():
 v=json.loads((B/'FIX-VERIFICATION.json').read_text('utf8'));t=json.loads((B/'VERIFICATION.json').read_text('utf8'));a=json.loads((B/'ASSET-BUILD.json').read_text('utf8'));engine=json.loads((B/'BUILD.json').read_text('utf8'));abi=json.loads((D/'NATIVE-ABI-11.json').read_text('utf8'))
 assert v['passed'] and v['old_original_code_rejected_by_same_native_fixture'] and v['abi11_checks']==13 and v['actual_crash_shape_regression'] and abi['correct_arguments']==11
 assert t['passed'] and t['checks']==800 and t['assets']==125 and not t['resource_overlaps'] and not t['new_damage_entry']['other_hook_overlaps']
 for p,h in engine['sources'].items():assert sha((M/p).read_bytes())==h
 payload={'HeiLong2.asi':(B/'HeiLong2.asi').read_bytes(),'HeiLong2.ini':(S/'HeiLong2.ini').read_bytes(),'LICENSE-FlightFreedom.txt':(S/'LICENSE').read_bytes(),'LICENSE-HDE64.txt':(M/'src/dependencies/hde64/LICENSE.txt').read_bytes(),'使用说明.txt':(M/'README.md').read_bytes()};assert sha(payload['HeiLong2.asi'])==v['asi_sha256']==engine['asi_sha256']
 original=M/'build/load-crash-0.3.0/黑龙2-0.3.0-2976-测试-DMM.zip'
 with zipfile.ZipFile(original) as z:
  assert z.testzip() is None;manifest=json.loads(z.read('Resources/manifest.json'));payload['资源来源与许可.txt']=z.read('资源来源与许可.txt')
  for row in a['resources']:
   data=(B/'assets'/row['path']).read_bytes();assert sha(data)==row['sha256'] and data==z.read('Resources/files/'+row['path']);payload['Resources/files/'+row['path']]=data
 manifest['name']='黑龙2（读档修复测试）';manifest['version']='0.3.2';manifest['description']='修正伤害钩子11参数转发导致读档崩溃；原125资源、双坐骑续航/1.5倍飞行/全部攻击50倍及米黑色外观保持，游戏验收待完成。';assert manifest['file_count']==125
 payload['Resources/manifest.json']=json.dumps(manifest,ensure_ascii=False,indent=2).encode('utf8');assert len(payload)==132
 assert {Path(x).stem for x in payload if x.endswith('.ini')}=={Path(x).stem for x in payload if x.endswith('.asi')}
 # Retain complete previous independent maintenance inputs, then overlay the new implementation.
 with zipfile.ZipFile(M/'build/expanded-0.3.0-2976/maintenance-source.zip') as z:
  assert z.testzip() is None;maintenance={n:z.read(n) for n in z.namelist()}
 for rel in ['src/load-trace-0.3.1','src/load-fix-0.3.2','tools','tests','README.md','research/UPDATE-GUIDE.md','research/load-crash-0.3.0/NATIVE-ABI-11.json','research/load-crash-0.3.0/FIX-SOURCE-DIFF.json','research/load-crash-0.3.0/README.md','research/load-crash-0.3.0/RELEASE-BLOCK.json']:
  p=M/rel
  for f in ([p] if p.is_file() else p.rglob('*')):
   if f.is_file() and '__pycache__' not in f.parts:maintenance[f.relative_to(M).as_posix()]=f.read_bytes()
 for f in B.glob('*'):
  if f.is_file() and f.suffix in ['.asi','.json','.log']:maintenance[f.relative_to(M).as_posix()]=f.read_bytes()
 for f in (B/'generated').glob('*.h'):maintenance[f.relative_to(M).as_posix()]=f.read_bytes()
 backup=B/'maintenance-fixed-source.zip';checkzip(backup,maintenance)
 name='黑龙2-0.3.2-2976-测试-DMM.zip';stage=B/name;checkzip(stage,payload);target=R/'安装包'/name;target.write_bytes(stage.read_bytes());digest=sha(target.read_bytes());assert digest==sha(stage.read_bytes());side=Path(str(target)+'.sha256');side.write_text(digest+'  '+name+'\n','utf8');assert side.read_text('utf8').split()[0]==digest
 cleanup=[]
 for old in (R/'安装包').glob('黑龙2-*.zip'):
  if old==target:continue
  kept=B/'previous-delivery'/old.name;kept.parent.mkdir(exist_ok=True);kept.write_bytes(old.read_bytes());assert kept.read_bytes()==old.read_bytes();oldside=Path(str(old)+'.sha256')
  if oldside.exists():ks=Path(str(kept)+'.sha256');ks.write_bytes(oldside.read_bytes());assert ks.read_bytes()==oldside.read_bytes()
  assert old.resolve().is_relative_to((R/'安装包').resolve());cleanup.append({'path':str(old),'sha256':sha(old.read_bytes())});old.unlink()
  if oldside.exists():assert oldside.resolve().is_relative_to((R/'安装包').resolve());oldside.unlink()
 report={'status':'load_fix_offline_verified_game_acceptance_pending','version':'0.3.2','package':str(target),'sha256':digest,'asi_sha256':engine['asi_sha256'],'resources':125,'all_resource_payloads_identical_to_0_3_0':True,'native_abi_arguments':11,'old_abi10_reproduced_failure':True,'files':[{'path':n,'size':len(b),'sha256':sha(b)} for n,b in sorted(payload.items())],'source_hashes':engine['sources'],'maintenance_files':len(maintenance),'maintenance_sha256':sha(backup.read_bytes()),'crc_sha_sidecar_passed':True,'ini_asi_same_basename':True,'verification':v,'cleanup':cleanup,'game_fix_verified':False,'game_source_written':False,'real_save_written':False}
 (B/'RELEASE.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8');(D/'FIX-DELIVERY.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8');print(json.dumps({k:report[k] for k in ['package','sha256','asi_sha256','resources','maintenance_files','cleanup']},ensure_ascii=False))
if __name__=='__main__':main()
