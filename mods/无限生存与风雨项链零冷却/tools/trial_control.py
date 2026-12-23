"""Pinned resource candidate loader/controller; no game-directory file writes."""
import argparse,ctypes as c,hashlib,json,time
from ctypes import wintypes as w
from pathlib import Path
import pefile
import native_loader as loader
from memory_readonly import find_game,Reader
from static_survey import ROOT

OUT=ROOT/'build/resource-trial-v2'
DLL=OUT/'ResourceTrial.dll'
ENTRY_RVA=0xc4e6a80
HOOK_TEST=OUT/'hook-tests-result.txt'
loader.ROOT=ROOT;loader.TRIAL=OUT;loader.DLL=DLL
ALLOWED={'StartResourceTrial','StopResourceTrial','ResourceTrialState','ResourceTrialChanges','HealthChanges','StaminaChanges','SpiritChanges'}
K=loader.K
K.GetExitCodeThread.argtypes=[w.HANDLE,c.POINTER(w.DWORD)];K.GetExitCodeThread.restype=w.BOOL

def command(game,name):
    if name not in ALLOWED:raise ValueError('Unsupported command')
    validation=json.loads((OUT/'host_validation.json').read_text())
    if loader.sha(DLL)!=validation['dll_sha256']:raise ValueError('DLL differs from tested candidate')
    mapped=loader.modules(game[0]);matches=[m for m in mapped if m['path'].resolve()==DLL.resolve()]
    if len(matches)!=1:raise ValueError('Expected exactly one loaded pinned candidate')
    pe=pefile.PE(str(DLL));exports={s.name.decode():s.address for s in pe.DIRECTORY_ENTRY_EXPORT.symbols if s.name}
    rva=exports[name];fn=matches[0]['base']+rva
    read=Reader(*game[:3])
    try:
        if read.read(fn,24)!=pe.get_data(rva,24):raise ValueError('Command function code differs')
    finally:read.close()
    h=K.OpenProcess(0x043a,False,game[0]);loader.check(h)
    thread=None
    try:
        if loader.identity(h)!=loader.GAME.resolve():raise ValueError('Target changed')
        tid=w.DWORD();thread=K.CreateRemoteThread(h,None,0,fn,None,0,c.byref(tid));loader.check(thread)
        wait=K.WaitForSingleObject(thread,10000)
        if wait!=0:
            (OUT/'UNCERTAIN_COMMAND.json').write_text(json.dumps({'pid':game[0],'name':name,'tid':tid.value,'wait':wait}),encoding='utf-8')
            raise RuntimeError('Command outcome unknown; do not retry or unload')
        code=w.DWORD();loader.check(K.GetExitCodeThread(thread,c.byref(code)))
        return {'command':name,'result':code.value,'pid':game[0]}
    finally:
        if thread:K.CloseHandle(thread)
        K.CloseHandle(h)

def main():
    p=argparse.ArgumentParser();p.add_argument('--load',action='store_true');p.add_argument('--command',choices=sorted(ALLOWED));args=p.parse_args()
    if args.load and args.command:raise ValueError('Load and commands are separate')
    if (OUT/'UNCERTAIN_COMMAND.json').exists() or (OUT/'UNCERTAIN_LOAD.json').exists():raise ValueError('Uncertain previous operation requires investigation')
    game=find_game()
    if not game or loader.sha(Path(game[3]))!=loader.GAME_HASH:raise ValueError('Expected supported running game')
    if args.command:
        result=command(game,args.command)
    else:
        # Both local host refusal and independent native hook fixture must pass.
        validation=json.loads((OUT/'host_validation.json').read_text())
        if not validation['non_game_host_refused'] or validation['dll_sha256']!=loader.sha(DLL):raise ValueError('Candidate has not passed host validation')
        if '6000 native hook calls passed' not in HOOK_TEST.read_text():raise ValueError('Native hook fixture not verified')
        r=Reader(*game[:3]);image=pefile.PE(str(ROOT/'research/binary_copy/CrimsonDesert.exe'),fast_load=True)
        try:
            if r.read(game[1]+ENTRY_RVA,32)!=image.get_data(ENTRY_RVA,32):raise ValueError('Resource entry already modified; no load')
        finally:r.close()
        (OUT/'BUILD.json').write_text(json.dumps({'dll_sha256':validation['dll_sha256']}),encoding='utf-8')
        result=loader.run(game[0],load=args.load)
        if result.get('result')=='unknown_do_not_retry':(OUT/'UNCERTAIN_LOAD.json').write_text(json.dumps(result),encoding='utf-8')
    target=OUT/f'operation-{time.time_ns()}.json';target.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
