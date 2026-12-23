"""Project-only trial loader: preflight by default; observe before activation."""
import argparse
import configparser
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
from probe_running_game import find_game, Reader, inspect
import pefile
BUILD=ROOT/'build/diagnostic-v6'
loader.ROOT=ROOT;loader.TRIAL=BUILD;loader.DLL=BUILD/'SheathedAlertLinkScopeProbe.dll';loader.FIXTURE=BUILD/'native_dll_host.exe'
LOG=BUILD/'SheathedAlertLinkScopeProbe.jsonl';CONFIG=BUILD/'SheathedAlertLinkScopeProbe.ini'


def config(mode,serial):
    pending=CONFIG.with_suffix('.pending.ini')
    pending.write_text(f'[Trial]\nMode={mode}\nSerial={serial}\n',encoding='ascii')
    os.replace(pending,CONFIG)


def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group()
    for x in ['fixture','load','observe','enable','stop']:g.add_argument('--'+x,action='store_true')
    a=p.parse_args()
    if a.enable:raise ValueError("Diagnostic only: effects are not implemented")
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
                raise RuntimeError('Non-game rejection failed')
            result['fixture_refused_hook']=True
        finally:child.wait(timeout=20)
        (BUILD/'fixture_result.json').write_text(json.dumps(result,indent=2))
    else:
        game=find_game()
        if not game:raise ValueError('Game not running')
        manifest=json.loads((BUILD/'BUILD.json').read_text(encoding='utf-8-sig'))
        if loader.sha(loader.DLL)!=manifest['dll_sha256']:raise ValueError('Build changed')
        if a.observe or a.enable or a.stop:
            record=json.loads((BUILD/'LOADED.json').read_text())
            if record['pid']!=game[0] or record.get('result')!='module_mapped':raise ValueError('No verified resident trial')
            if len([m for m in loader.modules(game[0]) if m['path'].resolve()==loader.DLL.resolve()])!=1:raise ValueError('Module not uniquely mapped')
            rows=[json.loads(x) for x in LOG.read_text().splitlines()];rows=[x for x in rows if x['pid']==game[0]]
            if not any(x['event']=='ready_passthrough' for x in rows):raise ValueError('Hook not initialized')
            if a.enable and not any(x.get('mode')==1 and x.get('enter',0)>0 and x.get('blocked',0)==0 for x in rows):
                raise ValueError('Passthrough observation has not matched the guarded expression')
            c=configparser.ConfigParser();c.read(CONFIG);serial=c.getint('Trial','Serial')+1
            desired=2 if a.enable else 1 if a.observe else 0;config(desired,serial)
            result={'pid':game[0],'mode':desired,'serial':serial,'game_verified':False,'duration_limit_seconds':300}
        else:
            fixture=json.loads((BUILD/'fixture_result.json').read_text())
            if not fixture.get('fixture_refused_hook') or fixture['dll_sha256']!=manifest['dll_sha256']:raise ValueError('Run matching fixture first')
            initial=inspect()
            if initial['pid']!=game[0] or not initial['actor_survey']['stable']:raise ValueError('Unstable current player')
            pe=pefile.PE(str(ROOT.parent/'冥想功能/research/binary_copy/CrimsonDesert.exe'),fast_load=True)
            r=Reader(*game[:3])
            try:
                if r.read(game[1]+0x2274ce5,32)!=pe.get_data(0x2274ce5,32):raise ValueError('Evaluator code already modified')
            finally:r.close()
            if a.load:
                if (BUILD/'LOADED.json').exists():raise ValueError('Prior load record: inspect it before any retry')
                config(0,0)
            result=loader.run(game[0],load=a.load)
            if a.load:(BUILD/'LOADED.json').write_text(json.dumps(result,indent=2))
        (BUILD/('control_'+str(time.time_ns())+'.json')).write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
