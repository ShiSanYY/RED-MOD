"""Create an isolated 2976 meditation source candidate from reviewed native leads."""

from pathlib import Path
import hashlib
import json
import re
import shutil

import pefile


ROOT = Path(__file__).resolve().parents[2]
MOD = ROOT / 'mods/冥想功能'
SRC = MOD / 'src/game-2949'
DST = MOD / 'src/game-2976'
OUT = MOD / 'research/update-2976'
GAME = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
GAME_SHA = '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'

EXTRA = {
    0x101ef9f0: 0x1037b9e0, 0x1f5bb50: 0x1f5bb80,
    0x1f6b6b0: 0x1f6b6e0, 0x21a1c70: 0x21a1cc0,
    0x26ad450: 0x26ad4c0, 0x26d4ef0: 0x26d4f60,
    0x2774ab0: 0x2774b20, 0x278f1f0: 0x278f260,
    0x27a4810: 0x27a4880, 0x27a5c50: 0x27a5cc0,
    0x28f2c00: 0x28f2c70, 0x28fb840: 0x28fb8b0,
    0x2d99780: 0x2d997f0, 0x2d99880: 0x2d998f0,
    0x3a0cf0: 0x3a0cf0, 0x5b62658: 0x5b628c8,
    0x5b62678: 0x5b628e8, 0x6d6e410: 0x6d6e440,
    0x8f8fab8: 0x8f688d6, 0x8f8fad1: 0x8f688ef,
}


