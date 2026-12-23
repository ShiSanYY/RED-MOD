"""Explicit project-only DLL load; default is READ-ONLY preflight.

No debugger, executable resource edits, arbitrary DLLs, or animation calls on
remote threads. The only remote thread entry is the verified Windows loader.
Timeouts leave the live thread/path alone and must NOT be retried automatically.
"""
import argparse
import ctypes as c
from ctypes import wintypes as w
import hashlib
import json
from pathlib import Path
import subprocess
import time

from probe_running_game import ModuleEntry, snapshot, ROOT

K = c.WinDLL('kernel32', use_last_error=True)
TRIAL = ROOT / 'build/native-trial'
DLL = TRIAL / 'NativeClipTrial.dll'
FIXTURE = TRIAL / 'native_dll_host.exe'
GAME = Path(r'E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe')
GAME_HASH = '4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454'
# Current Valve-signed overlay, inspected on this machine. This is a narrow
# allowance for preserving its existing hook, NEVER bypassing it or calling a
# private overlay address as our remote thread entry.
OVERLAY = Path(r'E:\Steam\gameoverlayrenderer64.dll')
OVERLAY_HASH = '59057f983ae6f02b7eb2495bf65e0430129dd81dff8d9628c764bd1a07e23fee'
OVERLAY_PREFIX = bytes.fromhex('48895c2410574883ec50803df7310e0000488bd9746d488b7c2458488bd14c8bc7')[:32]
K.CloseHandle.argtypes=[w.HANDLE]; K.CloseHandle.restype=w.BOOL
K.Module32FirstW.argtypes=[w.HANDLE,c.POINTER(ModuleEntry)]; K.Module32FirstW.restype=w.BOOL
K.Module32NextW.argtypes=[w.HANDLE,c.POINTER(ModuleEntry)]; K.Module32NextW.restype=w.BOOL
K.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD]; K.OpenProcess.restype=w.HANDLE
K.QueryFullProcessImageNameW.argtypes=[w.HANDLE,w.DWORD,w.LPWSTR,c.POINTER(w.DWORD)]
K.QueryFullProcessImageNameW.restype=w.BOOL
K.GetModuleHandleW.argtypes=[w.LPCWSTR]; K.GetModuleHandleW.restype=w.HMODULE
K.GetProcAddress.argtypes=[w.HMODULE,c.c_char_p]; K.GetProcAddress.restype=c.c_void_p
K.GetModuleHandleExW.argtypes=[w.DWORD,w.LPCWSTR,c.POINTER(w.HMODULE)]; K.GetModuleHandleExW.restype=w.BOOL
K.GetModuleFileNameW.argtypes=[w.HMODULE,w.LPWSTR,w.DWORD]; K.GetModuleFileNameW.restype=w.DWORD
K.ReadProcessMemory.argtypes=[w.HANDLE,c.c_void_p,c.c_void_p,c.c_size_t,c.POINTER(c.c_size_t)]
K.ReadProcessMemory.restype=w.BOOL
K.VirtualAllocEx.argtypes=[w.HANDLE,c.c_void_p,c.c_size_t,w.DWORD,w.DWORD]; K.VirtualAllocEx.restype=c.c_void_p
K.VirtualFreeEx.argtypes=[w.HANDLE,c.c_void_p,c.c_size_t,w.DWORD]; K.VirtualFreeEx.restype=w.BOOL
K.WriteProcessMemory.argtypes=[w.HANDLE,c.c_void_p,c.c_void_p,c.c_size_t,c.POINTER(c.c_size_t)]
K.WriteProcessMemory.restype=w.BOOL
K.CreateRemoteThread.argtypes=[w.HANDLE,c.c_void_p,c.c_size_t,c.c_void_p,c.c_void_p,w.DWORD,c.POINTER(w.DWORD)]
K.CreateRemoteThread.restype=w.HANDLE
K.WaitForSingleObject.argtypes=[w.HANDLE,w.DWORD]; K.WaitForSingleObject.restype=w.DWORD


def check(ok):
    if not ok:
        raise c.WinError(c.get_last_error())


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def modules(pid):
    handle=snapshot(0x18,pid); item=ModuleEntry(); item.size=c.sizeof(item)
    result=[]
    try:
        ok=K.Module32FirstW(handle,c.byref(item))
        check(ok)
        while ok:
            result.append({'base':int(item.base),'size':item.image_size,'path':Path(item.path)})
            ok=K.Module32NextW(handle,c.byref(item))
        if c.get_last_error()!=18:
            raise c.WinError(c.get_last_error())
    finally:
        K.CloseHandle(handle)
    return result


