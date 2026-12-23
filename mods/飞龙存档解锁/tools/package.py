"""Deliver verified standalone EXE and matching MPL source, no private inputs."""
from pathlib import Path
import zipfile,json,hashlib
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1];OUT=MOD/'build/0.1.0-2976'
def sha(b):return hashlib.sha256(b).hexdigest()
def zip_ok(path,items):
 with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(items.items()):z.writestr(n,b)
 with zipfile.ZipFile(path) as z:
  assert z.testzip() is None and set(z.namelist())==set(items)
  for n,b in items.items():assert z.read(n)==b

def main():
 build=json.loads((OUT/'BUILD.json').read_text('utf8'));independent=json.loads((OUT/'INDEPENDENT-VERIFICATION.json').read_text('utf8'));cold=json.loads((MOD/'build/INDEPENDENT-REBUILD.json').read_text('utf8'))
 assert build['core_checks']==58 and build['hidden_gui_state_test'] and build['actual_native_marker_test'] and build['actual_native_main_flag_test'] and independent['passed'] and cold['passed'] and cold['same_sources']
 for path,digest in build['source_hashes'].items():assert sha((MOD/path).read_bytes())==digest
 source={}
 for rel in ['src','tests','tools','README.md','research/SCHEMA-2976.json','research/UPDATE-GUIDE.md','research/IMPLEMENTATION-BASELINE.json','research/native-2976/SEMANTIC-CONTRACT.json','LICENSE-MPL-2.0.txt','LICENSE-LZ4.txt','SOURCE-NOTICE.txt']:
  p=MOD/rel
  for f in ([p] if p.is_file() else p.rglob('*')):
   if f.is_file() and '__pycache__' not in f.parts and f.suffix not in ['.save','.bak','.bin','.exe','.dll','.asi','.obj','.pdb','.zip']:source[f.relative_to(MOD).as_posix()]=f.read_bytes()
 assert all(not n.endswith(('.save','.bak','.bin')) for n in source)
 source_zip=OUT/'完全版飞龙解锁器-0.1.0-对应源代码.zip';zip_ok(source_zip,source)
 payload={'FeiLongJieSuo.exe':(OUT/'FeiLongJieSuo.exe').read_bytes(),'使用说明.txt':(MOD/'README.md').read_bytes(),'LICENSE-MPL-2.0.txt':(MOD/'LICENSE-MPL-2.0.txt').read_bytes(),'LICENSE-LZ4.txt':(MOD/'LICENSE-LZ4.txt').read_bytes(),'来源说明.txt':(MOD/'SOURCE-NOTICE.txt').read_bytes(),'对应源代码.zip':source_zip.read_bytes()};assert sha(payload['FeiLongJieSuo.exe'])==build['exe_sha256']
 package=ROOT/'安装包/完全版飞龙解锁器-0.1.0-2976-测试.zip';stage=OUT/(package.name+'.building');zip_ok(stage,payload);digest=sha(stage.read_bytes());side=OUT/(package.name+'.sha256.building');side.write_text(digest+'  '+package.name+'\n','utf8');assert side.read_text('utf8').split()[0]==digest
 stage.replace(package);side.replace(Path(str(package)+'.sha256'))
 report={'status':'test_game_reload_summon_attacks_pending','package':str(package),'sha256':digest,'exe_sha256':build['exe_sha256'],'zip_crc_ok':True,'individual_sha256_verified':True,'nested_source_zip_verified':True,'source_files':len(source),'source_file_hashes':{n:sha(b) for n,b in source.items()},'files':[{'path':n,'size':len(b),'sha256':sha(b)} for n,b in payload.items()],'core_checks':58,'independent_verification_passed':True,'cold_rebuild_passed':True,'gameplay_verified':False,'real_save_written':False,'cleanup':[]}
 for old in (ROOT/'安装包').glob('完全版飞龙解锁器-*.zip'):
  if old==package:continue
  assert old.resolve().is_relative_to(ROOT.resolve());report['cleanup'].append(str(old));old.unlink();sidecar=Path(str(old)+'.sha256')
  if sidecar.exists():assert sidecar.resolve().is_relative_to(ROOT.resolve());sidecar.unlink()
 (OUT/'RELEASE.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8');print(json.dumps({k:report[k] for k in ['package','sha256','exe_sha256','source_files']},ensure_ascii=False))
if __name__=='__main__':main()
