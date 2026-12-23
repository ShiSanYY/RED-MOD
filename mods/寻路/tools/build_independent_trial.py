"""Build the 2976 test ASI with its road graph embedded in the DLL."""

from pathlib import Path
import hashlib
import os
import subprocess

MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
BUILD = MOD / 'build/standalone'
ROADS = BUILD / 'roads-2976.bin'
HEADER = BUILD / 'embedded_roads.hpp'
OUT = BUILD / 'XunLu-independent-0.2.2.asi'
GAME = Path(r'E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe')
ZIG = ROOT / 'mods/冥想功能/.venv/Lib/site-packages/ziglang/zig.exe'

assert hashlib.sha256(GAME.read_bytes()).hexdigest() == '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
data = ROADS.read_bytes()
assert hashlib.sha256(data).hexdigest() == '16de1f0d0051f18fee381e7196ae44a9c63dd47281faf65a05ebdec2a0e048f5'
with HEADER.open('w', encoding='ascii', newline='\n') as output:
    output.write('#pragma once\nnamespace xunlu {\ninline constexpr unsigned char embedded_roads[] = {\n')
    for offset in range(0, len(data), 24):
        output.write('    ' + ','.join(f'0x{byte:02x}' for byte in data[offset:offset + 24]) + ',\n')
    output.write('};\n}\n')

env = os.environ.copy()
env['ZIG_GLOBAL_CACHE_DIR'] = str(BUILD / 'zig-cache')
command = [str(ZIG), 'c++', '-O2', '-std=c++17', '-Wall', '-Wextra', '-Werror',
           '-I', str(BUILD), '-shared',
           str(MOD / 'src/standalone/runtime_world.cpp'),
           '-lbcrypt', '-luser32', '-lgdi32', '-o', str(OUT)]
result = subprocess.run(command, cwd=BUILD, env=env, capture_output=True, text=True)
(BUILD / 'compile-independent.log').write_text(result.stdout + result.stderr, encoding='utf-8')
if result.returncode:
    raise SystemExit(f'ASI build failed; see {BUILD / "compile-independent.log"}')
print(f'{OUT} {hashlib.sha256(OUT.read_bytes()).hexdigest()}')
