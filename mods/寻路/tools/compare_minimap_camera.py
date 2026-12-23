"""Compare two read-only minimap observations; do not infer camera angle."""

from pathlib import Path
import json
import math

MOD = Path(__file__).resolve().parents[1]
BASE = MOD / 'research/standalone-2976'
before = json.loads((BASE / 'MINIMAP-CAMERA-BEFORE.json').read_text('utf-8'))
after = json.loads((BASE / 'MINIMAP-CAMERA-AFTER.json').read_text('utf-8'))
assert before['status'] == after['status'] == 'observed'
assert before['pid'] == after['pid'] and before['callback_this'] == after['callback_this']
a, b = before['field_floats'], after['field_floats']
distance = math.hypot(b['0x330'] - a['0x330'], b['0x338'] - a['0x338'])
report = {
    'pid': before['pid'],
    'before_utc': before['sampled_at_utc'],
    'after_utc': after['sampled_at_utc'],
    'same_native_minimap_object': True,
    'world_position_displacement_m': distance,
    'angle_field_before_degrees': a['0x530'],
    'angle_field_after_degrees': b['0x530'],
    'angle_field_change_degrees': b['0x530'] - a['0x530'],
    'pixels_per_world_unit_before': a['0x53c'],
    'pixels_per_world_unit_after': b['0x53c'],
    'interpretation': 'Character position changed, so this pair does not isolate camera-only rotation.'
}
out = BASE / 'MINIMAP-CAMERA-COMPARISON.json'
out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'displacement_m': round(distance, 3),
                  'angle_change_degrees': round(report['angle_field_change_degrees'], 3),
                  'pixels_per_world_unit_stable': a['0x53c'] == b['0x53c']}))
