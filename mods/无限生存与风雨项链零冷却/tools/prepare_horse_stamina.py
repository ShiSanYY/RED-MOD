"""Seal the delivered baseline and inspect native 2944 code without game writes."""
from pathlib import Path
import hashlib, json, shutil, zipfile
import pefile, capstone

MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
OUT = MOD / 'research/horse-stamina'
BASELINE = MOD / 'build/horse-stamina-baseline-1.0.7'
GAME = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
EXPECTED = '6d348be9d52f81bd35cf7c55e73a5dbfc96cc8268438387c91f7f62c82381fa7'
def sha(data): return hashlib.sha256(data).hexdigest()
def save(path, value): path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf8')

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT/'BASELINE.json').exists():
        baseline = json.loads((OUT/'BASELINE.json').read_text('utf8'))
        for name, digest in baseline['files'].items():
            assert sha((BASELINE/name).read_bytes()) == digest
    else:
        BASELINE.mkdir(parents=True, exist_ok=True)
        files = {}
        for folder in ['src/game-2944', 'tests/game-2944', 'build/game-2944', 'dist']:
            for source in (MOD/folder).iterdir():
                if not source.is_file(): continue
                # Archive contents separately; don't create a second installation ZIP.
                if source.suffix == '.zip':
                    with zipfile.ZipFile(source) as z:
                        assert z.testzip() is None
                        for name in z.namelist():
                            if name.endswith('/'): continue
                            target = BASELINE/'payload'/name
                            assert target.resolve().is_relative_to(BASELINE.resolve())
                            target.parent.mkdir(parents=True, exist_ok=True)
                            target.write_bytes(z.read(name))
                            files[str(target.relative_to(BASELINE))] = sha(target.read_bytes())
                    continue
                target = BASELINE/folder/source.name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
                files[str(target.relative_to(BASELINE))] = sha(target.read_bytes())
        for name in ['README.md', 'tools/build_2944.py']:
            target=BASELINE/name;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(MOD/name,target);files[name]=sha(target.read_bytes())
        packages={str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in (ROOT/'mods').glob('*/dist/*.zip')}
        save(OUT/'BASELINE.json', {'version':'1.0.7','game_build':'2944','files':files,
             'delivered_packages':packages,'previous_gameplay_acceptance':'2944 gameplay and combination pending per README'})
    data=GAME.read_bytes();assert sha(data)==EXPECTED
    pe=pefile.PE(data=data,fast_load=True)
    md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
    # Existing resource entry/lookup/evaluation, plus hierarchy RTTI for independent review.
    sites={0xcaf70fb:0x250,0x17add40:0x160,0x17b40c0:0x180}
    for rva,length in sites.items():
        (OUT/f'native-{rva:x}.txt').write_text('\n'.join(
            f'{x.address:09x} {x.bytes.hex():32} {x.mnemonic} {x.op_str}'
            for x in md.disasm(pe.get_data(rva,length),rva)),encoding='utf8')
    hooks=json.loads((ROOT/'research/update-2944/HOOK-RANGES.json').read_text('utf8'))
    save(OUT/'EXISTING-HOOK-AUDIT.json',{'game_sha256':EXPECTED,'source_report_sha256':sha((ROOT/'research/update-2944/HOOK-RANGES.json').read_bytes()),
         'report':hooks,'new_hook_selected':False,'actual_enabled_modules':'pending: game not running',
         'load_order':'pending current module inventory; keep existing entry guards and process mutex'})
    print('Baseline sealed; current EXE hash verified; native listings and existing hook inventory saved.')

if __name__=='__main__': main()
