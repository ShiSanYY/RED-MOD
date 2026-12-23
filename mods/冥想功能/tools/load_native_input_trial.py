"""Project-only native input candidate. Explicit fixture/load/execute modes."""
import argparse
import json
import os
import subprocess
import time
from datetime import datetime,timezone
import pefile
import load_native_trial as loader
from probe_playback_clock import open_session
from probe_running_game import Reader
from probe_native_input_entry import inspect_live
from probe_native_clip_library import observe_library
ROOT=loader.ROOT
BUILD=ROOT/'build/native-input-trial'
loader.TRIAL=BUILD
loader.DLL=BUILD/'NativeInputTrial.dll'
loader.FIXTURE=BUILD/'native_dll_host.exe'
LOG=BUILD/'NativeInputTrial.jsonl'
CONFIG=BUILD/'NativeInputTrial.ini'
def rows():
    return [json.loads(x) for x in LOG.read_text(encoding='utf-8').splitlines(keepends=True) if x.endswith('\n')]
def preflight():
    game,anchor=open_session()
    pe=pefile.PE(str(ROOT/'research/binary_copy/CrimsonDesert.exe'),fast_load=True)
    reader=Reader(*game[:3])
    try: report=inspect_live(reader,game,anchor,pe)
    finally: reader.close()
    if not report['pending_input_empty']:raise ValueError('Native input already pending')
    library=observe_library(game,anchor)
    if not library['links_stable'] or len(library.get('meditation',{}).get('clips',[]))!=3:raise ValueError('Missing current meditation library')
    for clip in library['meditation']['clips']:
        resource=clip.get('resource') or {}
        if resource.get('vtable_rva')!='0x5a46a48' or resource.get('inactive_15')!=0 or resource.get('name',{}).get('text')!=clip['target']:raise ValueError('Missing native meditation clip')
    for mod in loader.modules(game[0]):
        if mod['path'].resolve().is_relative_to((ROOT/'build').resolve()) and mod['path'].resolve()!=loader.DLL.resolve():raise ValueError('Another project module is resident; no competing hooks')
    return game,report
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--fixture',action='store_true');mode.add_argument('--load',action='store_true');mode.add_argument('--execute',action='store_true')
    args=parser.parse_args()
    if args.fixture:
        before=LOG.stat().st_size if LOG.exists() else 0
        child=subprocess.Popen([str(loader.FIXTURE)],cwd=BUILD,creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.PIPE,text=True)
        result=loader.run(child.pid,load=True,fixture=True)
        for _ in range(50):
            tail=LOG.read_bytes()[before:].decode('utf-8') if LOG.exists() else ''
            if 'unsupported_host_or_code' in tail:break
            time.sleep(.1)
        assert result['result']=='module_mapped' and 'unsupported_host_or_code' in tail and 'ready_passthrough' not in tail
        child.wait(timeout=25)
        result['fixture_refused_game_calls']=True
    else:
        game,live=preflight()
        if args.execute:
            manifest=json.loads((BUILD/'BUILD.json').read_text())
            assert loader.sha(loader.DLL)==manifest['dll_sha256']
            assert len([m for m in loader.modules(game[0]) if m['path'].resolve()==loader.DLL.resolve()])==1
            log=rows();starts=[i for i,r in enumerate(log) if r['event']=='loaded_no_hook_yet']
            assert starts and log[starts[-1]]['pid']==game[0]
            current=log[starts[-1]:];names=[r['event'] for r in current]
            assert 'ready_passthrough' in names and not any(x in names for x in ('armed_one_native_attempt','native_input_returned','expired_no_call','pending_cancelled'))
            assert CONFIG.read_text(encoding='ascii').replace(' ','').strip()=='[Trial]\nEnabled=1\nExecute=0\nRequestSerial=0'
            temporary=CONFIG.with_suffix('.pending.ini');temporary.write_text('[Trial]\nEnabled=1\nExecute=1\nRequestSerial=1\n',encoding='ascii');os.replace(temporary,CONFIG)
            result={'pid':game[0],'command_sent':True,'live':live}
        else:
            result=loader.run(game[0],load=args.load);result['live']=live
    output=ROOT/'research/runtime_observations'/('native_input_trial_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    output.write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps({'output':str(output),**result},indent=2))
if __name__=='__main__':main()
