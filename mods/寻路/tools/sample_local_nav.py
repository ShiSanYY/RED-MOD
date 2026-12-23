"""Copy one candidate 2976 navigation voxel resource without writing to game files."""

from pathlib import Path
import hashlib
import json

MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
SOURCE_PATH = 'gamedata/navigationvoxel/rootlevel/navigation_m11_00.nav'
inventory = json.loads((MOD / 'research/standalone-2976/GAME-ROAD-INVENTORY.json').read_text('utf-8'))
assert inventory['game_exe_sha256'] == '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
rows = [row for row in inventory['rows'] if row['path'] == SOURCE_PATH]
assert len(rows) == 1
row = rows[0]
assert row['original_size'] == row['compressed_size'] == 18891067
assert row['flags'] >> 20 == 0
archive = Path(r'E:\Steam\steamapps\common\Crimson Desert') / row['archive'] / row['paz']
with archive.open('rb') as stream:
    stream.seek(row['offset'])
    data = stream.read(row['original_size'])
assert len(data) == row['original_size']
destination = MOD / 'research/standalone-2976/samples/navigation_m11_00.nav'
destination.write_bytes(data)
report = {'game_source_read_only': True, 'source_path': SOURCE_PATH,
          'archive': str(archive), 'archive_offset': row['offset'],
          'size': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
          'head_hex': data[:128].hex(),
          'region_mapping_verified': False,
          'content_decoded': False}
out = MOD / 'research/standalone-2976/LOCAL-NAV-SAMPLE.json'
out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'size': len(data), 'sha256': report['sha256'],
                  'head_hex': report['head_hex'][:80]}))
