"""Discover counted PAAC string tables without assuming a particular input key.

This validates string framing only, not state records or condition semantics.
"""
import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def string_at(data, offset):
    if offset >= len(data):
        return None
    size = data[offset]
    end = offset + 1 + size
    if size < 2 or end > len(data):
        return None
    raw = data[offset + 1:end]
    if raw[-1] != 0 or not all(32 <= c < 127 for c in raw[:-1]):
        return None
    return {'offset': offset, 'end': end, 'text': raw[:-1].decode('ascii')}


def discover(data):
    candidates = []
    for pos in range(0, len(data) - 4):
        count = struct.unpack_from('<H', data, pos)[0]
        if not 2 <= count <= 4096:
            continue
        off, entries = pos + 2, []
        for index in range(count):
            item = string_at(data, off)
            if item is None:
                break
            entries.append({'index': index, **item})
            off = item['end']
        if len(entries) == count:
            candidates.append({'offset': pos, 'end': off, 'count': count, 'entries': entries})
    # Exclude apparent tables embedded in another valid table's string bytes.
    return [t for t in candidates if not any(o['offset'] < t['offset'] < o['end'] for o in candidates)]


def main():
    results = []
    for source in sorted((ROOT / 'research/extracted').rglob('*.paac')):
        data = source.read_bytes()
        tables = discover(data)
        results.append({'file': str(source.relative_to(ROOT)), 'sha256': hashlib.sha256(data).hexdigest(),
                        'tables': tables, 'scope': 'String framing only; no verified state/condition decoding'})
        print(source.name, [(hex(t['offset']), t['count']) for t in tables])
    (ROOT / 'research/string_tables.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
