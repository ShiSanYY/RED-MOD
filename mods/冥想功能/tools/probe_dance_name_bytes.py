"""Bounded read-only check of bytes after the cached dance name terminator."""
import json
from datetime import datetime, timezone
from probe_playback_clock import open_session
from probe_dance_request_definition import observe
from probe_running_game import Reader, ROOT

game, _ = open_session()
cached = observe(game, 0xf425300000000)
if not cached['links_stable']:
    raise ValueError('Definition cache changed')
entry = int(cached['selected'], 16)
reader = Reader(*game[:3])
try:
    wrapper = reader.ptr(entry + 8)
    chars = reader.ptr(wrapper)
    raw = reader.read(chars, 48)
    expected = b'cd_seq_skill_learned_sword_04'
    if raw.split(b'\0', 1)[0] != expected:
        raise ValueError('Not the selected dance name')
    report = {'pid': game[0], 'entry': hex(entry), 'wrapper': hex(wrapper), 'chars': hex(chars),
              'name_bytes_48': raw.hex(), 'name_equal_through_terminator': True,
              'all_48_bytes_equal_zero_padded_request': raw == expected.ljust(48, b'\0'),
              'links_stable': reader.ptr(entry+8) == wrapper and reader.ptr(wrapper) == chars
                              and reader.read(chars, 48) == raw,
              'read_only': True, 'scope': 'Cached name example; not a snapshot of the earlier cleanup callback.'}
finally:
    reader.close()
path = ROOT / 'research/runtime_observations' / ('dance_name_bytes_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
path.write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps({'report': str(path), **report}, indent=2))
