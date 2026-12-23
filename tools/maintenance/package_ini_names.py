from pathlib import Path
import sys,shutil,json,hashlib,subprocess,zipfile
R=Path(__file__).resolve().parents[2]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
specs=[('冥想功能','MingXiang','1.6.1','1.6.0','CrimsonMeditation.ini'),('无限生存与风雨项链零冷却','ShengCunHeLengQue','1.0.6','1.0.5','CrimsonSurvival.ini')]
for folder,name,version,prior,old in specs:
 m=R/'mods'/folder;b=m/'build'/('ini-name-'+version);r=json.loads((b/'BUILD.json').read_text('utf8'))
 assert r['version']==version and sha(b/(name+'.asi'))==r['asi_sha256']
 for n,h in r['source_hashes'].items():assert sha(m/r['source']/n)==h
 base=m/'build/pinyin-release';backup=m/'build'/('before-ini-name-'+version);assert not backup.exists();shutil.copytree(base,backup)
 payload=base/'payload';asi=next(payload.glob('*.asi'));shutil.copyfile(b/(name+'.asi'),asi)
 original=payload/old;new=payload/(name+'.ini');assert original.is_file() and not new.exists();original.rename(new)
 record={'source':str((b/(name+'.asi')).relative_to(m)),'source_sha256':r['asi_sha256'],'evidence':str((b/'BUILD.json').relative_to(m)),
 'entries':{str(p.relative_to(payload)):sha(p) for p in payload.rglob('*') if p.is_file()},'previous_baseline':str(backup.relative_to(m)),'gameplay_verified':False}
 (base/'INPUT.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
p=R/'tools/maintenance/repackage_pinyin.py';s=p.read_text('utf8')
for folder,name,version,prior,old in specs:s=s.replace("'"+name+"','"+prior+"'","'"+name+"','"+version+"'").replace(old,name+'.ini')
s=s.replace('INI配置和日志名保留以兼容读取逻辑。','INI文件名与ASI主体一致；日志名保留。').replace('安装：在DMM禁用旧版','配置：INI与ASI同名并置于同一目录，修改后重启；旧版自定义设置请复制到新INI。\n安装：在DMM禁用旧版'.replace('\n','\\n'))
p.write_text(s,encoding='utf8')
for folder,name,version,prior,old in specs:
 subprocess.run([sys.executable,p,'--mod',folder],check=True,cwd=R)
 m=R/'mods'/folder;b=m/'build'/('ini-name-'+version);delivery=json.loads((m/'research/pinyin-release/DELIVERY.json').read_text('utf8'));package=R/delivery['package']
 with zipfile.ZipFile(package) as z:
  assert z.testzip() is None and z.read(name+'.asi')==(b/(name+'.asi')).read_bytes()
  assert name+'.ini' in z.namelist() and old not in z.namelist()
 assert sha(package)==delivery['sha256']
 (b/'SEALED.json').write_text(json.dumps({'asi_sha256':sha(b/(name+'.asi')),'package_sha256':sha(package),'gameplay_verified':False},indent=2),encoding='utf8')
print('Both same-name INI packages verified')
