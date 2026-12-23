from pathlib import Path
import json,hashlib,zipfile
M=Path(__file__).resolve().parents[1];R=M.parents[1];B=M/'build/star-only-0.3.5-2976';D=M/'research/star-only-0.3.5';S=M/'src/star-only-0.3.5'
def sha(b):return hashlib.sha256(b).hexdigest()
def zipcheck(p,items):
 with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(items.items()):z.writestr(n,b)
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None and set(z.namelist())==set(items)
  for n,b in items.items():assert sha(z.read(n))==sha(b)
def main():
 v=json.loads((B/'BUILD.json').read_text('utf8'));rv=json.loads((B/'RESOURCE-VERIFICATION.json').read_text('utf8'));a=json.loads((B/'ASSET-BUILD.json').read_text('utf8'));assert v['passed'] and rv['passed'] and v['checks']['abi11']==13 and v['checks']['policy']==131 and v['checks']['trace']==4
 assert 'delta*100' in (S/'game/damage_policy.h').read_text('utf8') and 'multiplier=100' in (S/'game/damage.cpp').read_text('utf8')
 assert len(v['checks']['flight'])==11 and rv['checks']==7342 and not rv['resource_overlaps'] and a['count']==27
 for p,h in v['sources'].items():assert sha((M/p).read_bytes())==h
 old=M/'build/attack-refine-0.3.3-2976/黑龙2-0.3.3-2976-测试-DMM.zip'
 oldreport=json.loads((M/'research/attack-refine-0.3.3/DELIVERY.json').read_text('utf8'));assert sha(old.read_bytes())==oldreport['sha256']
 payload={'HeiLong2.asi':(B/'HeiLong2.asi').read_bytes(),'HeiLong2.ini':(S/'HeiLong2.ini').read_bytes(),'LICENSE-FlightFreedom.txt':(S/'LICENSE').read_bytes(),'LICENSE-HDE64.txt':(M/'src/dependencies/hde64/LICENSE.txt').read_bytes(),'使用说明.txt':(M/'README.md').read_bytes()};assert sha(payload['HeiLong2.asi'])==v['asi_sha256']
 with zipfile.ZipFile(old) as z:
  assert z.testzip() is None;mf=json.loads(z.read('Resources/manifest.json'));oldrows={r['path']:r for r in mf['files']};payload['资源来源与许可.txt']=z.read('资源来源与许可.txt')
 rows=[]
 for r in a['resources']:
  row=dict(oldrows[r['path']]);row.update({k:r[k] for k in ['path','package_group','size','sha256']});rows.append(row);b=(B/'assets'/r['path']).read_bytes();assert sha(b)==r['sha256'];payload['Resources/files/'+r['path']]=b
 mf.update(name='黑龙2（仅深暗之星测试）',version='0.3.5',description='取消全部飞龙Mod修改；深暗之星保留皮肤、续航、速度、100倍伤害及高度解除；共享全局功能停用。',files=rows,file_count=27)
 payload['Resources/manifest.json']=json.dumps(mf,ensure_ascii=False,indent=2).encode('utf8');assert len(payload)==34
 assert {Path(n).stem for n in payload if n.endswith('.ini')}=={Path(n).stem for n in payload if n.endswith('.asi')}
 with zipfile.ZipFile(M/'build/attack-refine-0.3.3-2976/maintenance-attack-source.zip') as z:
  assert z.testzip() is None;maintenance={n:z.read(n) for n in z.namelist()}
 for rel in ['src/star-only-0.3.5','tools','tests','README.md','research/UPDATE-GUIDE.md','research/star-only-0.3.5']:
  p=M/rel
  for f in ([p] if p.is_file() else p.rglob('*')):
   if f.is_file() and '__pycache__' not in f.parts and f.name!='observed-0.3.3.log':maintenance[f.relative_to(M).as_posix()]=f.read_bytes()
 for f in B.rglob('*'):
  if f.is_file() and not any(x in f.parts for x in ['zig-global','zig-local','runtime-data']) and f.suffix in ['.json','.log','.h','.asi','.paac','.staticinfobody','.dds']:maintenance[f.relative_to(M).as_posix()]=f.read_bytes()
 maintenance['project-AGENTS.md']=(R/'AGENTS.md').read_bytes()
 backup=B/'maintenance-star-only-source.zip';zipcheck(backup,maintenance)
 name='黑龙2-0.3.5-2976-测试-DMM.zip';stage=B/name;zipcheck(stage,payload);target=R/'安装包'/name;target.write_bytes(stage.read_bytes());digest=sha(target.read_bytes());assert digest==sha(stage.read_bytes());side=Path(str(target)+'.sha256');side.write_text(digest+'  '+name+'\n','utf8');assert side.read_text('utf8').split()[0]==digest
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None
  for n,b in payload.items():assert sha(z.read(n))==sha(b)
 cleanup=[]
 for p in (R/'安装包').glob('黑龙2-*.zip'):
  if p==target:continue
  assert p.resolve().is_relative_to((R/'安装包').resolve());kept=B/'previous-delivery'/p.name;kept.parent.mkdir(exist_ok=True);kept.write_bytes(p.read_bytes());assert sha(kept.read_bytes())==sha(p.read_bytes());ps=Path(str(p)+'.sha256')
  if ps.exists():ks=Path(str(kept)+'.sha256');ks.write_bytes(ps.read_bytes());assert ks.read_bytes()==ps.read_bytes()
  cleanup.append({'path':str(p),'sha256':sha(p.read_bytes())});p.unlink()
  if ps.exists():assert ps.resolve().is_relative_to((R/'安装包').resolve());ps.unlink()
 report={'version':'0.3.5','package':str(target),'sha256':digest,'asi_sha256':v['asi_sha256'],'resources':27,'damage_multiplier':100,'files':[{'path':n,'sha256':sha(b),'size':len(b)} for n,b in payload.items()],'sources':v['sources'],'maintenance_sha256':sha(backup.read_bytes()),'maintenance_items':len(maintenance),'maintenance_items_sha256':{n:sha(b) for n,b in maintenance.items()},'crc_and_each_sha_verified':True,'verification':v['checks'],'resource_verification':rv,'scope':'Deepstar only; no Wyvern or shared/global gameplay modifications','game_verified':False,'prior_damage_evidence':'0.3.3 Deepstar x50 events; fireball/breath not individually attributable','game_source_written':False,'real_save_written':False,'cleanup':cleanup}
 (B/'RELEASE.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8');(D/'DELIVERY.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8');print(json.dumps({k:report[k] for k in ['version','sha256','asi_sha256','maintenance_items','resources']},ensure_ascii=True))
if __name__=='__main__':main()
