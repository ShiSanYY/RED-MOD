"""Read-only extension: resolve the native playback completion branch during a shot."""
import json
import struct
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import capture_firearm as capture

original_observe = capture.observe_clock


def observe(*args, **kwargs):
    report = original_observe(*args, **kwargs)
    reader = capture.Reader(*args[0][:3])
    try:
        for channel in report['channels']:
            for node in channel.get('query_chain', []):
                if node['query_rva'] != '0x2d98c50':
                    continue
                address = int(node['address'], 16)
                block = reader.read(address + 0x50, 0xd8)
                if struct.unpack_from('<I', block, 0x90)[0] != node['embedded_request']['record_id']:
                    raise ValueError('Playback request changed between observations')
                table = reader.ptr(address)
                reference = struct.unpack_from('<Q', block, 0xc8)[0]
                active_source = False
                if reference:
                    target = reader.ptr(reference + 8)
                    active_source = bool(target and reader.read(target + 0x15, 1) == b'\0')
                node['completion_branch'] = {
                    'update_rva': hex(reader.ptr(table + 0x18) - args[0][1]),
                    'block_50_127': block.hex(),
                    'sync_reference_118': hex(reference),
                    'active_sync_source': active_source,
                    'sync_mode_a1': struct.unpack_from('<b', block, 0x51)[0],
                    'delta_selector_94': block[0x44],
                    'rate_108': struct.unpack_from('<f', block, 0xb8)[0],
                    'identity_stable': reader.read(address + 0xe0, 4) == block[0x90:0x94],
                }
    finally:
        reader.close()
    return report


if __name__ == '__main__':
    capture.observe_clock = observe
    capture.main()
