"""Promote the accepted executable without rebuilding or changing its bytes."""
from pathlib import Path
import hashlib,io,json,zipfile
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
ACCEPTED=MOD/'build/accepted-0.1.3-2976';OUT=MOD/'build/formal-0.1.3-2976';OUT.mkdir(exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
a=json.loads((ACCEPTED/'ACCEPTANCE.json').read_text('utf8'))
assert a['user_confirmed_unlock_and_summon'] and a['promotion_binary_unchanged_required']
exe=(ACCEPTED/'ShenAnZhiXingJieSuo.exe').read_bytes();assert sha(exe)==a['exe_sha256']
build=json.loads((ACCEPTED/'BUILD.json').read_text('utf8'))
for n,h in build['source_hashes'].items():assert sha((MOD/n).read_bytes())==h
with zipfile.ZipFile(ACCEPTED/'源码.zip') as baseline:
 assert baseline.testzip() is None
 for n in baseline.namelist():
  if n.startswith(('src/','tests/')):assert baseline.read(n)==(MOD/n).read_bytes()
source={}
for n in ['src','tests','tools','LICENSE-MPL-2.0.txt','LICENSE-LZ4.txt','SOURCE-NOTICE.txt','README.md','research/UPDATE-GUIDE.md','research/SCHEMA-2976.json','research/ACCEPTANCE-0.1.3-2976.json','research/failure-0.1.0/README.md','research/failure-0.1.1/README.md','research/failure-0.1.2/README.md']:
 p=MOD/n
 for f in ([p] if p.is_file() else p.rglob('*')):
  if f.is_file() and '__pycache__' not in f.parts:source[f.relative_to(MOD).as_posix()]=f.read_bytes()
assert all(not n.endswith(('.save','.bak')) for n in source)
buf=io.BytesIO()
with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
 for n,b in sorted(source.items()):z.writestr(n,b)
source_zip=buf.getvalue()
with zipfile.ZipFile(io.BytesIO(source_zip)) as z:
 assert z.testzip() is None and set(z.namelist())==set(source)
 for n,b in source.items():assert z.read(n)==b
payload={'ShenAnZhiXingJieSuo.exe':exe,'使用说明.txt':(MOD/'README.md').read_bytes(),'源码.zip':source_zip}
for n in ['LICENSE-MPL-2.0.txt','LICENSE-LZ4.txt','SOURCE-NOTICE.txt']:
 payload[n]=(MOD/n).read_bytes();assert payload[n]==(ACCEPTED/n).read_bytes()
package=ROOT/'安装包/深暗之星解锁器-0.1.3-2976.zip';stage=OUT/'formal.building'
with zipfile.ZipFile(stage,'w',zipfile.ZIP_DEFLATED) as z:
 for n,b in sorted(payload.items()):z.writestr(n,b)
with zipfile.ZipFile(stage) as z:
 assert z.testzip() is None and set(z.namelist())==set(payload)
 for n,b in payload.items():assert z.read(n)==b
checksum=sha(stage.read_bytes());stage.replace(package)
side=Path(str(package)+'.sha256');side.write_text(checksum+'  '+package.name+'\n','utf8');assert side.read_text('utf8').split()[0]==sha(package.read_bytes())
(OUT/'maintenance-source.zip').write_bytes(source_zip)
r={'status':'formal','version':'0.1.3','game_build':2976,'package':str(package),'zip_sha256':checksum,'exe_sha256':sha(exe),'accepted_exe_unchanged':True,'recompiled':False,'licenses_and_source_notice_unchanged':True,'source_and_test_bytes_match_acceptance':True,'source_files':len(source),'source_zip_sha256':sha(source_zip),'crc_and_per_file_sha_verified':True,'files':[{'path':n,'sha256':sha(b),'size':len(b)} for n,b in sorted(payload.items())],'user_confirmation':a,'assistant_real_save_written':False,'assistant_game_directory_written':False,'assistant_game_started_or_stopped':False}
(OUT/'RELEASE.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
print(json.dumps({k:r[k] for k in ['package','zip_sha256','exe_sha256','source_files']},ensure_ascii=False))
