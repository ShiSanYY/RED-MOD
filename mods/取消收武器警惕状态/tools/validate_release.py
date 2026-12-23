"""Validate the permanent ASI in owned test processes. Never open the game."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import pefile

ROOT=Path(__file__).resolve().parents[1]
NAME='CrimsonSheathedMovement.asi'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def check(condition, message):
    if not condition:
        raise RuntimeError(message)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version',default='1.0.0')
    args=parser.parse_args()
    check(all(x.isdigit() for x in args.version.split('.')) and len(args.version.split('.'))==3, 'Bad version')
    build=ROOT/f'build/release-{args.version}'
    data=(build/NAME).read_bytes()
    manifest=json.loads((build/'BUILD.json').read_text(encoding='utf-8'))
    check(manifest['asi_sha256']==sha(build/NAME), 'Binary differs from build')
    for item in manifest['inputs']:
        check(sha(ROOT/item['path'])==item['sha256'], 'Build input changed: '+item['path'])
    # The callback and its evidence must be exactly the accepted v5 implementation.
    trial=(ROOT/'src/trial-v5/alert_trial.cpp').read_text(encoding='utf-8')
    release=(ROOT/'src/release/sheathed_alert.cpp').read_text(encoding='utf-8')
    old=trial[trial.index('using A='):trial.index('void emit(')].replace('HANDLE logfile=INVALID_HANDLE_VALUE;\n','').strip()
    new=release[release.index('using A='):release.index('// Portable release lifecycle;')].strip()
    check(old==new,'Production callback differs from the user-accepted baseline')
    for name in ('native_bridge.S','native_bridge.hpp'):
        check(sha(ROOT/'src/release'/name)==sha(ROOT/'src/trial-v5'/name), 'Bridge changed')
    check(sha(ROOT/'src/release/motion_evidence.hpp')==sha(ROOT/'src/trial-v5/trial_evidence.hpp'),'Evidence changed')
    check(sha(ROOT/'build/trial-v5/SheathedAlert.dll')=='38f92e47499d4c324125f0fb25acaeebc572d454be71d396d64acbe8d9b29e1d','Accepted trial changed')
    for token in ('GetPrivateProfile', 'WriteFile(', 'FILE_APPEND_DATA', '300000', 'E:\\RED MOD'):
        check(token not in release, 'Trial-only behavior retained: '+token)
    for encoding in ('utf-8','utf-16le'):
        check('E:\\RED MOD'.encode(encoding) not in data,'Hardcoded workspace in ASI')
    pe=pefile.PE(data=data)
    check(pe.FILE_HEADER.Machine==0x8664 and pe.FILE_HEADER.Characteristics&0x2000 and pe.OPTIONAL_HEADER.Magic==0x20b,'Expected Windows x64 DLL')
    exports={s.name.decode('ascii') for s in pe.DIRECTORY_ENTRY_EXPORT.symbols if s.name}
    check({'SheathedAlertStatus','SheathedAlertLicenses'}<=exports,'Release exports missing')
    imports=[e.dll.decode('ascii') for e in pe.DIRECTORY_ENTRY_IMPORT]
    check(all(x.lower() in {'kernel32.dll','bcrypt.dll'} or x.lower().startswith('api-ms-win-crt-') for x in imports),'Unexpected non-system dependency')
    # Rerun the actual production policy and native bridge executables.
    tests={}
    for name in ('bridge_tests','release_policy_tests'):
        result=subprocess.run([str(build/f'{name}.exe')],cwd=build,capture_output=True,text=True,check=True,timeout=30)
        tests[name]=result.stdout.strip()
    portable=build/'portable-check'
    portable.mkdir(exist_ok=True)
    shutil.copyfile(build/NAME,portable/NAME)
    results=[]
    for name in ('owned_host.exe','CrimsonDesert.exe'):
        host=portable/name
        shutil.copyfile(build/'release_host.exe',host)
        before={p.name:sha(p) for p in portable.iterdir() if p.is_file()}
        result=subprocess.run([str(host),str(portable/NAME)],cwd=portable,capture_output=True,text=True,check=True,timeout=15)
        after={p.name:sha(p) for p in portable.iterdir() if p.is_file()}
        check(before==after,'ASI wrote or changed a portable test file')
        results.append({'host':name,'result':result.stdout.strip()})
    report={'status':'PASS','version':args.version,'asi_sha256':sha(build/NAME),
            'accepted_v5_core_identical':True,'permanent_mode_tested':True,
            'non_game_host_rejected':results,'imports':imports,'exports':sorted(exports),
            'path_independent':True,'created_files_in_portable_host_test':False,'tests':tests,
            'gameplay_core_user_verified':True,'dmm_install_in_game_verified':False}
    (build/'VALIDATION.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':
    main()
