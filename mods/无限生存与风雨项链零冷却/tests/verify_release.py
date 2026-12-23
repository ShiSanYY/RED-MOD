"""Release exports, inert loading, config contracts, archive and imports."""
import ctypes,hashlib,json,zipfile
from pathlib import Path
import pefile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/release-1.0.0'
reports=[]
for name,source in [('SurvivalResources.dll','resource_runtime.cpp'),('SurvivalProtection.dll','protection_runtime.cpp')]:
 p=OUT/name;pe=pefile.PE(str(p));exports={s.name.decode() for s in pe.DIRECTORY_ENTRY_EXPORT.symbols if s.name}
 assert {'StartMod','StopMod','ModState','ModActive','EnabledFlags'}<=exports
 module=ctypes.WinDLL(str(p))
 def call(n):
  fn=getattr(module,n);fn.argtypes=[ctypes.c_void_p];fn.restype=ctypes.c_ulong;return fn(None)
 assert call('ModState')==0 and call('ModActive')==0
 assert call('StartMod')==3 and call('ModActive')==0
 assert call('StopMod')==0 and call('ModActive')==0
 code=(ROOT/'src'/source).read_text(encoding='utf-8')
 assert 'GetTickCount64()+300000' not in code and 'numeric_limits<unsigned long long>::max()' in code
 imports=[e.dll.decode() for e in pe.DIRECTORY_ENTRY_IMPORT]
 allowed={'kernel32.dll','ntdll.dll','msvcrt.dll','bcrypt.dll','advapi32.dll','user32.dll'}
 assert all(n.lower() in allowed or n.lower().startswith('api-ms-win-') for n in imports),imports
 reports.append({'module':name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'imports':imports,'dormant':True,'non_game_host_refused':True,'persistent_source_contract':True})
package=json.loads((OUT/'package.json').read_text(encoding='utf-8'))
with zipfile.ZipFile(package['zip']) as z:
 assert z.testzip() is None
 entries=z.namelist();assert len(entries)==package['files']
 assert all(not n.startswith('/') and '..' not in Path(n).parts and '/.runtime/' not in n for n in entries)
 assert not any(Path(n).name.lower()=='crimsondesert.exe' for n in entries)
 prefix=entries[0].split('/')[0]+'/'
 manifest=json.loads(z.read(prefix+'manifest.json'))
 for f in manifest['files']:assert hashlib.sha256(z.read(prefix+f['name'])).hexdigest()==f['sha256']
(OUT/'release-validation.json').write_text(json.dumps({'modules':reports,'archive_integrity':True,'archive_files':len(entries),'game_test':'not_repeated_user_waived_death_tests'},indent=2),encoding='utf-8')
print(json.dumps(reports,indent=2));print('Archive integrity, export contracts and inert-host checks passed. No release game injection performed.')
