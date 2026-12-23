"""Bounded read-only capture; never changes the game or existing evidence."""
from pathlib import Path
import time, json, hashlib
from sample_models_2976 import Reader, find_game, sample, EXPECTED, MOD

pid, base, size, path = find_game()
assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == EXPECTED
frames = []
start = time.perf_counter()
r = Reader(pid, base, size)
try:
    while time.perf_counter() - start < 40:
        r.bytes_read = 0
        frame = {'elapsed_ms': round((time.perf_counter() - start) * 1000, 3)}
        try:
            frame['models'] = sample(r, base)
        except (OSError, ValueError, UnicodeError) as exc:
            frame['error'] = str(exc)
        frames.append(frame)
        time.sleep(.004)
finally:
    r.close()
out = MOD / f'research/update-2976/LOWER-FLASH-{pid}-{time.time_ns()}.json'
out.write_text(json.dumps({'pid': pid, 'access': 'PROCESS_VM_READ only',
                           'frames': frames}, ensure_ascii=False, indent=2), encoding='utf-8')
variants = {}
for frame in frames:
    for model in frame.get('models', []):
        key = (model['name'], model['socket'], model['pivot'], model['alpha'], model['enabled'])
        variants[key] = variants.get(key, 0) + 1
print(out)
print('frames', len(frames), 'errors', sum('error' in f for f in frames))
for key, count in variants.items():
    print(count, key)
