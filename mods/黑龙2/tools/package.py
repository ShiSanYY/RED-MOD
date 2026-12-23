from pathlib import Path
import hashlib,json,zipfile,datetime
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1];OUT=MOD/'build/delivery-0.1.0-2976';OUT.mkdir(parents=True,exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads((MOD/p).read_text('utf8'))
engine=load('build/heilong2-0.1.0-2976/BUILD.json');fixture=load('build/heilong2-0.1.0-2976/FIXTURE-RESULTS.json');assets=load('build/assets-0.1.0-2976/BUILD.json');skin=load('build/assets-0.1.0-2976/SKIN-VERIFICATION.json');native=load('research/native-2976/ASSETS.json');independent=load('build/INDEPENDENT-REBUILD.json');compat=load('research/COMPATIBILITY-2976.json')
assert independent['passed'] and skin['passed'] and len(skin['textures'])==25 and len(fixture['scenarios'])==13 and all(r['passed'] for r in fixture['scenarios'])
assert not compat['range_overlaps'] and not assets['runtime_unlock_included']
payload={'HeiLong2.asi':(MOD/'build/heilong2-0.1.0-2976/HeiLong2.asi').read_bytes(),'HeiLong2.ini':(MOD/'src/flight/HeiLong2.ini').read_bytes(),'LICENSE-FlightFreedom.txt':(MOD/'src/flight/LICENSE').read_bytes(),'LICENSE-HDE64.txt':(MOD/'src/dependencies/hde64/LICENSE.txt').read_bytes(),'使用说明.txt':(MOD/'README.md').read_bytes()}
assert sha(payload['HeiLong2.asi'])==engine['asi_sha256']
for p,h in engine['sources'].items():assert sha((MOD/p).read_bytes())==h
assert {Path(n).stem for n in payload if n.endswith('.ini')}=={Path(n).stem for n in payload if n.endswith('.asi')}
rows=[]
for r in assets['outputs']:
 data=(MOD/'build/assets-0.1.0-2976'/r['path']).read_bytes();assert sha(data)==r['sha256'];group=next(a['group'] for a in native['assets'] if a['path']==r['path']);payload['Resources/files/'+r['path']]=data;rows.append({'path':r['path'],'package_group':group,'format':r['path'].rsplit('.',1)[1],'size':len(data),'sha256':sha(data)})
for r in skin['textures']:
 data=(MOD/'src/reference-skin'/r['path']).read_bytes();payload['Resources/files/'+r['path']]=data;rows.append({'path':r['path'],'package_group':r['group'],'format':'dds','size':len(data),'sha256':sha(data)})
assert len(rows)==28 and len({r['path'] for r in rows})==28
manifest={'format':'v1','schema_version':1,'kind':'mesh_loose_mod','game':'Crimson Desert','name':'黑龙2（测试）','version':'0.1.0','description':'黑色深暗之星、自由／无限飞行、仅深暗之星1.5倍速度；解锁使用独立存档工具。游戏效果待验收。','files_root':'files','files_dir':'files','manager_targets':['dmm'],'new_paths':[],'game_build':'1.0.0.2976','file_count':len(rows),'files':rows}
payload['Resources/manifest.json']=json.dumps(manifest,ensure_ascii=False,indent=2).encode('utf8')
payload['纹理来源与许可.txt']='用户提供 lemonheads 黑色深暗之星皮肤，仅本地私用整合。原作者限制继续有效，公开发布前需另获分发许可。\nhttps://www.nexusmods.com/crimsondesert/mods/356\n'.encode('utf8')
# Maintenance source/evidence are kept outside the delivery directory.
backup=OUT/'maintenance-source.zip';items={}
for relative in ['src','tools','tests','research/flight-2976-baseline','research/native-2976','README.md','research/UPDATE-GUIDE.md','research/COMPATIBILITY-2976.json','build/heilong2-0.1.0-2976/BUILD.json','build/heilong2-0.1.0-2976/FIXTURE-RESULTS.json','build/INDEPENDENT-REBUILD.json']:
 p=MOD/relative
 for f in ([p] if p.is_file() else p.rglob('*')):
  if f.is_file() and '__pycache__' not in f.parts:items[f.relative_to(MOD).as_posix()]=f.read_bytes()
with zipfile.ZipFile(backup,'w',zipfile.ZIP_DEFLATED) as z:
 for n,b in sorted(items.items()):z.writestr(n,b)
with zipfile.ZipFile(backup) as z:
 assert z.testzip() is None and set(z.namelist())==set(items)
 for n,b in items.items():assert z.read(n)==b
package=ROOT/'安装包/黑龙2-0.1.0-2976-测试-DMM.zip';package.parent.mkdir(exist_ok=True)
stage=OUT/(package.name+'.building')
with zipfile.ZipFile(stage,'w',zipfile.ZIP_DEFLATED) as z:
 for n,b in sorted(payload.items()):z.writestr(n,b)
with zipfile.ZipFile(stage) as z:
 assert z.testzip() is None and set(z.namelist())==set(payload)
 for n,b in payload.items():assert z.read(n)==b
digest=sha(stage.read_bytes());side=OUT/(package.name+'.sha256.building');side.write_text(digest+'  '+package.name+'\n','utf8')
assert side.read_text('utf8').split()[0]==digest
stage.replace(package);side.replace(Path(str(package)+'.sha256'))
report={'status':'test_delivery_gameplay_pending','package':str(package),'sha256':digest,'asi_sha256':sha(payload['HeiLong2.asi']),'zip_crc_ok':True,'files':[{'path':n,'sha256':sha(b),'size':len(b)} for n,b in payload.items()],'resources':28,'ini_asi_same_basename':True,'runtime_unlock_included':False,'flight_fixture_checks':sum(r['checks'] for r in fixture['scenarios']),'independent_rebuild_passed':True,'maintenance_backup_sha256':sha(backup.read_bytes()),'maintenance_backup_files':len(items),'gameplay_verified':False,'game_source_written':False}
(OUT/'VERIFICATION.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8');print(json.dumps({k:report[k] for k in ['package','sha256','asi_sha256','resources','flight_fixture_checks','maintenance_backup_files']},ensure_ascii=False))
