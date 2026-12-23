from pathlib import Path
import json,hashlib,zipfile
M=Path(__file__).resolve().parents[1];R=M.parents[1];B=M/'build/full-flight-0.3.6-2976';D=M/'research/full-flight-0.3.6';S=M/'src/full-flight-0.3.6'
def sha(b):return hashlib.sha256(b).hexdigest()
def zipcheck(p,items):
 with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(items.items()):z.writestr(n,b)
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None and set(z.namelist())==set(items)
  for n,b in items.items():assert sha(z.read(n))==sha(b)
def main():
 v=json.loads((B/'BUILD.json').read_text('utf8'));rv=json.loads((B/'RESOURCE-VERIFICATION.json').read_text('utf8'));a=json.loads((B/'ASSET-BUILD.json').read_text('utf8'));live=json.loads((D/'COMPATIBILITY-LIVE.json').read_text('utf8'));formal=json.loads((M/'research/formal-0.3.5/DELIVERY.json').read_text('utf8'));old=B/'previous-delivery'/Path(formal['package']).name;assert sha(old.read_bytes())==formal['sha256']
 assert v['passed'] and v['checks']['abi11']==13 and v['checks']['policy']==131 and v['checks']['trace']==4 and len(v['checks']['flight'])==14
 assert rv['passed'] and rv['checks']==7342 and not rv['resource_overlaps'] and not live['known_overlaps'] and len(live['restored_entries'])==4 and all(x['unmodified'] for x in live['restored_entries'])
 assert a['speed_ratio']==2 and a['count']==27
 for n,h in v['sources'].items():assert sha((M/n).read_bytes())==h
 payload={'HeiLong2.asi':(B/'HeiLong2.asi').read_bytes(),'HeiLong2.ini':(S/'HeiLong2.ini').read_bytes(),'LICENSE-FlightFreedom.txt':(S/'LICENSE').read_bytes(),'LICENSE-HDE64.txt':(M/'src/dependencies/hde64/LICENSE.txt').read_bytes(),'使用说明.txt':(M/'README.md').read_bytes()};assert sha(payload['HeiLong2.asi'])==v['asi_sha256']
 changed=[]
 with zipfile.ZipFile(old) as z:
  assert z.testzip() is None;mf=json.loads(z.read('Resources/manifest.json'));payload['资源来源与许可.txt']=z.read('资源来源与许可.txt');oldrows={r['path']:r for r in mf['files']}
  rows=[]
  for r in a['resources']:
   b=(B/'assets'/r['path']).read_bytes();assert sha(b)==r['sha256'];n='Resources/files/'+r['path'];payload[n]=b
   if b!=z.read(n):changed.append(r['path'])
   row=dict(oldrows[r['path']]);row.update({k:r[k] for k in ['path','package_group','size','sha256']});rows.append(row)
 assert changed==['actionchart/bin__/loweraction/2_mon/m0004_ride_dragon_lower.paac']
 mf.update(name='黑龙2（自由飞行与2倍速度测试）',version='0.3.6',description='恢复原四项自由飞行功能，允许影响飞龙；深暗之星速度2倍，伤害100倍。其他飞龙修改不恢复。',files=rows,file_count=27);payload['Resources/manifest.json']=json.dumps(mf,ensure_ascii=False,indent=2).encode('utf8');assert len(payload)==34
 assert {Path(n).stem for n in payload if n.endswith('.ini')}=={Path(n).stem for n in payload if n.endswith('.asi')}
 oldrelease=json.loads((M/'research/star-only-0.3.5/DELIVERY.json').read_text('utf8'));basezip=M/'build/accepted-0.3.5-2976/maintenance-accepted-source.zip';assert sha(basezip.read_bytes())==oldrelease['maintenance_sha256']
 with zipfile.ZipFile(basezip) as z:
  assert z.testzip() is None
  for n,h in oldrelease['maintenance_items_sha256'].items():assert sha(z.read(n))==h
 overlay={}
 for rel in ['src/full-flight-0.3.6','tools','tests','README.md','research/UPDATE-GUIDE.md','research/full-flight-0.3.6']:
  p=M/rel
  for f in ([p] if p.is_file() else p.rglob('*')):
   if f.is_file() and '__pycache__' not in f.parts:overlay[f.relative_to(M).as_posix()]=f.read_bytes()
 for f in B.rglob('*'):
  if f.is_file() and not any(x in f.parts for x in ['zig-global','zig-local','runtime-data']) and f.suffix in ['.json','.log','.h','.asi','.paac','.staticinfobody','.dds']:overlay[f.relative_to(M).as_posix()]=f.read_bytes()
 overlay['SOURCE-BASELINE.json']=json.dumps({'source_base':str(basezip),'sha256':oldrelease['maintenance_sha256'],'items':len(oldrelease['maintenance_items_sha256']),'restore_order':'extract base then overlay','accepted_0_3_5_formal_zip_sha256':formal['sha256']},indent=2).encode('utf8')
 backup=B/'maintenance-full-flight-overlay.zip';zipcheck(backup,overlay)
 name='黑龙2-0.3.6-2976-测试-DMM.zip';stage=B/name;zipcheck(stage,payload);target=R/'安装包'/name;target.write_bytes(stage.read_bytes());digest=sha(target.read_bytes());assert digest==sha(stage.read_bytes());side=Path(str(target)+'.sha256');side.write_text(digest+'  '+name+'\n','utf8');assert side.read_text('utf8').split()[0]==digest
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None
  for n,b in payload.items():assert sha(z.read(n))==sha(b)
 cleanup=[]
 for p in (R/'安装包').glob('黑龙2-*.zip'):
  if p==target:continue
  assert p.resolve().is_relative_to((R/'安装包').resolve());kept=B/'previous-delivery'/p.name;kept.parent.mkdir(exist_ok=True);kept.write_bytes(p.read_bytes());assert kept.read_bytes()==p.read_bytes();ps=Path(str(p)+'.sha256')
  if ps.exists():ks=Path(str(kept)+'.sha256');ks.write_bytes(ps.read_bytes());assert ks.read_bytes()==ps.read_bytes()
  cleanup.append({'path':str(p),'sha256':sha(p.read_bytes())});p.unlink()
  if ps.exists():assert ps.resolve().is_relative_to((R/'安装包').resolve());ps.unlink()
 report={'version':'0.3.6','status':'test_game_pending','package':str(target),'sha256':digest,'asi_sha256':v['asi_sha256'],'resources':27,'payload_files':34,'files':{n:sha(b) for n,b in payload.items()},'source_files':v['sources'],'speed_multiplier':2,'damage_multiplier':100,'restored_shared_flight_features':4,'other_26_resources_unchanged_from_accepted_formal':True,'changed_resource':changed,'source_base_sha256':oldrelease['maintenance_sha256'],'source_base_items':len(oldrelease['maintenance_items_sha256']),'overlay_sha256':sha(backup.read_bytes()),'overlay_items':len(overlay),'overlay_files':{n:sha(b) for n,b in overlay.items()},'crc_each_sha_sidecar_verified':True,'verification':v['checks'],'resource_verification':rv,'cleanup':cleanup,'game_effects_verified':False,'game_source_written':False,'real_save_written':False}
 for p in [B/'RELEASE.json',D/'DELIVERY.json']:p.write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
 print(json.dumps({k:report[k] for k in ['sha256','asi_sha256','source_base_items','overlay_items','speed_multiplier','restored_shared_flight_features']},ensure_ascii=True))
if __name__=='__main__':main()
