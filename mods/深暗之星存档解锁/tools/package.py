from pathlib import Path
import hashlib,json,zipfile,io
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1];OUT=MOD/'build/0.1.3-2976'
def sha(b):return hashlib.sha256(b).hexdigest()
report=json.loads((OUT/'BUILD.json').read_text('utf8'));independent=json.loads((MOD/'build/INDEPENDENT-REBUILD.json').read_text('utf8'));crypto=json.loads((OUT/'PYTHON-CRYPTO-VERIFICATION.json').read_text('utf8'))
record=json.loads((OUT/'INDEPENDENT-RECORD-VERIFICATION.json').read_text('utf8'));assert record['passed'] and record['captured_failure_samples_unchanged']
assert report['actual_native_marker_test'] and report['actual_native_main_flag_test'] and record['actual_failed_copy_repair_verified']
assert report['core_checks']==61 and report['hidden_gui_state_test'] and independent['passed'] and crypto['independent_python_crypto'] and report['hidden_gui_knowledge_repair_test'] and record['actual_mounts_quests_other_progress_byte_preserved']
for p,h in report['source_hashes'].items():assert sha((MOD/p).read_bytes())==h
exe=(OUT/'ShenAnZhiXingJieSuo.exe').read_bytes();assert sha(exe)==report['exe_sha256']
source={}
for relative in ['src','tests','tools','LICENSE-MPL-2.0.txt','LICENSE-LZ4.txt','SOURCE-NOTICE.txt','README.md','research/UPDATE-GUIDE.md','research/SCHEMA-2976.json','research/failure-0.1.0/README.md','research/failure-0.1.1/README.md','research/failure-0.1.2/README.md']:
 p=MOD/relative
 for f in ([p] if p.is_file() else p.rglob('*')):
  if f.is_file() and '__pycache__' not in f.parts:source[f.relative_to(MOD).as_posix()]=f.read_bytes()
assert all(not n.endswith(('.save','.bak')) and 'samples/' not in n for n in source)
buf=io.BytesIO()
with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
 for n,b in sorted(source.items()):z.writestr(n,b)
source_zip=buf.getvalue()
with zipfile.ZipFile(io.BytesIO(source_zip)) as z:
 assert z.testzip() is None and set(z.namelist())==set(source)
 for n,b in source.items():assert z.read(n)==b
(OUT/'maintenance-source.zip').write_bytes(source_zip)
payload={'ShenAnZhiXingJieSuo.exe':exe,'使用说明.txt':(MOD/'README.md').read_bytes(),'LICENSE-MPL-2.0.txt':(MOD/'LICENSE-MPL-2.0.txt').read_bytes(),'LICENSE-LZ4.txt':(MOD/'LICENSE-LZ4.txt').read_bytes(),'SOURCE-NOTICE.txt':(MOD/'SOURCE-NOTICE.txt').read_bytes(),'源码.zip':source_zip}
package=ROOT/'安装包/深暗之星解锁器-0.1.3-2976-测试.zip';package.parent.mkdir(exist_ok=True)
stage=OUT/(package.name+'.building')
with zipfile.ZipFile(stage,'w',zipfile.ZIP_DEFLATED) as z:
 for n,b in sorted(payload.items()):z.writestr(n,b)
with zipfile.ZipFile(stage) as z:
 assert z.testzip() is None and set(z.namelist())==set(payload)
 for n,b in payload.items():assert z.read(n)==b
checksum=sha(stage.read_bytes());side=OUT/(package.name+'.sha256.building');side.write_text(checksum+'  '+package.name+'\n','utf8');assert side.read_text('utf8').split()[0]==checksum
stage.replace(package);side.replace(Path(str(package)+'.sha256'))
verification={'actual_native_default_marker_test':True,'native_golden_record_accepted':record['native_golden_record_accepted'],'captured_failed_record_rejected':record['captured_failed_record_rejected'],'restore_exact_bytes_and_preservation_tested':True,'actual_native_main_flag_test':True,'actual_failed_copy_only_knowledge_repair_verified':True,'other_progress_preserved':True,'status':'test_delivery_summon_pending','package':str(package),'zip_sha256':checksum,'exe_sha256':sha(exe),'crc_ok':True,'files':[{'path':n,'sha256':sha(b),'size':len(b)} for n,b in payload.items()],'source_files':len(source),'source_zip_sha256':sha(source_zip),'no_user_save_in_package':True,'core_checks':report['core_checks'],'independent_crypto_verified':True,'hidden_gui_state_verified':True,'independent_rebuild_passed':True,'game_reload_verified':False,'assistant_real_save_written':False}
(OUT/'DELIVERY-VERIFICATION.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2),'utf8');print(json.dumps({k:verification[k] for k in ['package','zip_sha256','exe_sha256','core_checks','source_files']},ensure_ascii=False))