def main():
    if hashlib.sha256(GAME.read_bytes()).hexdigest() != GAME_SHA:
        raise ValueError('Unexpected game binary')
    flow = json.loads((ROOT / 'research/update-2976/FLOW-CANDIDATES.json').read_text('utf-8'))
    coverage = flow['source_coverage']['冥想功能']
    mapping = {}
    for literal in coverage['unique_mapped']:
        old = int(literal, 16)
        if old < 0x100000:
            continue  # value and pointer validity thresholds are not RVAs
        candidates = flow['mappings'][literal]['candidates']
        if len(candidates) != 1:
            raise ValueError(literal)
        mapping[old] = int(next(iter(candidates)), 16)
    mapping.update(EXTRA)
    missing = [x for x in coverage['unmapped'] if int(x, 16) > 0x100000
               and int(x, 16) not in mapping and x not in ('0x150b14d0', '0x16b0e000', '0x3e44328')]
    if missing:
        raise ValueError('Unresolved source literals ' + repr(missing))
    pe = pefile.PE(str(GAME), fast_load=True)
    def target(old):
        if old not in mapping:
            raise ValueError('Missing reviewed RVA ' + hex(old))
        return mapping[old]

    def numbers(text):
        return re.sub(r'\b0x[0-9a-fA-F]{5,8}\b',
                      lambda m: hex(mapping.get(int(m.group(), 16), int(m.group(), 16))), text)

    def guard(match):
        old = int(match.group(1), 16)
        existing = match.group(2)
        if len(existing) != 64:
            raise ValueError('Non-32-byte code guard at ' + hex(old))
        new = pe.get_data(target(old), 32).hex()
        return 'code(' + hex(target(old)) + ',"' + new + '")'

    def entity(match):
        old = int(match.group(1), 16)
        values = bytes(int(v, 16) for v in re.findall(r'0x([0-9a-fA-F]+)', match.group(2)))
        if len(values) != 16:
            raise ValueError('Invalid entity guard length')
        new = pe.get_data(target(old), 16)
        return '{' + hex(target(old)) + ', {' + ','.join(hex(v) for v in new) + '}}'

    def array(match):
        length = int(match.group(1))
        old = int(match.group(3), 16)
        values = ','.join(hex(v) for v in pe.get_data(target(old), length))
        return match.group(0).replace(match.group(2), values, 1).replace(hex(old), hex(target(old)))

    def refresh_prefixes(body, address_name, prefix_name):
        addresses = re.search(r'inline constexpr Address ' + address_name + r'\[\]=\{([^}]+)\};', body, re.S)
        prefixes = re.search(r'inline constexpr const char\* ' + prefix_name + r'\[\]=\{([^}]+)\};', body, re.S)
        if not addresses or not prefixes:
            raise ValueError('Missing native prefix array ' + address_name)
        rvas = [int(x, 16) for x in re.findall(r'0x([0-9a-fA-F]+)', addresses.group(1))]
        old = re.findall(r'"[0-9a-fA-F]{64}"', prefixes.group(1))
        if len(rvas) != len(old):
            raise ValueError('Native prefix count mismatch ' + address_name)
        fresh = iter('"' + pe.get_data(rva, 32).hex() + '"' for rva in rvas)
        replacement = re.sub(r'"[0-9a-fA-F]{64}"', lambda _: next(fresh), prefixes.group(1))
        return body[:prefixes.start(1)] + replacement + body[prefixes.end(1):]

    DST.mkdir(parents=True, exist_ok=True)
    rows = []
    for source in SRC.iterdir():
        if not source.is_file():
            continue
        dest = DST / source.name
        if source.suffix not in ('.cpp', '.hpp', '.h', '.inl', '.S'):
            shutil.copyfile(source, dest)
            continue
        original = source.read_text('utf-8')
        changed = original
        if source.name == 'entity_guards.hpp':
            changed = re.sub(r'\{(0x[0-9a-fA-F]+),\s*\{([^}]+)\}\}', entity, changed)
        else:
            changed = re.sub(r'code\((0x[0-9a-fA-F]+),\s*"([0-9a-fA-F]{64})"\)', guard, changed)
            if source.name == 'native_input_code.hpp':
                changed = re.sub(r'constexpr std::array<unsigned char,(\d+)> expected\{([^}]+)\};'
                                 r'(?:(?!constexpr).)*?base\+(0x[0-9a-fA-F]+)', array, changed, flags=re.S)
            changed = numbers(changed)
        if source.name == 'sequence_speed.inl':
            old = 0x21a1c70
            fresh = ','.join(hex(v) for v in pe.get_data(target(old), 5))
            changed = re.sub(r'const std::uint8_t expected\[\]=\{[^}]+\};',
                             'const std::uint8_t expected[]={' + fresh + '};', changed)
        if source.name == 'meditation_environment_speed.hpp':
            changed = refresh_prefixes(changed, 'points', 'prefixes')
        if source.name == 'meditation_weather.hpp':
            changed = refresh_prefixes(changed, 'tick_rvas', 'prefixes')
        if source.name == 'sequence_leaf_filter.inl':
            rva = target(0x4c448a)
            changed, count = re.subn(r'code\(at,"[0-9a-fA-F]{64}"\)',
                                     'code(at,"' + pe.get_data(rva, 32).hex() + '")', changed)
            if count != 1:
                raise ValueError('Missing leaf filter guard')
        if source.name == 'observer_host.hpp':
            digest = ','.join('0x' + GAME_SHA[i:i + 2] for i in range(0, 64, 2))
            changed = re.sub(r'constexpr UCHAR expected\[\]=\{[^}]+\}',
                             'constexpr UCHAR expected[]={' + digest + '}', changed)
        dest.write_text(changed, encoding='utf-8')
        rows.append({'file': source.name, 'before': hashlib.sha256(original.encode()).hexdigest(),
                     'after': hashlib.sha256(changed.encode()).hexdigest()})
    # Native consumer 0x4a2025 and time lookup 0x95a944f both move from
    # the old 8-row registry at 0x6d6e410 to the current 8-row 0x6d6e440.
    record = {'game_sha256': GAME_SHA, 'source_rva_count': len(mapping),
              'calendar_registry': {'2944': '0x6d6e410', '2976': '0x6d6e440',
                                    'evidence': 'CALENDAR-NATIVE-REFS.json, CALENDAR-REGISTRY-LEADS.json'},
              'files': rows, 'gameplay_verified': False, 'deployed': False}
    (OUT / 'PREPARED.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('prepared', len(rows), 'meditation source files;', len(mapping), 'reviewed RVAs')


if __name__ == '__main__':
    main()
