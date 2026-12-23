"""Read-only 2976 target event snapshot using only verified game image state."""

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

GAME_SHA = '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
GLOBAL_RVA = 0x6d691e8
STATE_OFFSET = 0xa8
RECORD_LENGTH = 0x3d


def plausible(address):
    return 0x0000010000000000 <= address < 0x0000800000000000


def main():
    report = {'read_only': True, 'status': 'unavailable',
              'sampled_at_utc': datetime.now(timezone.utc).isoformat(),
              'game_exe_sha256': GAME_SHA,
              'source': 'game image and game heap only; no old ASI read'}
    game = find_game()
    if game is None:
        report['reason'] = 'game not running'
    else:
        pid, game_base, image_size, game_path = game
        report['pid'] = pid
        if hashlib.sha256(Path(game_path).read_bytes()).hexdigest() != GAME_SHA:
            report['reason'] = 'game build changed'
        elif GLOBAL_RVA + 8 >= image_size:
            report['reason'] = 'global outside game image'
        else:
            reader = Reader(pid, game_base, image_size)
            try:
                global_address = game_base + GLOBAL_RVA
                root = reader.ptr(global_address)
                report['global_rva'] = hex(GLOBAL_RVA)
                report['root_pointer_plausible'] = plausible(root)
                if plausible(root):
                    record_pointer = reader.ptr(root + STATE_OFFSET)
                    report['record_pointer_plausible'] = plausible(record_pointer)
                    if plausible(record_pointer):
                        first = reader.read(record_pointer, RECORD_LENGTH)
                        second = reader.read(record_pointer, RECORD_LENGTH)
                        stable = (root == reader.ptr(global_address) and
                                  record_pointer == reader.ptr(root + STATE_OFFSET) and
                                  first == second)
                        report['stable'] = stable
                        if stable:
                            event_type = first[8]
                            position = struct.unpack_from('<fff', first, 0x20)
                            report['event_type_byte'] = event_type
                            report['position_xyz'] = position
                            report['position_finite'] = all(map(math.isfinite, position))
                            report['raw_record_hex'] = first.hex()
                            report['status'] = 'observed'
                        else:
                            report['reason'] = 'target state changed during sample'
                    else:
                        report['reason'] = 'record pointer outside bounded probe'
                else:
                    report['reason'] = 'root pointer outside bounded probe'
                report['bytes_read'] = reader.bytes_read
            except (OSError, ValueError) as error:
                report['reason'] = str(error)
            finally:
                reader.close()
    out = MOD / 'research/standalone-2976/NATIVE-TARGET-LIVE.json'
    out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: report.get(key) for key in (
        'status', 'pid', 'global_rva', 'stable', 'event_type_byte',
        'position_xyz', 'position_finite', 'reason') if key in report}))


if __name__ == '__main__':
    main()