def identity(handle):
    path=c.create_unicode_buffer(32768); size=w.DWORD(len(path))
    check(K.QueryFullProcessImageNameW(handle,0,path,c.byref(size)))
    return Path(path.value).resolve()


def known_steam_chain(remote, raw, local, mapped, read, digest=sha):
    """Verify the two observed export -> bridge -> signed-overlay encodings.

    PID25880 uses a relative bridge to the same verified overlay function;
    the earlier process used an absolute FF25 bridge. Neither is bypassed.
    """
    if len(raw)!=32 or len(local)!=32 or raw[0]!=0xe9 or raw[5:]!=local[5:]:
        return False
    bridge=remote+5+int.from_bytes(raw[1:5],'little',signed=True)
    thunk=read(bridge,14)
    if len(thunk)!=14:
        return False
    if thunk[:6]==b'\xff\x25\x00\x00\x00\x00':
        target=int.from_bytes(thunk[6:14],'little')
    elif thunk[0]==0xe9 and thunk[5:]==b'\0'*9:
        target=bridge+5+int.from_bytes(thunk[1:5],'little',signed=True)
    else:
        return False
    found=[m for m in mapped if m['path'].resolve()==OVERLAY.resolve()
           and target==m['base']+0xad730 and 0xad730+32<m['size']]
    return (len(found)==1 and digest(OVERLAY)==OVERLAY_HASH
            and read(target,32)==OVERLAY_PREFIX)


def loader_address(handle, mapped):
    # GetProcAddress may resolve to KernelBase, not Kernel32. Find the actual
    # owning module and apply its RVA to that exact module in the target.
    fn=K.GetProcAddress(K.GetModuleHandleW('kernel32.dll'),b'LoadLibraryW'); check(fn)
    owner=w.HMODULE()
    check(K.GetModuleHandleExW(0x6,c.cast(fn,w.LPCWSTR),c.byref(owner)))
    path=c.create_unicode_buffer(32768); check(K.GetModuleFileNameW(owner,path,len(path)))
    matches=[m for m in mapped if m['path'].resolve()==Path(path.value).resolve()]
    if len(matches)!=1:
        raise ValueError('Windows loader module is missing or ambiguous')
    module=matches[0]; offset=fn-owner.value
    if not 0<=offset<module['size']-32:
        raise ValueError('Loader address outside owning module')
    remote=module['base']+offset
    def read(address,size):
        if not 0x10000<=address<0x0000800000000000-size or not 0<size<=32:
            raise ValueError('Invalid loader verification read')
        data=c.create_string_buffer(size); done=c.c_size_t()
        check(K.ReadProcessMemory(handle,address,data,size,c.byref(done)))
        if done.value!=size:
            raise ValueError('Incomplete loader verification read')
        return data.raw
    raw=read(remote,32); local=c.string_at(fn,32)
    if raw!=local and not known_steam_chain(remote,raw,local,mapped,read):
        raise ValueError('Unrecognized Windows loader modification; no thread created')
    return remote


