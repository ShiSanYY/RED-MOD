"""Read-only minimap callback-object sample independent of world-map visibility."""

from pathlib import Path
import hashlib
import json
import math
import struct
import sys
from datetime import datetime, timezone

MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
sys.path.insert(0, str(ROOT / 'mods/冥想功能/tools'))
from probe_running_game import Reader, find_game
from probe_live_map_state import EXPECTED_GAME, EXPECTED_ASI, find_loaded_xunlu


def plausible(address):
    return 0x0000010000000000 <= address < 0x0000800000000000


def main():
    report = {'read_only': True, 'status': 'unavailable',
              'sampled_at_utc': datetime.now(timezone.utc).isoformat()}
    game = find_game()
    if game is None:
        report['reason'] = 'game not running'
    else:
        pid, game_base, image_size, game_path = game
        report['pid'] = pid
        if hashlib.sha256(Path(game_path).read_bytes()).hexdigest() != EXPECTED_GAME:
            report['reason'] = 'game build changed'
        else:
            loaded = find_loaded_xunlu(pid)
            if loaded is None:
                report['reason'] = 'old XunLu callback bridge not loaded'
            else:
                asi_base, asi_path = loaded
                if hashlib.sha256(Path(asi_path).read_bytes()).hexdigest() != EXPECTED_ASI:
                    report['reason'] = 'unexpected old XunLu build'
                else:
                    reader = Reader(pid, game_base, image_size)
                    try:
                        callback_at = asi_base + 0x622580
                        mini = reader.ptr(callback_at)
                        report['callback_this'] = hex(mini)
                        if not plausible(mini):
                            raise ValueError('minimap callback has not published an object')
                        report['object_rtti'] = reader.rtti(mini)
                        if report['object_rtti']['type'] != '.?AVUIGamePlayControlRootMiniMap@uiCommonScript@pa@@':
                            raise ValueError('minimap object type changed')
                        raw = reader.read(mini + 0x300, 0x200)
                        raw += reader.read(mini + 0x500, 0x80)
                        if reader.ptr(callback_at) != mini:
                            raise ValueError('minimap callback object changed during read')
                        report['native_fields_hex'] = raw.hex()
                        report['field_floats'] = {
                            hex(offset): (round(value, 8) if math.isfinite(value) else str(value))
                            for offset in (0x328, 0x32c, 0x330, 0x334, 0x338,
                                           0x530, 0x534, 0x53c, 0x540, 0x554)
                            for value in (struct.unpack_from('<f', raw, offset - 0x300)[0],)
                        }
                        report['slot_pointer'] = hex(reader.ptr(game_base + 0x5674f18))
                        report['status'] = 'observed'
                        report['bytes_read'] = reader.bytes_read
                    except (OSError, ValueError, TypeError, KeyError) as error:
                        report['reason'] = str(error)
                    finally:
                        reader.close()
    out = MOD / 'research/standalone-2976/MINIMAP-STATE-SECOND.json'
    out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: report.get(key) for key in (
        'status', 'pid', 'callback_this', 'object_rtti', 'field_floats',
        'slot_pointer', 'reason') if key in report}))


if __name__ == '__main__':
    main()
