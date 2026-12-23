"""Read-only native map-object bytes for a controlled open/close comparison."""

from pathlib import Path
import hashlib
import json
import sys
from datetime import datetime, timezone

MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
sys.path.insert(0, str(ROOT / 'mods/冥想功能/tools'))
from probe_running_game import Reader, find_game
from probe_live_map_state import EXPECTED_GAME, EXPECTED_ASI, find_loaded_xunlu


def plausible(address):
    return 0x0000010000000000 <= address < 0x0000800000000000


def blocks(reader, address, size):
    return b''.join(reader.read(address + offset, min(512, size - offset))
                    for offset in range(0, size, 512))


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ('open', 'closed'):
        raise SystemExit('expected open or closed')
    label = sys.argv[1]
    report = {'read_only': True, 'status': 'unavailable', 'label': label,
              'sampled_at_utc': datetime.now(timezone.utc).isoformat(),
              'game_exe_sha256': EXPECTED_GAME}
    game = find_game()
    if not game:
        report['reason'] = 'game not running'
    else:
        pid, game_base, image_size, game_path = game
        report['pid'] = pid
        if hashlib.sha256(Path(game_path).read_bytes()).hexdigest() != EXPECTED_GAME:
            report['reason'] = 'game build changed'
        else:
            loaded = find_loaded_xunlu(pid)
            if not loaded:
                report['reason'] = 'old callback research bridge unavailable'
            else:
                asi_base, asi_path = loaded
                if hashlib.sha256(Path(asi_path).read_bytes()).hexdigest() != EXPECTED_ASI:
                    report['reason'] = 'old callback bridge build changed'
                else:
                    reader = Reader(pid, game_base, image_size)
                    try:
                        for name, offset, size, expected_type in (
                                ('world', 0x622520, 0xb00,
                                 '.?AVUIGamePlayControlRootWorldMap@uiCommonScript@pa@@'),
                                ('mini', 0x622580, 0x600,
                                 '.?AVUIGamePlayControlRootMiniMap@uiCommonScript@pa@@')):
                            source = asi_base + offset
                            native = reader.ptr(source)
                            report[f'{name}_pointer'] = hex(native)
                            if not plausible(native):
                                continue
                            rtti = reader.rtti(native)
                            assert rtti['type'] == expected_type
                            raw = blocks(reader, native, size)
                            if reader.ptr(source) != native:
                                raise ValueError(f'{name} object changed during read')
                            report[f'{name}_rtti'] = rtti
                            report[f'{name}_native_hex'] = raw.hex()
                            report[f'{name}_bridge_hex'] = reader.read(
                                source, 80 if name == 'world' else 0x128).hex()
                        report['status'] = 'observed'
                        report['bytes_read'] = reader.bytes_read
                    except (OSError, ValueError, AssertionError) as error:
                        report['reason'] = str(error)
                    finally:
                        reader.close()
    out = MOD / 'research/standalone-2976' / f'MAP-VISIBILITY-{label.upper()}.json'
    out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: report.get(key) for key in (
        'status', 'label', 'pid', 'world_pointer', 'mini_pointer',
        'bytes_read', 'reason') if key in report}))


if __name__ == '__main__':
    main()
