"""Check generated meditation code guards against the pinned original EXE."""

from pathlib import Path
import hashlib
import json
import re

import pefile


ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'mods/冥想功能/src/game-2976'
OUT = ROOT / 'mods/冥想功能/research/update-2976'
GAME = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
GAME_SHA = '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'


def main():
    assert hashlib.sha256(GAME.read_bytes()).hexdigest() == GAME_SHA
    pe = pefile.PE(str(GAME), fast_load=True)
    rows = []
    for path in SRC.iterdir():
        if path.suffix not in ('.cpp', '.hpp', '.inl'):
            continue
        content = path.read_text('utf-8')
        for match in re.finditer(r'code\((0x[0-9a-fA-F]+),\s*"([0-9a-fA-F]{64})"\)', content):
            rva = int(match.group(1), 16)
            actual = pe.get_data(rva, 32).hex()
            rows.append({'file': path.name, 'rva': hex(rva), 'kind': 'code32',
                         'pass': actual == match.group(2).lower()})
    guards = (SRC / 'entity_guards.hpp').read_text('utf-8')
    for match in re.finditer(r'\{(0x[0-9a-fA-F]+),\s*\{([^}]+)\}\}', guards):
        rva = int(match.group(1), 16)
        data = bytes(int(v, 16) for v in re.findall(r'0x([0-9a-fA-F]+)', match.group(2)))
        rows.append({'file': 'entity_guards.hpp', 'rva': hex(rva), 'kind': 'entity16',
                     'pass': len(data) == 16 and pe.get_data(rva, 16) == data})
    input_code = (SRC / 'native_input_code.hpp').read_text('utf-8')
    for match in re.finditer(r'constexpr std::array<unsigned char,(\d+)> expected\{([^}]+)\};'
                             r'(?:(?!constexpr).)*?base\+(0x[0-9a-fA-F]+)', input_code, re.S):
        rva = int(match.group(3), 16)
        count = int(match.group(1))
        data = bytes(int(v, 16) for v in re.findall(r'0x([0-9a-fA-F]+)', match.group(2)))
        rows.append({'file': 'native_input_code.hpp', 'rva': hex(rva), 'kind': 'input',
                     'length': count, 'pass': len(data) == count and pe.get_data(rva, count) == data})
    speed = (SRC / 'sequence_speed.inl').read_text('utf-8')
    value = re.search(r'const std::uint8_t expected\[\]=\{([^}]+)\};', speed).group(1)
    data = bytes(int(v, 16) for v in re.findall(r'0x([0-9a-fA-F]+)', value))
    rows.append({'file': 'sequence_speed.inl', 'rva': '0x21a1cc0', 'kind': 'setter',
                 'pass': len(data) == 5 and data == pe.get_data(0x21a1cc0, 5)})
    for filename, address_name, prefix_name in [
        ('meditation_npc_speed.hpp', 'getter_rva', 'getter_prefix'),
        ('meditation_environment_speed.hpp', 'points', 'prefixes'),
        ('meditation_weather.hpp', 'tick_rvas', 'prefixes'),
    ]:
        body = (SRC / filename).read_text('utf-8')
        address_declaration = re.search(r'inline constexpr Address ' + address_name + r'(?:\[\])?\s*=\s*(\{[^}]+\}|0x[0-9a-fA-F]+);', body).group(1)
        prefix_declaration = re.search(r'inline constexpr (?:const char\*|char) ' + prefix_name + r'(?:\[\])?\s*=\s*(\{[^}]+\}|"[0-9a-fA-F]{64}");', body, re.S).group(1)
        addresses = [int(v, 16) for v in re.findall(r'0x([0-9a-fA-F]+)', address_declaration)]
        prefixes = [bytes.fromhex(v) for v in re.findall(r'"([0-9a-fA-F]{64})"', prefix_declaration)]
        assert len(addresses) == len(prefixes)
        for address, prefix in zip(addresses, prefixes):
            rows.append({'file': filename, 'rva': hex(address), 'kind': 'prefix32',
                         'pass': prefix == pe.get_data(address, 32)})
    for filename, variable in [('sequence_native_boundary.inl', 'rva'),
                               ('sequence_leaf_filter.inl', 'at')]:
        body = (SRC / filename).read_text('utf-8')
        address = int(re.search(r'constexpr Address ' + variable + r'=(0x[0-9a-fA-F]+)', body).group(1), 16)
        prefix = bytes.fromhex(re.search(r'code\(' + variable + r',"([0-9a-fA-F]{64})"\)', body).group(1))
        rows.append({'file': filename, 'rva': hex(address), 'kind': 'variable-code32',
                     'pass': prefix == pe.get_data(address, 32)})
    report = {'game_sha256': GAME_SHA, 'checks': len(rows), 'failures': [x for x in rows if not x['pass']],
              'scope': 'code/guard bytes; no live initialization or visual claim'}
    (OUT / 'SOURCE-GUARDS.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'checks': len(rows), 'failures': report['failures']}, ensure_ascii=False))
    assert not report['failures']


if __name__ == '__main__':
    main()
