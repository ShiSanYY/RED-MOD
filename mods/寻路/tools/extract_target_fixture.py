"""Fix the stable native 2976 target event bytes for standalone tests."""

from pathlib import Path
import hashlib
import json
import struct

MOD = Path(__file__).resolve().parents[1]
for state, marker in [('ACTIVE', 1), ('CLEARED', 0)]:
    record = json.loads((MOD / f'research/standalone-2976/NATIVE-TARGET-{state}.json').read_text('utf-8'))
    assert record['status'] == 'observed' and record['read_only'] and record['stable']
    assert record['source'] == 'game image and game heap only; no old ASI read'
    assert record['game_exe_sha256'] == '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
    assert record['global_rva'] == '0x6d691e8'
    raw = bytes.fromhex(record['raw_record_hex'])
    assert len(raw) == 0x3d and raw[8] == 21 and raw[0x3c] == marker
    assert struct.unpack_from('<fff', raw, 0x20) == tuple(record['position_xyz'])
    name = 'target-event-2976.bin' if marker else 'target-event-cleared-2976.bin'
    out = MOD / 'build/standalone' / name
    out.write_bytes(raw)
    print(json.dumps({'state': state.lower(), 'size': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}))
