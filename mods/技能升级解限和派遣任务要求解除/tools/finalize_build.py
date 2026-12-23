from pathlib import Path
import hashlib,json,shutil
import pefile
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'build/test-0.3.7'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert (out/'policy-results.txt').read_text(encoding='utf-8-sig').startswith('PASS:')
assert (out/'host-results.txt').read_text(encoding='utf-8-sig').startswith('PASS:')
assert (out/'auto-results.txt').read_text(encoding='utf-8-sig').startswith('PASS:')
assert (out/'learning-results.txt').read_text(encoding='utf-8-sig').startswith('PASS:')
assert json.loads((ROOT/'research/update-0.3.0/restriction-evidence.json').read_text())['targets']==174
assert json.loads((ROOT/'research/element-fix/auto-evidence.json').read_text())['targets']==174
assert (out/'element-results.txt').read_text(encoding='utf-8-sig').startswith('PASS:')
assert (out/'completion-results.txt').read_text(encoding='utf-8-sig').startswith('PASS:')
assert json.loads((ROOT/'research/stall-10074/REQUEST-STYLES.json').read_text())['targets']==174
assert json.loads((ROOT/'research/stall-10074/REQUEST-STYLES.json').read_text())['levels']==428
pe=pefile.PE(str(out/'JiNeng.asi'))
assert pe.FILE_HEADER.Machine==0x8664 and pe.FILE_HEADER.Characteristics&0x2000
assert b'JiNengStatus' in [s.name for s in pe.DIRECTORY_ENTRY_EXPORT.symbols]
imports=[e.dll.decode() for e in pe.DIRECTORY_ENTRY_IMPORT]
assert all(n.lower() in {'kernel32.dll','msvcrt.dll','bcrypt.dll','ntdll.dll','user32.dll','advapi32.dll'} or n.lower().startswith('api-ms-win-crt-') for n in imports)
assert json.loads((ROOT/'research/f3-selection/VERIFICATION.json').read_text())['edits']==4
assert json.loads((ROOT/'research/crash-15033/STYLE-VERIFICATION.json').read_text())['preserved_linked_records']==24
record={'version':'0.3.7','game_version':'1.0.0.2850','status':'test; gameplay verification pending',
 'pending_regressions':['initial-save skill10074 progression','native per-level learning reasons including scripted grants','field environment error','F3 elemental selection and effects','all character skills and attributes at original caps','save/reload'],
 'request_styles_sha256':sha(ROOT/'research/stall-10074/REQUEST-STYLES.json'),
 'asi_sha256':sha(out/'JiNeng.asi'),'imports':imports,'tests':{n:sha(out/n) for n in ['policy-results.txt','host-results.txt','auto-results.txt','learning-results.txt','element-results.txt','completion-results.txt']},
 'element_evidence_sha256':sha(ROOT/'research/f3-selection/VERIFICATION.json'),
 'style_evidence_sha256':sha(ROOT/'research/crash-15033/STYLE-VERIFICATION.json'),
 'restriction_evidence_sha256':sha(ROOT/'research/update-0.3.0/restriction-evidence.json'),
 'request_error_evidence_sha256':sha(ROOT/'research/update-0.3.1/request-error.json'),
 'sources':{str(p.relative_to(ROOT)):sha(p) for folder in ['src','tests','tools'] for p in (ROOT/folder).rglob('*') if p.suffix in ['.hpp','.cpp','.py','.ps1']},
 'auto_evidence_sha256':sha(ROOT/'research/element-fix/auto-evidence.json'),'auto_live_preflight_sha256':sha(ROOT/'research/element-fix/auto-live-preflight.json'),'dependencies':{p.name:sha(p) for p in (ROOT/'build/dependency').iterdir() if p.is_file()},
 'plan_sha256':sha(ROOT/'research/patch-plan.json'),'live_preflight_sha256':sha(ROOT/'research/live-preflight.json'),'game_files_written':False}
(out/'BUILD.json').write_text(json.dumps(record,indent=2))
baseline=ROOT/'build/pinyin-release';payload=baseline/'payload';payload.mkdir(parents=True,exist_ok=True)
for source,name in [(out/'JiNeng.asi','JiNeng.asi'),(ROOT/'docs/JiNeng.ini','JiNeng.ini'),(ROOT/'docs/测试说明.txt','使用说明.txt')]:shutil.copyfile(source,payload/name)
(baseline/'INPUT.json').write_text(json.dumps({'status':'test candidate','version':'0.3.7','asi_name':'JiNeng.asi','name':'技能升级解限和派遣任务要求解除','build_record':'build/test-0.3.7/BUILD.json','entries':{p.name:sha(p) for p in payload.iterdir()}},ensure_ascii=False,indent=2),encoding='utf8')
print('PASS: AMD64 DLL, export, system-only dependencies, frozen payload and build record')
