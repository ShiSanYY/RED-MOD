"""Validate the known ROADSECTOR container, without guessing node fields."""

from pathlib import Path
import hashlib
import json
import struct


BASE = Path(__file__).resolve().parents[1] / 'research/standalone-2976'


def main():
    manifest = json.loads((BASE / 'SAMPLES.json').read_text('utf-8'))
    results = []
    for record in manifest['records']:
        if not record['path'].endswith('.roadsector'):
            continue
        data = (BASE / 'samples' / record['copy']).read_bytes()
        assert hashlib.sha256(data).hexdigest() == record['sha256']
        assert len(data) == record['size']
        version, sector_x, sector_y = struct.unpack_from('<Iii', data)
        assert version == 46
        coordinates = record['copy'].removesuffix('.roadsector').split('_')[-4:]
        assert [sector_x, sector_y] == [int(coordinates[0]), int(coordinates[1])]
        chunks = [struct.unpack_from('<II', data, 12 + 8 * i) for i in range(16)]
        assert chunks[0][0] == 140
        assert all(offset + length == chunks[i + 1][0]
                   for i, (offset, length) in enumerate(chunks[:-1]))
        assert chunks[-1][0] + chunks[-1][1] == len(data)
        first_counts = [struct.unpack_from('<I', data, offset)[0]
                        if length >= 4 else None for offset, length in chunks]
        assert all(count is not None and count <= 16 for count in first_counts)
        known_names = ('bird', 'sidewalk', 'horsesidewalk')
        markers = {name: data.count(struct.pack('<I', len(name)) + name.encode())
                   for name in known_names}
        results.append({'file': record['copy'], 'sha256': record['sha256'],
                        'sector': [sector_x, sector_y], 'chunks': len(chunks),
                        'chunk_group_counts': first_counts, 'name_markers': markers})
    report = {'format_version': 46, 'checks': 'container only; no node or edge decode',
              'sectors': results}
    (BASE / 'SECTOR-CONTAINER-VALIDATION.json').write_text(
        json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'validated': len(results), 'names': [row['name_markers'] for row in results]}))


if __name__ == '__main__':
    main()
