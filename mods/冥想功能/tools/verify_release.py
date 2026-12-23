"""Load the real ASI in private fixtures; never attach to or launch the game."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import pefile

ROOT=Path(__file__).resolve().parents[1]

def verify(out):
    out=Path(out).resolve()
    if not out.is_relative_to(ROOT/'build'): raise ValueError('Fixtures must stay in project build')
    binary=out/'CrimsonMeditation.asi'
    pe=pefile.PE(str(binary))
    imports=sorted(entry.dll.decode('ascii') for entry in pe.DIRECTORY_ENTRY_IMPORT)
    allowed={'kernel32.dll','user32.dll','bcrypt.dll','ntdll.dll'}
    allowed.update(f'api-ms-win-crt-{part}-l1-1-0.dll' for part in ('convert','heap','locale','math','private','runtime','stdio','string'))
    if any(name.lower() not in allowed for name in imports): raise ValueError(f'Unexpected runtime dependency: {imports}')
    exports=[s.name.decode() for s in pe.DIRECTORY_ENTRY_EXPORT.symbols if s.name]
    if 'CrimsonMeditationInitializationResult' not in exports: raise ValueError('Not the production ASI')
    fixture=out/f'portable-load-{time.time_ns()}'
    fixture.mkdir()
    results=[]
    for name,config,host_name,status,logging in [
        ('defaults-no-ini',None,'release_host.exe',5,True),
        ('explicit-enabled','[Meditation]\nEnabled=1\n','release_host.exe',5,True),
        ('disabled','[Meditation]\nEnabled=0\n','release_host.exe',4,True),
        ('wrong-game-hash',None,'CrimsonDesert.exe',5,True),
        ('no-log-directory',None,'release_host.exe',5,False),
        ('keys-decimal','[Keys]\nEnterMeditation=119\nAccelerate=69\n','release_host.exe',5,True),
        ('keys-hex','[Keys]\nEnterMeditation=0x78\nAccelerate=0x45\n','release_host.exe',5,True),
        ('keys-comment','[Keys]\nEnterMeditation=119 ; F8\nAccelerate=69 # E\n','release_host.exe',5,True),
        ('keys-duplicate','[Keys]\nEnterMeditation=119\nAccelerate=119\n','release_host.exe',5,True),
        ('keys-invalid','[Keys]\nEnterMeditation=F8\nAccelerate=0x45\n','release_host.exe',5,True),
        ('keys-truncated','[Keys]\nEnterMeditation='+'1'*100+'\nAccelerate=69\n','release_host.exe',5,True),
        ('keys-partial','[Keys]\nEnterMeditation=120\n','release_host.exe',5,True),
    ]:
        case=fixture/name
        install=case/'portable ASI folder'
        install.mkdir(parents=True)
        target=install/binary.name
        shutil.copy2(binary,target)
        if config is not None: (install/'CrimsonMeditation.ini').write_text(config,encoding='ascii')
        host=case/host_name
        shutil.copy2(out/'release_load_host.exe',host)
        appdata=case/'AppData';appdata.mkdir()
        env=os.environ.copy()
        if logging: env['LOCALAPPDATA']=str(appdata)
        else: env.pop('LOCALAPPDATA',None)
        before={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in install.iterdir()}
        result=subprocess.run([str(host),str(target),str(status)],cwd=case,env=env,capture_output=True,text=True,timeout=20)
        if result.returncode: raise RuntimeError(f'{name}: {result.returncode} {result.stdout} {result.stderr}')
        after={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in install.iterdir()}
        if before!=after: raise AssertionError('ASI wrote into its installation directory')
        log=appdata/'CrimsonMeditation/CrimsonMeditation.jsonl'
        expected='disabled' if status==4 else 'unsupported_host_or_code'
        if logging and expected not in log.read_text(): raise AssertionError('Missing refusal log')
        if not logging and list(appdata.rglob('*')): raise AssertionError('Unexpected log fallback')
        if logging and status!=4:
            rows=[json.loads(line) for line in log.read_text().splitlines()]
            actual={row['event']:row['serial'] for row in rows if row['event'] in ('keyboard_enter_vk','keyboard_accelerate_vk')}
            expected_keys={'keys-decimal':(119,69),'keys-hex':(120,69),'keys-comment':(119,69),'keys-partial':(120,32)}.get(name,(118,32))
            if (actual.get('keyboard_enter_vk'),actual.get('keyboard_accelerate_vk'))!=expected_keys:raise AssertionError(f'{name}: actual ASI config read failed: {actual}')
        results.append({'case':name,'expected_initialization_result':status,'result':result.stdout.strip(),'install_directory_unchanged':True})
    report={'imports':imports,'exports':exports,'cases':results,'scope':'Private child processes only; actual game/DMM deployment not performed'}
    (out/'portable-load-results.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))

if __name__=='__main__':verify(sys.argv[1])
