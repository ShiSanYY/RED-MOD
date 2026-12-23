"""Package diagnostic binary only; never deploy into the game directory."""
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
build = ROOT / 'build/campfire-probe-0.1.0'
manifest = json.loads((build / 'BUILD.json').read_text(encoding='utf-8-sig'))
binary = (build / 'CrimsonCampfireProbe.asi').read_bytes()
if manifest['guard_tests'] != 'passed' or hashlib.sha256(binary).hexdigest() != manifest['sha256']:
    raise ValueError('Diagnostic build verification mismatch')
files = {'CrimsonCampfireProbe.asi': binary,
         'README.txt': (ROOT / 'docs/篝火诊断包说明.md').read_bytes(),
         'THIRD_PARTY_NOTICES.txt': (ROOT / 'THIRD_PARTY_NOTICES.txt').read_bytes()}
out = ROOT / 'dist/诊断'
out.mkdir(parents=True, exist_ok=True)
target = out / '冥想篝火-原版对象诊断-0.1.0-DMM.zip'
with zipfile.ZipFile(target, 'x', zipfile.ZIP_DEFLATED) as archive:
    for name, data in files.items():
        archive.writestr(name, data)
with zipfile.ZipFile(target) as archive:
    if archive.namelist() != list(files) or archive.testzip() is not None:
        raise ValueError('Package validation failed')
    for name, data in files.items():
        if archive.read(name) != data:
            raise ValueError('Packaged bytes differ')
digest = hashlib.sha256(target.read_bytes()).hexdigest()
target.with_suffix('.zip.sha256').write_text(f'{digest}  {target.name}\n', encoding='utf8')
sources = [*sorted((ROOT / 'src/campfire-2850').glob('*')), ROOT / 'tools/build_campfire_probe.ps1',
           ROOT / 'tools/verify_campfire_probe.py', ROOT / 'tools/package_campfire_probe.py']
(build / 'PUBLISHED.json').write_text(json.dumps({'package': str(target), 'sha256': digest,
    'diagnostic_only': True, 'gameplay_verified': False,
    'sources': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}}, ensure_ascii=False, indent=2), encoding='utf8')
print(json.dumps({'package': str(target), 'sha256': digest, 'bytes': target.stat().st_size}, ensure_ascii=False))
