"""Compare stable 2976 target records against the observed clear event."""

from pathlib import Path
import json

MOD = Path(__file__).resolve().parents[1]
BASE = MOD / 'research/standalone-2976'
GAME_LOG = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/XunLu-20260923-133044Z.log')
active = json.loads((BASE / 'NATIVE-TARGET-ACTIVE.json').read_text('utf-8'))
cleared = json.loads((BASE / 'NATIVE-TARGET-CLEARED.json').read_text('utf-8'))
assert active['status'] == 'observed' and active['read_only'] and active['stable']
assert cleared['status'] == 'observed' and cleared['read_only'] and cleared['stable']
assert active['game_exe_sha256'] == cleared['game_exe_sha256']
assert active['sampled_at_utc'] < cleared['sampled_at_utc']
log_lines = GAME_LOG.read_text('utf-8', errors='replace').splitlines()
active_log = next(line for line in log_lines if '[2026-09-23T13:39:43.408Z] [TargetUpdate] type=map_destination; position=(-10802.474, 0.000, 730.576)' in line)
cleared_log = next(line for line in log_lines if '[2026-09-23T15:58:32.548Z] [TargetUpdate] map_destination_cleared;' in line)
report = {'game_exe_sha256': active['game_exe_sha256'],
          'active_sample_utc': active['sampled_at_utc'],
          'cleared_sample_utc': cleared['sampled_at_utc'],
          'cleared_status': cleared['status'],
          'active_event_type': active['event_type_byte'],
          'active_position': active['position_xyz'],
          'cleared_event_type': cleared.get('event_type_byte'),
          'cleared_position': cleared.get('position_xyz'),
          'active_log': active_log,
          'cleared_log': cleared_log,
          'semantic_status': 'active-to-cleared transition confirmed by game log and user action; build 2976 only'}
if cleared['status'] == 'observed' and cleared.get('stable'):
    before = bytes.fromhex(active['raw_record_hex'])
    after = bytes.fromhex(cleared['raw_record_hex'])
    assert len(before) == len(after) == 0x3d
    assert before[8] == after[8] == 21
    assert before[0x3c] == 1 and after[0x3c] == 0
    assert active['position_xyz'] == [-10802.4736328125, 0.0, 730.5757446289062]
    assert cleared['position_xyz'] == [0.0, 0.0, 0.0]
    report['changed_bytes'] = [{'offset': hex(i), 'before': before[i], 'after': after[i]}
                               for i in range(len(before)) if before[i] != after[i]]
else:
    report['cleared_reason'] = cleared.get('reason')
out = BASE / 'TARGET-STATE-DIFF.json'
out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'cleared_status': report['cleared_status'],
                  'changed_offsets': [row['offset'] for row in report.get('changed_bytes', [])],
                  'cleared_reason': report.get('cleared_reason')}))
