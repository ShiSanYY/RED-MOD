"""Test actual Windows protection restoration on this helper's own allocation only.

Replays one legal interleaving; does not load a Mod or reproduce the game hang.
"""
import ctypes as c, json
from ctypes import wintypes as w
from pathlib import Path
K=c.WinDLL('kernel32',use_last_error=True)
K.VirtualAlloc.argtypes=[c.c_void_p,c.c_size_t,w.DWORD,w.DWORD];K.VirtualAlloc.restype=c.c_void_p
K.VirtualProtect.argtypes=[c.c_void_p,c.c_size_t,w.DWORD,c.POINTER(w.DWORD)];K.VirtualProtect.restype=w.BOOL
K.VirtualFree.argtypes=[c.c_void_p,c.c_size_t,w.DWORD];K.VirtualFree.restype=w.BOOL
p=K.VirtualAlloc(None,4096,0x3000,0x20)
if not p:raise c.WinError(c.get_last_error())
def protect(offset,value):
 old=w.DWORD()
 if not K.VirtualProtect(p+offset,8,value,c.byref(old)):raise c.WinError(c.get_last_error())
 return old.value
result={'scope':'helper private page only; real VirtualProtect calls; deterministic interleaving, no game access'}
try:
 # Distinct 8-byte hook regions, the same 4 KiB page, separate DLL locks.
 a_old=protect(0x100,4)
 b_old=protect(0x200,4)
 protect(0x100,a_old)
 protect(0x200,b_old)
 final=protect(0,0x20)
 assert (a_old,b_old,final)==(0x20,4,4)
 # Process-wide serialization: B observes the restored executable protection.
 sa=protect(0x100,4);protect(0x100,sa)
 sb=protect(0x200,4);protect(0x200,sb)
 serialized=protect(0,0x20)
 assert (sa,sb,serialized)==(0x20,0x20,0x20)
 result.update(interleaved={'A_saved':hex(a_old),'B_saved':hex(b_old),'final':hex(final)},
               serialized={'A_saved':hex(sa),'B_saved':hex(sb),'final':hex(serialized)},passed=True)
finally:
 if not K.VirtualFree(p,0,0x8000):raise c.WinError(c.get_last_error())
Path(__file__).with_name('page-race-test.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result,indent=2))
