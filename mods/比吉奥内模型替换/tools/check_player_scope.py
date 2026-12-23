"""Build and run the isolated scope test; game process/files are never modified."""
import os, subprocess
from pathlib import Path
from build_resource_mod import ROOT, load, sha, json_bytes

def main():
    project = ROOT.parents[1]
    output = ROOT / 'build/player-only'
    output.mkdir(parents=True, exist_ok=True)
    zig = ROOT.parent / '冥想功能/.venv/Lib/site-packages/ziglang/zig.exe'
    env = dict(os.environ, ZIG_GLOBAL_CACHE_DIR=str(output/'zig-global'),
               ZIG_LOCAL_CACHE_DIR=str(output/'zig-local'))
    exe = output / 'scope_test.exe'
    source = ROOT/'src/player-only'
    with (output/'scope-compile.log').open('w', encoding='utf-8') as log:
        subprocess.run([str(zig), 'c++', '-std=c++23', '-O2', '-UNDEBUG',
            '-Wall', '-Wextra', '-Werror', str(source/'scope_test.cpp'), '-o', str(exe)],
            cwd=project, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    subprocess.run([str(exe)], cwd=output, check=True)
    # Ensure the allowlist covers exactly the known protagonist appearance paths.
    index = load(ROOT/'research/asset-index.json')
    names = ('cd_phm_macduff', 'cd_phw_damian', 'cd_phm_oongka')
    expected = {x['path'] for x in index if x['path'].startswith('character/appearance/')
                and any(n in x['path'] for n in names)}
    header = (source/'scope.hpp').read_text(encoding='utf-8')
    import re
    actual = set(re.findall(r'"(character/appearance/[^"\n]+)"', header))
    assert actual == expected and len(actual) == 6
    report = dict(status='offline_scope_tests_passed_runtime_not_integrated',
        game_files_written=False, source_sha256=sha((source/'scope.hpp').read_bytes()),
        exe_sha256=sha(exe.read_bytes()), assertions_enabled=True, appearance_paths=sorted(actual),
        checks=['three protagonists', 'NPC and unknown rejection', 'exact target and readiness gate',
                'nested NPC scope resets player identity', 'thread isolation', 'exception restoration',
                '2850 asset index exact allowlist'])
    (ROOT/'research/player-only/SCOPE-VALIDATION.json').write_bytes(json_bytes(report))
    print('Scope tests and six-path asset-index check passed; runtime integration remains incomplete')

if __name__ == '__main__': main()
