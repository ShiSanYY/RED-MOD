"""Isolated offline XunLu 2976 gate trial; never load or deploy the ASI."""

from pathlib import Path
import hashlib
import json
import struct
import sys

import pefile


ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from emulate_gates import Fixture

GAME = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
SHA = '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
OUT = ROOT / 'build/game-2976'
PRIOR = ROOT / 'build/reuse-0.1.1/XunLu.asi'
CHANGES = {
    0x6ab0b06d: 0x6ab28f00,
    0x17479000: 0x173ab000,
    0xda8ff0: 0xda8f60,
    0xe13d80: 0xe13cf0,
    0x566ff90: 0x5670068,
    0x5674520: 0x5674f18,
    0xb3bf20: 0xb3beb0,
}
COUNTS = {0x6ab0b06d: 8, 0x17479000: 11, 0xda8ff0: 3,
          0xe13d80: 1, 0x566ff90: 1, 0x5674520: 1, 0xb3bf20: 1}


def main():
    assert hashlib.sha256(GAME.read_bytes()).hexdigest() == SHA
    raw = PRIOR.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == '2315c6898da9a0d073284d6b23e0366c4ca2171c15cf45d7fb3fe6abab5fa5c8'
    output = bytearray(raw)
    patches = []
    for old, new in CHANGES.items():
        needle = struct.pack('<I', old)
        replacement = struct.pack('<I', new)
        locations = []
        start = 0
        while (at := raw.find(needle, start)) >= 0:
            locations.append(at)
            start = at + 1
        assert len(locations) == COUNTS[old], (hex(old), len(locations))
        for at in locations:
            output[at:at + 4] = replacement
            patches.append({'offset': at, 'old': hex(old), 'new': hex(new)})
    prior_label = b'XunLu 0.1.1'
    current_label = b'XunLu 0.1.2'
    assert len(prior_label) == len(current_label) and raw.count(prior_label) == 1
    at = raw.index(prior_label)
    output[at:at + len(prior_label)] = current_label
    patches.append({'offset': at, 'old_bytes': prior_label.hex(), 'new_bytes': current_label.hex()})
    pe = pefile.PE(data=bytes(output))
    checksum_offset = pe.OPTIONAL_HEADER.get_field_absolute_offset('CheckSum')
    output[checksum_offset:checksum_offset + 4] = struct.pack('<I', pe.generate_checksum())
    OUT.mkdir(parents=True, exist_ok=True)
    candidate = OUT / 'XunLu.asi'
    candidate.write_bytes(output)
    old_ini = (ROOT / 'build/reuse-0.1.1/XunLu.ini').read_bytes()
    assert old_ini.count(prior_label) == 1
    (OUT / 'XunLu.ini').write_bytes(old_ini.replace(prior_label, current_label))

    fixture = Fixture(game=GAME, mod=candidate)
    for rva, value in {0x6243f0: 0, 0x6243f4: 1, 0x6243f8: 0,
                       0x6243fc: 0, 0x624400: 1, 0x624404: 1}.items():
        fixture.write32(rva, value)
    base = fixture.gb
    results = {
        'world': fixture.invoke(0x8d910, fixture.ctx, base + 0xda8f60),
        'minimap': fixture.invoke(0x41770, fixture.ctx, base + 0xe13cf0),
        'menu': fixture.invoke(0x41fe0, base, fixture.g.OPTIONAL_HEADER.SizeOfImage,
                               base + 0xb3beb0),
    }
    report = {'game_sha256': SHA, 'candidate_sha256': hashlib.sha256(output).hexdigest(),
              'status': 'offline trial only; no install package', 'patches': patches,
              'gate_results': results, 'gameplay_verified': False, 'deployed': False}
    (OUT / 'TRIAL.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
