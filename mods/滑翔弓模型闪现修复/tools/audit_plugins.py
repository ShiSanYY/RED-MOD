import sys,json,hashlib,zipfile,ctypes as c
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'冥想功能/tools'))
from probe_running_game import Reader,find_game,snapshot,ModuleEntry,K
import pefile
game=find_game();r=Reader(*game[:3]);modules=[]
h=snapshot(0x18,game[0]);e=ModuleEntry();e.size=c.sizeof(e)
try:
    ok=K.Module32FirstW(h,c.byref(e))
    while ok:
        modules.append({'name':e.name,'path':e.path,'base':hex(e.base),'size':e.image_size})
        ok=K.Module32NextW(h,c.byref(e))
finally:K.CloseHandle(h)
packages={}
for mod in ROOT.parent.iterdir():
    for z in (mod/'dist').glob('*.zip'):
        with zipfile.ZipFile(z) as archive:
            for n in archive.namelist():
                if n.lower().endswith('.asi'):
                    packages[hashlib.sha256(archive.read(n)).hexdigest()]=str(z)
for m in modules:
    if m['name'].lower().endswith('.asi'):
        m['sha256']=hashlib.sha256(Path(m['path']).read_bytes()).hexdigest()
        m['matching_current_package']=packages.get(m['sha256'])
pe=pefile.PE(game[3],fast_load=True);checks=[]
try:
    for address,n in [(0x9e1130,96),(0x2cbb2d0,32),(0x2cc8aa0,32),(0x2cc8ba0,32),(0x3f6980,32)]:
        disk=pe.get_data(address,n);live=r.read(game[1]+address,n)
        checks.append({'rva':hex(address),'length':n,'matches_disk':disk==live,'live':live.hex(),'disk':disk.hex()})
finally:r.close()
report={'pid':game[0],'modules':modules,'entry_checks':checks,'limitation':'Entry comparison does not exclude upstream callers, data modifications, or resource mods.'}
(ROOT/'research/plugin-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'plugins':[m for m in modules if m['name'].lower().endswith('.asi')],'entry_checks':[{k:v for k,v in x.items() if k not in ('live','disk')} for x in checks]},ensure_ascii=True))
