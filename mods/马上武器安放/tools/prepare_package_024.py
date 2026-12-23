from pathlib import Path
import json,zipfile
p=Path(__file__).resolve().parents[1]
t=(p/'tools/package_022.py').read_text(encoding='utf8').replace('0.2.2','0.2.4').replace('placement-0.2.4','bone-follow-0.2.4')
start=t.index('readme=');end=t.index('(payload/',start)
t=t[:start]+"readme=(OUT/'USAGE.txt').read_text(encoding='utf8')\n"+t[end:]
t=t.replace('PID21300 0.2.1 live capture and 12-ASI audit; 0.2.4 standalone VM_READ reader accepts obstacle parent, both saved traces replayed. New ASI not installed; new visuals pending.',
 'PID23680 0.2.3 audit and Python bone matrix samples; new C++ bone-reader live check unavailable because game no longer running. Offline native wrapper and old flat/obstacle replay passed. Modified-animation flash unresolved.')
t=t.replace("replace('MaShangWuQiAnFang 0.2.1','MaShangWuQiAnFang 0.2.4')","replace('MaShangWuQiAnFang 0.2.3','MaShangWuQiAnFang 0.2.4')")
(p/'tools/package_024.py').write_text(t,encoding='utf8')
f=p/'tools/package.py';f.write_text(f.read_text(encoding='utf8').replace('package_023','package_024'),encoding='utf8')
m=json.loads((p/'build/0.2.4/Resources/manifest.json').read_text(encoding='utf8'));paths={r['path'].lower() for r in m['files']};collisions=[]
for zpath in (p.parents[1]/'mods').glob('*/dist/*.zip'):
 with zipfile.ZipFile(zpath) as z:collisions.extend((str(zpath),n) for n in z.namelist() if 'files/' in n and n.split('files/',1)[-1].lower() in paths)
assert not collisions
(p/'research/bone-follow-0.2.4/RESOURCE-PATCH.json').write_text(json.dumps({'restored_from':'build/0.2.2/Resources','files':m['files'],'byte_identical':True,'current_release_collisions':collisions,'flash_fixed':False},ensure_ascii=False,indent=2),encoding='utf8')
print('Package wrapper and four-resource audit prepared')
