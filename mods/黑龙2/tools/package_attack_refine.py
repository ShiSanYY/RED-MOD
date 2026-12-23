from pathlib import Path
import json,hashlib,zipfile
M=Path(__file__).resolve().parents[1];R=M.parents[1];B=M/'build/attack-refine-0.3.3-2976';D=M/'research/attack-refine-0.3.3';S=M/'src/attack-refine-0.3.3'
def sha(b):return hashlib.sha256(b).hexdigest()
def zipcheck(p,items):
 with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(items.items()):z.writestr(n,b)
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None and set(z.namelist())==set(items)
  assert all(z.read(n)==b for n,b in items.items())
def main():
 v=json.loads((B/'FIX-VERIFICATION.json').read_text('utf8'));t=json.loads((B/'VERIFICATION.json').read_text('utf8'));a=json.loads((B/'ASSET-BUILD.json').read_text('utf8'));engine=json.loads((B/'BUILD.json').read_text('utf8'));breath=json.loads((B/'BREATH-TOPOLOGY-VERIFICATION.json').read_text('utf8'));contract=json.loads((D/'SOURCE-CONTRACT.json').read_text('utf8'))
 assert v['passed'] and v['old_source_root_code_rejected_by_same_native_actor_fixture'] and v['abi11_checks']==13 and v['damage_policy_checks']==228
 assert t['passed'] and t['checks']==800 and t['assets']==125 and not t['resource_overlaps'] and not t['new_damage_entry']['other_hook_overlaps']
 assert breath['passed'] and breath['topology_cases']==24 and breath['native_graph_ranges_verified']==132 and contract['same_11_argument_abi_preserved']
 for p,h in engine['sources'].items():assert sha((M/p).read_bytes())==h
 original=M/'build/accepted-load-0.3.2-2976/黑龙2-0.3.2-2976-测试-DMM.zip';accepted=json.loads((M/'build/accepted-load-0.3.2-2976/ACCEPTANCE-0.3.2.json').read_text('utf8'));assert sha(original.read_bytes())==accepted['zip_sha256']
 payload={'HeiLong2.asi':(B/'HeiLong2.asi').read_bytes(),'HeiLong2.ini':(S/'HeiLong2.ini').read_bytes(),'LICENSE-FlightFreedom.txt':(S/'LICENSE').read_bytes(),'LICENSE-HDE64.txt':(M/'src/dependencies/hde64/LICENSE.txt').read_bytes(),'使用说明.txt':(M/'README.md').read_bytes()};assert sha(payload['HeiLong2.asi'])==v['asi_sha256']==engine['asi_sha256']
 changed=[]
 with zipfile.ZipFile(original) as z:
  assert z.testzip() is None;manifest=json.loads(z.read('Resources/manifest.json'));payload['资源来源与许可.txt']=z.read('资源来源与许可.txt')
  for row in a['resources']:
   n='Resources/files/'+row['path'];data=(B/'assets'/row['path']).read_bytes();assert sha(data)==row['sha256'];payload[n]=data
   if data!=z.read(n):changed.append(row['path'])
 assert changed==['actionchart/bin__/upperaction/2_mon/m0004_ride_dragon_upper.paac']
 manifest['name']='黑龙2（伤害与飞龙吐息修补测试）';manifest['version']='0.3.3';manifest['description']='纠正攻击角色来源识别，飞龙两分支加入原生吐息输入；保留读档修复及双坐骑50倍范围，实际四种攻击命中/画面待验收。';assert manifest['file_count']==125
 rows={r['path']:r for r in a['resources']}
 for row in manifest['files']:
  current=rows[row['path']];row['size']=current['size'];row['sha256']=current['sha256']
 payload['Resources/manifest.json']=json.dumps(manifest,ensure_ascii=False,indent=2).encode('utf8');assert len(payload)==132
 assert {Path(n).stem for n in payload if n.endswith('.ini')}=={Path(n).stem for n in payload if n.endswith('.asi')}
 with zipfile.ZipFile(M/'build/load-fix-0.3.2-2976/maintenance-fixed-source.zip') as z:
  assert z.testzip() is None;maintenance={n:z.read(n) for n in z.namelist()}
 for rel in ['src/attack-refine-0.3.3','tools','tests','README.md','research/UPDATE-GUIDE.md','research/attack-refine-0.3.3']:
  p=M/rel
  for f in ([p] if p.is_file() else p.rglob('*')):
   if f.is_file() and '__pycache__' not in f.parts and f.name!='0.3.2-observed.log':maintenance[f.relative_to(M).as_posix()]=f.read_bytes()
 for f in B.glob('*'):
  if f.is_file() and f.suffix in ['.asi','.json','.log']:maintenance[f.relative_to(M).as_posix()]=f.read_bytes()
 for f in (B/'generated').glob('*.h'):maintenance[f.relative_to(M).as_posix()]=f.read_bytes()
 for f in (B/'assets').rglob('*'):
  if f.is_file():maintenance[f.relative_to(M).as_posix()]=f.read_bytes()
 backup=B/'maintenance-attack-source.zip';zipcheck(backup,maintenance)
 name='黑龙2-0.3.3-2976-测试-DMM.zip';stage=B/name;zipcheck(stage,payload);target=R/'安装包'/name;target.write_bytes(stage.read_bytes());digest=sha(target.read_bytes());assert digest==sha(stage.read_bytes());side=Path(str(target)+'.sha256');side.write_text(digest+'  '+name+'\n','utf8');assert side.read_text('utf8').split()[0]==digest
 cleanup=[]
 for old in (R/'安装包').glob('黑龙2-*.zip'):
  if old==target:continue
  kept=B/'previous-delivery'/old.name;kept.parent.mkdir(exist_ok=True);kept.write_bytes(old.read_bytes());assert kept.read_bytes()==old.read_bytes();oldside=Path(str(old)+'.sha256')
  if oldside.exists():ks=Path(str(kept)+'.sha256');ks.write_bytes(oldside.read_bytes());assert ks.read_bytes()==oldside.read_bytes()
  assert old.resolve().is_relative_to((R/'安装包').resolve());cleanup.append({'path':str(old),'sha256':sha(old.read_bytes())});old.unlink()
  if oldside.exists():assert oldside.resolve().is_relative_to((R/'安装包').resolve());oldside.unlink()
 report={'status':'attack_multiplier_and_Wyvern_breath_game_pending','version':'0.3.3','package':str(target),'sha256':digest,'asi_sha256':engine['asi_sha256'],'resources':125,'changed_resource_paths':changed,'other_124_resource_payloads_identical_to_accepted_0_3_2':True,'native_abi_arguments':11,'source_contract_native_verified':True,'files':[{'path':n,'size':len(b),'sha256':sha(b)} for n,b in sorted(payload.items())],'source_hashes':engine['sources'],'maintenance_files':len(maintenance),'maintenance_sha256':sha(backup.read_bytes()),'crc_sha_sidecar_passed':True,'ini_asi_same_basename':True,'verification':v,'breath_verification':breath,'cleanup':cleanup,'game_attack_multiplier_verified':False,'game_Wyvern_breath_verified':False,'game_source_written':False,'real_save_written':False}
 (B/'RELEASE.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8');(D/'DELIVERY.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8');print(json.dumps({k:report[k] for k in ['package','sha256','asi_sha256','resources','maintenance_files','cleanup']},ensure_ascii=False))
if __name__=='__main__':main()
