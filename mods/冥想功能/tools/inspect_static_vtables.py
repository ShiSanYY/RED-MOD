"""Bounded RTTI-validated vtable inspection of the pinned project EXE copy.

Data references alone do not establish a calling contract or live object.
"""
import argparse
import hashlib
import json
import re
import struct
from pathlib import Path

import pefile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--function', action='append', type=lambda x: int(x, 0), default=[])
    parser.add_argument('--table', action='append', type=lambda x: int(x, 0), default=[])
    parser.add_argument('--prefix', required=True)
    args = parser.parse_args()
    if not 1 <= len(args.function) + len(args.table) <= 8 or not re.fullmatch('[a-z0-9_]{1,48}', args.prefix):
        raise ValueError('Invalid arguments')
    data = (ROOT / 'research/binary_copy/CrimsonDesert.exe').read_bytes()
    expected = json.loads((ROOT / 'research/executable_inspection.json').read_text())['sha256']
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('Pinned EXE changed')
    pe = pefile.PE(data=data, fast_load=True)
    base, size = pe.OPTIONAL_HEADER.ImageBase, pe.OPTIONAL_HEADER.SizeOfImage

    def executable(rva):
        return any(s.Characteristics & 0x20000000 and s.VirtualAddress <= rva < s.VirtualAddress + s.Misc_VirtualSize for s in pe.sections)

    def qword(rva):
        if not 0 <= rva <= size - 8:
            raise ValueError('Pointer outside image')
        return struct.unpack('<Q', pe.get_data(rva, 8))[0]

    def inspect(table):
        locator = qword(table - 8) - base
        if not 0 <= locator <= size - 24:
            raise ValueError('Locator outside image')
        signature, offset, cd_offset, type_rva, class_rva, self_rva = struct.unpack('<6I', pe.get_data(locator, 24))
        if signature != 1 or self_rva != locator or not 0 <= type_rva <= size - 144:
            raise ValueError('Invalid RTTI locator')
        raw = pe.get_data(type_rva + 16, 128).split(b'\0', 1)[0]
        typename = raw.decode('ascii')
        if not typename.startswith('.?AV') and not typename.startswith('.?AU'):
            raise ValueError('Invalid type name')
        entries = []
        for index in range(512):
            target = qword(table + index * 8) - base
            if not executable(target):
                break
            entries.append({'offset': hex(index * 8), 'function': hex(target)})
        return {'table': hex(table), 'type': typename, 'subobject_offset': hex(offset),
                'locator': hex(locator), 'entries': entries, 'entry_limit_reached': len(entries) == 512}

    tables, references = {}, []
    for table in args.table:
        tables[table] = inspect(table)
    for target in args.function:
        if not executable(target):
            raise ValueError('Requested function outside executable sections')
        pattern = struct.pack('<Q', base + target)
        for section in pe.sections:
            if section.Characteristics & 0x20000000:
                continue
            raw = section.get_data()
            at = raw.find(pattern)
            while at != -1:
                slot = section.VirtualAddress + at
                if slot % 8 == 0:
                    found = None
                    for distance in range(512):
                        candidate = slot - distance * 8
                        try:
                            item = tables.get(candidate) or inspect(candidate)
                        except (ValueError, UnicodeError, struct.error, pefile.PEFormatError):
                            continue
                        if distance < len(item['entries']):
                            tables[candidate] = item
                            found = {'table': hex(candidate), 'offset': hex(distance * 8), 'type': item['type']}
                            break
                    references.append({'function': hex(target), 'slot': hex(slot), 'rtti_table': found})
                at = raw.find(pattern, at + 1)
    report = {'sha256': expected, 'scope': __doc__, 'references': references, 'tables': list(tables.values())}
    path = ROOT / 'research' / (args.prefix + '.json')
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(path), 'references': references,
                      'tables': [{k: v for k, v in t.items() if k != 'entries'} for t in tables.values()]}, indent=2))


if __name__ == '__main__':
    main()
