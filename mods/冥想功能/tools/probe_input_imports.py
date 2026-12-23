"""Readonly import preflight, including the specifically supported CrimsonRoute chain."""
import ctypes,json
from probe_playback_clock import open_session
from probe_running_game import Reader
import load_native_trial as loader
ALLOWED=r'E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonRoute.asi'
def inspect_imports(game,allow_chain=False):
    mods=loader.modules(game[0]);native=ctypes.WinDLL('user32');r=Reader(*game[:3]);result=[]
    try:
        system=next(m for m in mods if str(m['path']).lower()==r'c:\windows\system32\user32.dll')
        for name,rva in [('GetRawInputData',0x50db6a8),('GetAsyncKeyState',0x50db728),('PeekMessageW',0x50db930)]:
            local=ctypes.cast(getattr(native,name),ctypes.c_void_p).value
            offset=local-native._handle
            if not 0<=offset<system['size']:raise ValueError('Forwarded native export needs separate verification')
            expected=system['base']+offset;actual=r.ptr(game[1]+rva)
            owner=next((m for m in mods if m['base']<=actual<m['base']+m['size']),None)
            path=str(owner['path']) if owner else None
            compatible=actual==expected or (allow_chain and path and path.lower()==ALLOWED.lower())
            result.append({'name':name,'actual':hex(actual),'expected':hex(expected),'owner':path,'compatible':bool(compatible)})
        return {'pid':game[0],'read_only':True,'compatible':all(x['compatible'] for x in result),'imports':result}
    finally:r.close()
if __name__=='__main__':
    game,_=open_session();print(json.dumps(inspect_imports(game,True),indent=2))
