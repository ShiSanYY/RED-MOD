"""Read-only static leads for the inherited XunLu native map callbacks."""

from pathlib import Path
import hashlib
import json
import struct

import pefile


ROOT = Path(__file__).resolve().parents[2]
MOD = ROOT / 'mods/寻路'
GAME = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
SHA = '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'


def main():
    assert hashlib.sha256(GAME.read_bytes()).hexdigest() == SHA
    pe = pefile.PE(str(GAME), fast_load=True)
    previous = json.loads((MOD / 'research/compat-2949/live-before.json').read_text('utf-8'))['slots']
    rows = []
    for slot in previous:
        sample = bytes.fromhex(slot['entry_bytes'])
        old_target = int(slot['expected'], 16) - pe.OPTIONAL_HEADER.ImageBase
        old_slot = int(slot['rva'], 16)
        candidates = []
        for prefix_size in (len(sample), 32, 16):
            matches = []
            for sec in pe.sections:
                if not sec.Characteristics & 0x20000000:
                    continue
                data = sec.get_data()
                start = 0
                while (at := data.find(sample[:prefix_size], start)) >= 0:
                    matches.append(sec.VirtualAddress + at)
                    start = at + 1
                    if len(matches) > 20:
                        break
            if matches:
                candidates = matches
                break
        slots = []
        if len(candidates) == 1:
            needle = struct.pack('<Q', pe.OPTIONAL_HEADER.ImageBase + candidates[0])
            for sec in pe.sections:
                if sec.Characteristics & 0x20000000:
                    continue
                data = sec.get_data()
                start = 0
                while (at := data.find(needle, start)) >= 0:
                    slots.append(sec.VirtualAddress + at)
                    start = at + 1
        rows.append({'old_slot': hex(old_slot), 'old_callback': hex(old_target),
                     'same_address_entry_bytes': pe.get_data(old_target, len(sample)).hex(),
                     'callback_candidates': list(map(hex, candidates)),
                     'pointer_slot_candidates': list(map(hex, slots)),
                     'old_slot_pointer': pe.get_data(old_slot, 8).hex()})
    report = {'game_sha256': SHA, 'rows': rows, 'scope': 'entry bytes and absolute pointer references only; UI semantics pending'}
    out = MOD / 'research/update-2976'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'MAP-LEADS.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(rows, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
