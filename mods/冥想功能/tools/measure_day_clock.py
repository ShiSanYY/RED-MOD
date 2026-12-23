"""Read-only bounded game day-clock measurement; never invokes game functions."""
import json
import ctypes
import struct
import time
from datetime import datetime, timezone
from probe_playback_clock import open_session
from probe_running_game import ROOT, Reader


def internal_ms(raw):
    day, hour, minute, second, ms = struct.unpack_from('<5I', raw)
    if not (hour < 24 and minute < 60 and second < 60 and ms < 1000):
        raise ValueError('Invalid clock fields')
    tod = ((hour * 60 + minute) * 60 + second) * 1000 + ms
    adjusted = tod - 5400000 if 10800000 <= tod < 75600000 else (tod if tod < 10800000 else tod + 64800000) // 2
    return day * 75600000 + adjusted


def display_ms(value):
    day, rem = divmod(value, 75600000)
    tod = rem * 2 if rem < 5400000 else rem + 5400000 if rem < 70200000 else rem * 2 - 64800000
    return day * 86400000 + tod


def main():
    game, anchor = open_session()
    rows = []
    path = ROOT / 'research/runtime_observations' / ('day_clock_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
    start = time.perf_counter()
    for index in range(21):
        reader = Reader(*game[:3])
        try:
            base = game[1]
            world = reader.ptr(base + anchor)
            manager = reader.ptr(world + 0x30)
            user = reader.ptr(manager + 0x58)
            actor = reader.ptr(user + 0xd8)
            component = reader.ptr(reader.ptr(actor + 0x68) + 0x1a0)
            if reader.rtti(component)['type'] != '.?AVClientTransformSyncActorComponent@pa@@':
                raise ValueError('Unexpected component')
            region = reader.ptr(reader.ptr(world + 0xc8))
            if reader.rtti(region)['type'] != '.?AVClientField@pa@@' or reader.read(region + 0x17c, 1) != b'\0':
                raise ValueError('Unsupported or frozen region')
            key = int.from_bytes(reader.read(region + 0x2b2, 2), 'little')
            override_flag = 0
            if key != 65535:
                registry = reader.ptr(base + 0x6c2e620)
                count = int.from_bytes(reader.read(registry + 8, 4), 'little')
                if key >= count:
                    raise ValueError('Region key outside cached registry')
                entry = reader.ptr(reader.ptr(registry + 0x58) + key * 8)
                override_flag = reader.read(entry + 0x69, 1)[0]
                if override_flag:
                    raise ValueError('Region overrides global clock')
            if ctypes.windll.user32.GetAsyncKeyState(32) & 0x8000:
                raise ValueError('Space acceleration held; cannot measure baseline')
            raw = reader.read(base + 0x6931d48, 32)
            tick_raw = reader.read(base + 0x6b4ee00, 16)
            offset = struct.unpack('<q', reader.read(base + 0x6c29a08, 8))[0]
            elapsed_us, origin_ms = struct.unpack('<QQ', tick_raw)
            if not origin_ms:
                raise ValueError('Clock uses unsupported fallback')
            now_ms = elapsed_us // 1000 + origin_ms + offset
            stamp = struct.unpack_from('<Q', raw, 24)[0]
            rate = struct.unpack_from('<H', raw, 22)[0]
            if now_ms < stamp or now_ms - stamp > 86400000 or not 0 < rate <= 100:
                raise ValueError('Invalid extrapolation')
            current = internal_ms(raw) + (now_ms - stamp) * rate
            rows.append({'real_seconds': time.perf_counter() - start, 'clock_raw': raw.hex(),
                         'tick_raw': tick_raw.hex(), 'offset': offset, 'now_ms': now_ms,
                         'rate': rate, 'internal_ms': current, 'display_ms': display_ms(current),
                         'region_key': key, 'region_override': override_flag,
                         'actor_flags_c0': reader.read(actor + 0xc0, 3).hex(),
                         'component_clock': reader.read(component + 0x438, 32).hex()})
        finally:
            reader.close()
        if index < 20:
            time.sleep(max(0, start + index + 1 - time.perf_counter()))
    elapsed = rows[-1]['real_seconds'] - rows[0]['real_seconds']
    rate = (rows[-1]['internal_ms'] - rows[0]['internal_ms']) / elapsed / 1000
    report = {'pid': game[0], 'read_only': True, 'elapsed': elapsed,
              'internal_seconds_per_real_second': rate,
              'visible_seconds_per_real_second': (rows[-1]['display_ms'] - rows[0]['display_ms']) / elapsed / 1000,
              'rows': rows}
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(path), **{k:v for k,v in report.items() if k != 'rows'},
                      'first': rows[0], 'last': rows[-1]}, indent=2))


if __name__ == '__main__':
    main()
