"""Compare all 2976 cat source code guards to the current game binary."""
from pathlib import Path
import json
import re

import pefile

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'mods/猫猫/src/game-2976/runtime.cpp'
GAME = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
OUT = ROOT / 'mods/猫猫/research/update-2976/GUARDS.json'


def main():
    pe = pefile.PE(str(GAME), fast_load=True)
    pattern = r'code\(0x([0-9a-f]+),\s*"([0-9a-f]+)"\)'
    guards = []
    for address, expected in re.findall(pattern, SOURCE.read_text(encoding='utf-8')):
        rva = int(address, 16)
        actual = pe.get_data(rva, len(expected) // 2).hex()
        guards.append({'rva': hex(rva), 'expected': expected, 'actual': actual,
                       'match': actual == expected})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({'game_build': '1.0.0.2976', 'guards': guards}, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'total': len(guards), 'failed': [g for g in guards if not g['match']]}))
    if not guards or any(not g['match'] for g in guards):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
