"""Archive sources, implementation records, build evidence and dependencies.

No game executable, game assets, extracted native test bytes or runtime toolchain.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile
ROOT=Path(__file__).resolve().parents[1]
TEXT_EXT={'.cpp','.c','.h','.hpp','.inl','.py','.ps1','.md','.txt','.json','.ini','.bat','.s'}

def package(version,out):
    if not re.fullmatch(r'\d+\.\d+\.\d+(?:-[a-zA-Z0-9.-]+)?',version):raise ValueError('Invalid version')
    out=Path(out).resolve()
    if not out.is_relative_to(ROOT/'build'):raise ValueError('Build path outside project')
    files={}
    def add(path,name=None):
        path=Path(path)
        if path.is_symlink() or not path.is_file():raise ValueError(f'Expected a regular file: {path}')
        name=name or path.relative_to(ROOT).as_posix()
        if name in files:raise ValueError(f'Duplicate archive path: {name}')
        files[name]=path.read_bytes()
    for folder in ['src','tools','tests','docs']:
        for p in sorted((ROOT/folder).rglob('*')):
            if p.is_file() and p.suffix.lower() in TEXT_EXT and '__pycache__' not in p.parts and '聊天记录' not in p.name:add(p)
    for p in sorted((ROOT/'research').glob('PROGRESS*.md')):add(p)
    for name in ['README.md','CrimsonMeditation.ini','config.ini','requirements-dev.txt','THIRD_PARTY_NOTICES.txt']:add(ROOT/name)
    dep=ROOT/'research/third_party/safetyhook-0.6.9'
    for name in ['LICENSE','SOURCE.json','safetyhook.cpp','safetyhook.hpp','Zydis.c','Zydis.h']:add(dep/name)
    for p in sorted(out.iterdir()):
        if p.name=='BUILD.json' or p.name=='portable-load-results.json' or p.name.endswith('-results.txt'):
            add(p,'verification/release/'+p.name)
    baseline=ROOT/'build/sequence-equipment-v8/SequenceFullTrial.dll'
    if not baseline.is_file():baseline=ROOT/'verification/v8/SequenceFullTrial.dll'
    add(baseline,'verification/v8/SequenceFullTrial.dll')
    if hashlib.sha256(files['verification/v8/SequenceFullTrial.dll']).hexdigest()!='b0bac457d6c9d91b20e3df49700d72f573080994f52647506912d564749a8a5b':
        raise ValueError('Accepted V8 binary mismatch')
    evidence=['release_v8_acceptance_114.json','lantern_v8_game_load_113.json','lantern_v8_fixture_112.json','lantern_v8_visibility_after_113.json']
    for name in evidence:
        path=ROOT/'research'/name
        if not path.is_file():path=ROOT/'verification/v8'/name
        add(path,'verification/v8/'+name)
    v10=ROOT/'build/sequence-equipment-v10/SequenceFullTrial.dll'
    if not v10.is_file():v10=ROOT/'verification/v10/SequenceFullTrial.dll'
    add(v10,'verification/v10/SequenceFullTrial.dll')
    if hashlib.sha256(files['verification/v10/SequenceFullTrial.dll']).hexdigest()!='fa16e779637ea5f855f6115b4395281d761ef1a2bf20e01e31530a32d7f727be':
        raise ValueError('Accepted 4x V10 binary mismatch')
    v10_evidence=['v10_loaded_116.json','v10_combined_measurement_116.json','v10_environment_live_preflight_116.json',
        'npc_scale_calls_116.json','npc_scale_consumers_116.txt','npc_actor_clock_scale_116.txt','npc_scale_factors_116.txt',
        'environment_clock_step_116.txt','environment_absolute_clock_refs_116.json','vegetation_weather_tick_116.txt',
        'vegetation_wind_cpu_116.txt','vegetation_wind_timestep_116.txt','vegetation_clock_callers_116.json',
        'water_elapsed_refs_116.json','environment_time_fields_116.json','release_v10_acceptance_117.json']
    for name in v10_evidence:
        path=ROOT/'research'/name
        if not path.is_file():path=ROOT/'verification/v10'/name
        add(path,'verification/v10/'+name)
    rules=ROOT.parents[1]/'AGENTS.md'
    if rules.is_file():add(rules,'PROJECT_RULES.md')
    elif (ROOT/'PROJECT_RULES.md').is_file():add(ROOT/'PROJECT_RULES.md')
    for name in files:
        if name.startswith('/') or '..' in Path(name).parts or name.endswith(('.paz','.pap','.exe','.bin')):
            raise ValueError(f'Forbidden archive member: {name}')
    for name in ['src/sequence_npc_scale_thunk.S','tests/npc_scale_canary.S','tests/environment_clock_fixture.S']:
        if name not in files:raise ValueError(f'Missing assembly source: {name}')
    manifest=json.loads((out/'BUILD.json').read_text(encoding='utf-8-sig'))
    if manifest.get('version')!=version or manifest.get('portable_load_tests')!='passed':raise ValueError('Unverified release build')
    source_manifest={'version':version,'files':{name:{'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()} for name,data in sorted(files.items())}}
    files['SOURCE_MANIFEST.json']=(json.dumps(source_manifest,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
    dest=ROOT/'dist';dest.mkdir(exist_ok=True)
    target=dest/f'CrimsonMeditation-{version}-Source.zip'
    prefix=f'CrimsonMeditation-{version}-Source/'
    with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,data in sorted(files.items()):
            info=zipfile.ZipInfo(prefix+name,(2026,9,9,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,data)
    with zipfile.ZipFile(target) as z:
        if z.testzip() is not None:raise ValueError('Source ZIP CRC failure')
        for name,data in files.items():
            if z.read(prefix+name)!=data:raise ValueError(f'Source ZIP mismatch: {name}')
    digest=hashlib.sha256(target.read_bytes()).hexdigest()
    target.with_suffix('.zip.sha256').write_text(f'{digest}  {target.name}\n',encoding='ascii')
    print(json.dumps({'path':str(target),'files':len(files),'bytes':target.stat().st_size,'sha256':digest}))
    return target

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version',required=True)
    parser.add_argument('--build',type=Path,required=True)
    args=parser.parse_args();package(args.version,args.build)