def run(pid, load=False, fixture=False):
    if not DLL.resolve().is_relative_to(ROOT.resolve()) or not DLL.is_file():
        raise ValueError('Trial DLL missing or outside project')
    manifest=json.loads((TRIAL/'BUILD.json').read_text(encoding='utf-8-sig'))
    if sha(DLL)!=manifest['dll_sha256']:
        raise ValueError('DLL differs from verified build manifest')
    # Read-only handle and target path validation BEFORE obtaining write rights.
    handle=K.OpenProcess(0x1010,False,pid); check(handle)
    report={'pid':pid,'dll':str(DLL),'dll_sha256':manifest['dll_sha256'],
            'debugger_started':False,'game_files_written':False,'load_requested':load}
    try:
        path=identity(handle)
        if fixture:
            if path!=FIXTURE.resolve() or sha(path)!=manifest['fixture_sha256']:
                raise ValueError('Only the exact owned DLL host is allowed as a fixture')
        elif path!=GAME.resolve() or sha(path)!=GAME_HASH:
            raise ValueError('Game path/version does not match pinned executable')
        mapped=modules(pid)
        if any(m['path'].name.lower()==DLL.name.lower() for m in mapped):
            raise ValueError('Trial already loaded; do not inject again or hot reload')
        entry=loader_address(handle,mapped)
        report.update(target_path=str(path),preflight_ok=True,windows_loader=hex(entry))
    finally:
        K.CloseHandle(handle)
    if not load:
        return report
    # Mutation is available only with explicit --load, never a side effect of
    # import/preflight. No game-animation function is used as a thread entry.
    handle=K.OpenProcess(0x043a,False,pid); check(handle)
    allocated=None; thread=None; completed=False; started=False
    try:
        if identity(handle)!=path:
            raise ValueError('Process identity changed')
        mapped=modules(pid)
        if any(m['path'].name.lower()==DLL.name.lower() for m in mapped):
            raise ValueError('Another load already installed the trial')
        entry=loader_address(handle,mapped)
        payload=(str(DLL.resolve())+'\0').encode('utf-16-le')
        allocated=K.VirtualAllocEx(handle,None,len(payload),0x3000,0x04); check(allocated)
        done=c.c_size_t(); data=c.create_string_buffer(payload)
        check(K.WriteProcessMemory(handle,allocated,data,len(payload),c.byref(done)))
        if done.value!=len(payload):
            raise ValueError('Incomplete DLL-path write')
        tid=w.DWORD()
        thread=K.CreateRemoteThread(handle,None,0,entry,allocated,0,c.byref(tid)); check(thread)
        started=True
        wait=K.WaitForSingleObject(thread,10000)
        completed=wait==0
        report.update(loader_thread_id=tid.value,wait_result=wait,loader_thread_completed=completed)
        if not completed:
            report.update(result='unknown_do_not_retry',retained_path_buffer=hex(allocated))
        else:
            found=[m for m in modules(pid) if m['path'].resolve()==DLL.resolve()]
            report.update(result='module_mapped' if len(found)==1 else 'module_not_mapped',
                          mapped_base=hex(found[0]['base']) if len(found)==1 else None)
        # A mapped module is NOT evidence that the hook initialized or a clip played.
        return report
    finally:
        if allocated and (completed or not started):
            K.VirtualFreeEx(handle,allocated,0,0x8000)
        if thread:
            K.CloseHandle(thread)
        K.CloseHandle(handle)


def self_test():
    log=TRIAL/'NativeClipTrial.log'
    before=log.stat().st_size if log.exists() else 0
    child=subprocess.Popen([str(FIXTURE)],cwd=TRIAL,creationflags=subprocess.CREATE_NO_WINDOW,
                           stdout=subprocess.PIPE,text=True)
    try:
        report=run(child.pid,load=True,fixture=True)
        deadline=time.monotonic()+5
        tail=''
        while time.monotonic()<deadline:
            if log.exists():
                with log.open('rb') as f:
                    f.seek(before); tail=f.read().decode('ascii')
            if 'unsupported_host_or_code' in tail:
                break
            time.sleep(.1)
        if report['result']!='module_mapped' or 'unsupported_host_or_code' not in tail or 'ready_passthrough' in tail:
            raise RuntimeError('DLL fixture did not load and refuse the non-game host correctly')
        report.update(self_test='passed',hook_installed=False,host_rejected=True,log=tail)
        return report
    finally:
        # The owned fixture exits on its own. Never terminate a game here.
        child.communicate(timeout=20)


def main():
    global TRIAL, DLL, FIXTURE
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid',type=int)
    parser.add_argument('--load',action='store_true')
    parser.add_argument('--self-test',action='store_true')
    parser.add_argument('--artifact', choices=('sit-down', 'cached-dance'), default='sit-down',
                        help='Fixed project build; existing loaded trials still forbid any reload')
    args=parser.parse_args()
    if args.artifact == 'cached-dance':
        TRIAL = ROOT / 'build/native-trial-cached-dance'
        DLL = TRIAL / 'NativeClipTrial.dll'
        FIXTURE = TRIAL / 'native_dll_host.exe'
    if args.self_test:
        if args.pid or args.load:
            parser.error('--self-test cannot be combined with game arguments')
        report=self_test(); path=TRIAL/'dll-host-test.json'
    else:
        if not args.pid:
            parser.error('Provide the exact target PID; no automatic process selection')
        report=run(args.pid,args.load); path=TRIAL/('load-'+str(args.pid)+'-'+str(time.time_ns())+'.json')
    path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'report':str(path),**report},indent=2))


if __name__=='__main__':
    main()
