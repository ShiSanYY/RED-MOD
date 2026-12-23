"""Build isolated 2944 adaptation and run production callback regressions."""
import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parents[1]

def main():
    spec = importlib.util.spec_from_file_location('baseline_build', ROOT/'tools/build_mounted_entry_1_0_6.py')
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    build.OUT = ROOT/'build/game-2944'
    build.SRC = ROOT/'src/game-2944'
    build.OUT.mkdir(parents=True, exist_ok=True)
    tests = ROOT/'tests/game-2944'
    tests.mkdir(parents=True, exist_ok=True)
    mapping = json.loads((PROJECT/'research/update-2944/relocation-evidence.json').read_text('utf8'))
    source = (ROOT/'tests/mounted-entry-1.0.6/release_tests.cpp').read_text('utf8')
    source = source.replace('../../src/mounted-entry-1.0.6/', '../../src/game-2944/')
    source = re.sub(r'\b0x([0-9a-fA-F]{5,8})\b', lambda m: mapping.get(hex(int(m[1],16)), {}).get('new',m[0]), source)
    (tests/'release_tests.cpp').write_text(source, encoding='utf8')
    dependency = build.BASE/'dependency'
    common = [build.ZIG,'c++','-std=c++23','-O2','-Wall','-Wextra','-Werror','-DZYDIS_STATIC_BUILD','-I',dependency,'-I',build.SRC]
    objects = [dependency/'hook.obj',build.BASE/'zydis.obj']
    build.run('release-test',common+[tests/'release_tests.cpp',ROOT/'tests/game-2850/bridge_fixture.S',build.SRC/'native_bridge.S',*objects,'-lbcrypt','-o',build.OUT/'release_tests.exe'])
    build.run('release-test-run',[build.OUT/'release_tests.exe'])
    asi = build.OUT/'HuoQiangMianZhuangDan.asi'
    build.run('compile-asi',common+['-shared',build.SRC/'firearm_release.cpp',build.SRC/'native_bridge.S',*objects,'-lbcrypt','-o',asi])
    record = {'version':'1.0.7','game_build':'1.0.0.2944','asi_sha256':build.hashlib.sha256(asi.read_bytes()).hexdigest(),'release_test':'passed','gameplay_verified':False,'deployed':False,'status':'development; native resource and live-reader verification pending'}
    (build.OUT/'BUILD.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')

if __name__ == '__main__':
    main()
