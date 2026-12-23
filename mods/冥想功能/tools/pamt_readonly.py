"""PAMT reader with both directory and filename trees and strict bounds checks.

Format cross-reference: Ekey/CD.PAZ.Tool, FileSystem/Package (read-only format
research). Unlike the initial upstream Python reader, directory records are
not skipped and archive IDs use the full 16 bits.
"""
from dataclasses import dataclass
from pathlib import Path
import struct


@dataclass(frozen=True)
class Entry:
    path: str
    paz_file: str
    offset: int
    comp_size: int
    orig_size: int
    flags: int


def parse_pamt(pamt_path, paz_dir):
    data = Path(pamt_path).read_bytes()
    pos = 0

    def take(fmt):
        nonlocal pos
        size = struct.calcsize(fmt)
        if pos + size > len(data):
            raise ValueError('Truncated PAMT record')
        values = struct.unpack_from(fmt, data, pos)
        pos += size
        return values

    def tree():
        nonlocal pos
        size, = take('<I')
        end = pos + size
        if end > len(data):
            raise ValueError('Truncated PAMT string table')
        start = pos
        nodes = {}
        while pos < end:
            key = pos - start
            parent, length = take('<IB')
            if pos + length > end:
                raise ValueError('String crosses table boundary')
            nodes[key] = (parent, data[pos:pos+length].decode('utf-8'))
            pos += length
        return nodes

    def name(nodes, key):
        parts, seen = [], set()
        while key != 0xffffffff:
            if key in seen or key not in nodes:
                raise ValueError('Invalid or cyclic string reference')
            seen.add(key)
            key, part = nodes[key]
            parts.append(part)
        return ''.join(reversed(parts))

    checksum, count, magic = take('<III')
    if magic not in (0, 0x610e0232) or count > 65536:
        raise ValueError('Unsupported PAMT header')
    archives = {take('<III')[0] for _ in range(count)}
    folders, files = tree(), tree()
    folder_count, = take('<I')
    records = [take('<IIII') for _ in range(folder_count)]
    file_count, = take('<I')
    if sum(x[3] for x in records) != file_count or pos + file_count * 20 != len(data):
        raise ValueError('PAMT folder/file counts or record boundaries disagree')
    for _, folder_ref, _, nfiles in records:
        folder = name(folders, folder_ref).rstrip('/')
        for _ in range(nfiles):
            ref, offset, stored, original, archive_id, flags = take('<IIIIHH')
            if archive_id not in archives:
                raise ValueError('Unknown archive ID')
            filename = name(files, ref)
            yield Entry(f'{folder}/{filename}' if folder else filename,
                        str(Path(paz_dir) / f'{archive_id}.paz'), offset,
                        stored, original, (flags << 16) | archive_id)
