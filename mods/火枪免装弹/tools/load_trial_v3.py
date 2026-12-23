"""Verified local trial loader; defaults to preflight. Never installs game files."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'冥想功能/tools'))
import load_native_trial as loader
from probe_running_game import find_game, Reader
import pefile
BUILD=ROOT/'build/trial-v3'
loader.ROOT=ROOT;loader.TRIAL=BUILD;loader.DLL=BUILD/'FirearmReload.dll';loader.FIXTURE=BUILD/'native_dll_host.exe'
LOG=BUILD/'FirearmReload.jsonl';CONFIG=BUILD/'FirearmReload.ini'

def config(mode,serial):
    pending=CONFIG.with_suffix('.pending.ini')
    pending.write_text(f'[Trial]\nMode={mode}\nSerial={serial}\n',encoding='ascii')
    os.replace(pending,CONFIG)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group()
    g.add_argument('--fixture',action='store_true');g.add_argument('--load',action='store_true')
    g.add_argument('--observe',action='store_true');g.add_argument('--skip',action='store_true');g.add_argument('--stop',action='store_true')
    a=p.parse_args()
    if (BUILD/'BLOCKED_AFTER_CRASH.json').exists() and (a.load or a.observe or a.skip):
        raise RuntimeError('Trial v3 blocked after user-reported shooting crash. Offline investigation only; do not reload or arm this DLL.')
    if a.fixture:
        start=LOG.stat().st_size if LOG.exists() else 0
        child=subprocess.Popen([str(loader.FIXTURE)],cwd=BUILD,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            result=loader.run(child.pid,load=True,fixture=True)
            for _ in range(40):
                tail=LOG.read_bytes()[start:].decode() if LOG.exists() else ''
                if 'unsupported_host_or_code' in tail:break
                time.sleep(.1)
            if result.get('result')!='module_mapped' or 'unsupported_host_or_code' not in tail or 'ready_passthrough' in tail:
                raise RuntimeError('Non-game host rejection failed')
            result['fixture_refused_hook']=True
        finally:child.wait(timeout=20)
        (BUILD/'fixture_result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    else:
        game=find_game()
        if not game:raise ValueError('Game not running')
        if a.observe or a.skip or a.stop:
            record=json.loads((BUILD/'LOADED.json').read_text())
            if record['pid']!=game[0] or record.get('result')!='module_mapped':raise ValueError('Not verified resident trial')
            manifest=json.loads((BUILD/'BUILD.json').read_text())
            if loader.sha(loader.DLL)!=manifest['dll_sha256']:raise ValueError('DLL changed')
            mapped=loader.modules(game[0])
            if len([m for m in mapped if m['path'].resolve()==loader.DLL.resolve()])!=1:raise ValueError('Trial not uniquely mapped')
            rows=[json.loads(x) for x in LOG.read_text().splitlines()]
            rows=[r for r in rows if r['pid']==game[0]]
            if not any(r['event']=='ready_passthrough' for r in rows):raise ValueError('Trial not initialized')
            validation_path=BUILD/'GAME_VALIDATION.json'
            validation=json.loads(validation_path.read_text(encoding='utf-8')) if validation_path.exists() else {}
            validated=validation.get('dll_sha256')==manifest['dll_sha256'] and validation.get('core_effect_user_confirmed') is True
            if a.skip and not validated and not any(r.get('mode')==1 and r.get('matches',0)>0 and r.get('changed')==0 for r in rows):
                raise ValueError('Observation must verify matching passthrough before skip')
            import configparser
            c=configparser.ConfigParser();c.read(CONFIG)
            serial=c.getint('Trial','Serial')+1;desired=2 if a.skip else 1 if a.observe else 0
            config(desired,serial)
            result={'pid':game[0],'mode':desired,'serial':serial,'duration_limit_seconds':300,'game_functionality_verified':False}
        else:
            if not (BUILD/'fixture_result.json').exists():raise ValueError('Fixture first')
            pe=pefile.PE(str(ROOT/'research/binary_copy/CrimsonDesert.exe'),fast_load=True)
            reader=Reader(*game[:3])
            try:
                for rva in (0x2d978d0,0x2d99886,0x7ece4d):
                    if reader.read(game[1]+rva,32)!=pe.get_data(rva,32):raise ValueError('Required code altered: '+hex(rva))
            finally:reader.close()
            if a.load:config(0,0)
            result=loader.run(game[0],load=a.load)
            if a.load:(BUILD/'LOADED.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
