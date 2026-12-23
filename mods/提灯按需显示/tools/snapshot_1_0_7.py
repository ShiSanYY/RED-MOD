"""Reconstruct and hash-check the exact 1.0.7 source baseline."""

from pathlib import Path
import hashlib
import json
import shutil


MOD = Path(__file__).resolve().parents[1]
OLD = MOD / 'src/game-2949'
NEW = MOD / 'build/baseline-1.0.7/src'
EXPECTED = json.loads((MOD / 'build/game-2976/BUILD.json').read_text('utf-8'))['source_hashes']
REPLACEMENTS = {
    '0x2d8c010': '0x2d8c080', '0xad2602': '0xad2592',
    '0xad265e': '0xad25ee', 'e8fc79a002': 'e8bc7aa002',
    '0x5b96800': '0x5b969f8', '0x2fa0210': '0x2fa0260',
    '0x2fa0440': '0x2fa0490', '0x5b4c508': '0x5b4c6c0',
    '0x557e0c0': '0x557e120', '0x5585770': '0x5585c40',
    '0x5b404b8': '0x5b409a0', '0x6d691b0': '0x6d69190',
}


def main():
    assert not NEW.exists()
    shutil.copytree(OLD, NEW)
    for file in NEW.rglob('*'):
        if file.suffix not in ('.cpp', '.hpp'):
            continue
        content = file.read_text('utf-8')
        for before, after in REPLACEMENTS.items():
            content = content.replace(before, after)
        file.write_text(content, encoding='utf-8')
    host = NEW / 'vendor/observer_host.hpp'
    content = host.read_text('utf-8')
    start = content.index('constexpr UCHAR expected[]=')
    end = content.index(';', start)
    digest = bytes.fromhex('57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7')
    content = content[:start] + 'constexpr UCHAR expected[]={' + ','.join(f'0x{b:02x}' for b in digest) + '}' + content[end:]
    host.write_text(content, encoding='utf-8')
    actual = {file.relative_to(NEW).as_posix(): hashlib.sha256(file.read_bytes()).hexdigest()
              for file in NEW.rglob('*') if file.is_file()}
    assert actual == EXPECTED, {'missing': set(EXPECTED)-set(actual),
                                'changed': [key for key in actual if actual[key] != EXPECTED.get(key)]}
    print('1.0.7 source snapshot matches original BUILD.json:', len(actual), 'files')


if __name__ == '__main__':
    main()
