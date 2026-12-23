"""Read-only inspection of a 2976 game target-event contract exposed by old ASI state."""

from pathlib import Path
import hashlib
import json
import struct
import sys
from datetime import datetime, timezone

MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
sys.path.insert(0, str(ROOT / 'mods/冥想功能/tools'))
from probe_running_game import Reader, find_game
from probe_live_map_state import find_loaded_xunlu, EXPECTED_ASI, EXPECTED_GAME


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
            old = find_loaded_xunlu(pid)
            if old is None:
                report['reason'] = 'old read-only bridge unavailable'
            else:
                asi_base, asi_path = old
                if hashlib.sha256(Path(asi_path).read_bytes()).hexdigest() != EXPECTED_ASI:
                    report['reason'] = 'unexpected old ASI build'
                else:
                    reader = Reader(pid, game_base, image_size)
                    try:
                        game_state_pointer = reader.ptr(asi_base + 0x6241f0)
                        displacement = struct.unpack(
                            '<I', reader.read(asi_base + 0x6241ec, 4))[0]
                        report['old_bridge_game_pointer'] = hex(game_state_pointer)
                        report['old_bridge_offset'] = hex(displacement)
                        report['pointer_in_game_image'] = (
                            game_base <= game_state_pointer < game_base + image_size)
                        if 0x10000 <= game_state_pointer < 0x0000800000000000 and displacement < 0x10000:
                            try:
                                report['base_qword_hex'] = reader.read(
                                    game_state_pointer, 8).hex()
                                report['offset_qword_hex'] = reader.read(
                                    game_state_pointer + displacement, 8).hex()
                                report['status'] = 'observed'
                            except (OSError, ValueError) as error:
                                report['reason'] = str(error)
                        else:
                            report['reason'] = 'pointer or offset outside bounded probe'
                        report['bytes_read'] = reader.bytes_read
                    finally:
                        reader.close()
    out = MOD / 'research/standalone-2976/TARGET-CONTRACT-LIVE.json'
    out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
