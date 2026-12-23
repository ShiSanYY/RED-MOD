"""Final read-only project delivery audit (no game access)."""
from pathlib import Path
import hashlib,json,zipfile,importlib.util
M=Path(__file__).resolve().parents[1];R=M.parents[1];B=M/'build/actions-merged-1.5.0'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
build=json.loads((B/'BUILD.json').read_text('utf8'));sealed=json.loads((B/'SEALED.json').read_text('utf8'))
p=M/'dist/冥想-1.5.0-2850-DMM.zip'
assert sha(p)==sealed['package_sha256']==p.with_suffix('.zip.sha256').read_text('utf8').split()[0]
assert sha(B/'MingXiang.asi')==sealed['asi_sha256']==build['asi_sha256']
for name,h in build['source_hashes'].items():assert sha(M/build['source']/name)==h
with zipfile.ZipFile(p) as z:
 assert z.testzip() is None and z.read('MingXiang.asi')==(B/'MingXiang.asi').read_bytes()
 assert [n for n in z.namelist() if n.endswith('.asi')]==['MingXiang.asi']
 assert b'IdleAction=0x7B' in z.read('CrimsonMeditation.ini')
 assert '禁用旧独立动作Mod' in z.read('使用说明.txt').decode('utf-8-sig')
assert set(M.joinpath('dist').iterdir())=={p,p.with_suffix('.zip.sha256')}
old=R/'mods/体术与勇气动作';assert not list((old/'dist').rglob('*.zip'))
retired=json.loads((old/'research/MERGED-RETIRED.json').read_text('utf8'));assert retired['replacement_sha256']==sha(p)
spec=importlib.util.spec_from_file_location('packager',R/'tools/maintenance/repackage_pinyin.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
assert len(mod.SPECS)==6 and all(s[1]!='ShengJiDongHua' for s in mod.SPECS)
assert mod.CHINESE['ShengCunHeLengQue']=='无限生存' and mod.CHINESE['MingXiang']=='冥想'
assert len(build['checks'])==30 and all(c['passed'] for c in build['checks'])
print('PASS: merged source/binary/package hashes; 30 suites; single ASI; F12 INI and migration instructions; old project installers removed; canonical six-Mod map')
print('PACKAGE SHA256',sha(p))
