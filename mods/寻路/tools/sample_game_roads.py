"""Copy only selected native road records into the Mod research directory."""

from pathlib import Path
import hashlib
import json
import sys


MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
sys.path.insert(0, str(ROOT / 'mods/冥想功能/research/third_party/crimson-desert-unpacker/python'))
from paz_crypto import decrypt, lz4_decompress


TARGETS = (
    'gamedata/road/rootlevel/navigraph/navigraph.road',
    'gamedata/road/rootlevel/roadlevel/roadlevel.road',
    'gamedata/road/rootlevel/main/fielddefault.road',
    'gamedata/road/rootlevel/roadlevel/roadlevel_-004_-004_-001_-001.roadsector',
    'gamedata/road/rootlevel/roadlevel/roadlevel_-160_-072_-157_-069.roadsector',
    'gamedata/road/rootlevel/roadlevel/roadlevel_0000_0000_0003_0003.roadsector',
    'gamedata/road/rootlevel/roadlevel/roadlevel_-080_-040_-077_-037.roadsector',
    'gamedata/road/rootlevel/roadlevel/roadlevel_-112_0004_-109_0007.roadsector',
    'gamedata/road/rootlevel/roadlevel/roadlevel_-108_0004_-105_0007.roadsector',
)


def main():
    inventory = json.loads((MOD / 'research/standalone-2976/GAME-ROAD-INVENTORY.json').read_text('utf-8'))
    assert inventory['game_exe_sha256'] == '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
    by_path = {row['path']: row for row in inventory['rows']}
    output = MOD / 'research/standalone-2976/samples'
    output.mkdir(parents=True, exist_ok=True)
    records = []
    for path in TARGETS:
        row = by_path[path]
        assert row['original_size'] < 32 * 1024 * 1024
        archive = Path('E:/Steam/steamapps/common/Crimson Desert') / row['archive'] / row['paz']
        with archive.open('rb') as stream:
            stream.seek(row['offset'])
            data = stream.read(row['compressed_size'])
        assert len(data) == row['compressed_size']
        if row['flags'] >> 20 == 3:
            data = decrypt(data, Path(path).name)
        else:
            assert row['flags'] >> 20 == 0
        if row['compressed_size'] != row['original_size']:
            assert (row['flags'] >> 16) & 15 == 2
            data = lz4_decompress(data, row['original_size'])
        assert len(data) == row['original_size']
        destination = output / Path(path).name
        destination.write_bytes(data)
        records.append({'path': path, 'copy': destination.name,
                        'size': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
                        'head_hex': data[:128].hex()})
    report = {'game_exe_sha256': inventory['game_exe_sha256'],
              'read_only_game_source': True, 'records': records}
    (output.parent / 'SAMPLES.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(records, ensure_ascii=False))


if __name__ == '__main__':
    main()
