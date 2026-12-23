"""Copy selected archive slices before decoding. All output stays in this mod."""
import argparse
import csv
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
GAME = Path(r'E:\Steam\steamapps\common\Crimson Desert').resolve()
sys.path.insert(0, str(ROOT.parent / '冥想功能/research/third_party/crimson-desert-unpacker/python'))
from paz_crypto import decrypt, lz4_decompress


def output(relative):
    path = (ROOT / relative).resolve()
    if not path.is_relative_to(ROOT) or path.is_relative_to(GAME):
        raise ValueError('Output escapes mod directory')
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def extract(row):
    source = Path(row['paz_file']).resolve()
    if not source.is_relative_to(GAME) or source.suffix != '.paz':
        raise ValueError('Unexpected source archive')
    rel = PurePosixPath(row['path'].replace('\\','/'))
    if rel.is_absolute() or '..' in rel.parts or ':' in str(rel):
        raise ValueError('Unsafe asset path')
    offset, stored, original, flags = [int(row[k]) for k in ('offset','comp_size','orig_size','flags')]
    if min(offset, stored, original) < 0 or max(stored,original) > 32 * 1024 * 1024:
        raise ValueError('Asset exceeds extraction limit')
    if offset + stored > source.stat().st_size:
        raise ValueError('Archive slice exceeds source size')
    key = f'{row["group"]}_{source.stem}_{offset:08x}'
    with source.open('rb') as stream:
        stream.seek(offset)
        raw = stream.read(stored)
    if len(raw) != stored:
        raise ValueError('Short source read')
    raw_copy = output(f'research/raw_slices/{key}.bin')
    raw_copy.write_bytes(raw)
    data = raw_copy.read_bytes()
    encryption, compression = (flags >> 20), (flags >> 16) & 15
    if encryption == 3:
        data = decrypt(data, rel.name)
    elif encryption != 0:
        raise ValueError(f'Unsupported encryption {encryption}')
    if stored != original:
        if compression != 2:
            raise ValueError(f'Unsupported compression {compression}')
        data = lz4_decompress(data, original)
    if len(data) != original:
        raise ValueError('Decoded size mismatch')
    target = output(f'research/extracted/{row["group"]}/{rel}')
    target.write_bytes(data)
    return {**row, 'raw_copy':str(raw_copy.relative_to(ROOT)), 'output':str(target.relative_to(ROOT)),
            'stored_sha256':hashlib.sha256(raw).hexdigest(), 'decoded_sha256':hashlib.sha256(data).hexdigest()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('pattern', help='Regex on complete internal asset path')
    parser.add_argument('--limit', type=int, default=200)
    args = parser.parse_args()
    pattern = re.compile(args.pattern, re.I)
    with (ROOT.parent / '冥想功能/research/asset_catalog.csv').open(encoding='utf-8-sig', newline='') as f:
        selected = [r for r in csv.DictReader(f) if pattern.search(r['path'])]
    if len(selected) > args.limit:
        raise SystemExit(f'{len(selected)} matches exceeds limit {args.limit}; refine pattern')
    manifest_path = output('research/extraction_manifest.json')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8')) if manifest_path.exists() else {}
    failures = []
    for row in selected:
        key = row['group'] + '/' + row['path']
        try:
            manifest[key] = extract(row)
            print('OK ' + key)
        except Exception as exc:
            failures.append({'asset':key, 'error':str(exc)})
            print('FAILED ' + key + ': ' + str(exc))
    manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    output('research/last_extraction_errors.json').write_text(json.dumps(failures,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'{len(selected) - len(failures)}/{len(selected)} extracted and size-checked')
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()

