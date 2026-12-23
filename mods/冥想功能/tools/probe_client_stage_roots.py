"""Read-only survey of the two distinct globals used by sequence code.

6C297B0 is referenced by ClientSequencerStage methods; 6C297B8 is the
previously observed skill UI root. Do not interchange their field offsets.
No calls, input, debugger, object retention, or game-memory writes.
"""
import json
from datetime import datetime, timezone
from probe_playback_clock import open_session
from probe_running_game import Reader, ROOT


def observe(game):
    reader = Reader(*game[:3])
    checks, roots = [], []

    def pointer(address):
        value = reader.ptr(address)
        checks.append((address, value))
        return value

    def identity(address):
        try:
            return reader.rtti(address)
        except (ValueError, OSError, UnicodeError) as exc:
            return {'unresolved': str(exc)}

    try:
        for global_rva in (0x6c297b0, 0x6c297b8):
            root = pointer(game[1] + global_rva)
            item = {'global_rva': hex(global_rva), 'address': hex(root),
                    'rtti': identity(root), 'objects': []}
            for offset in range(0, 512, 8):
                value = pointer(root + offset)
                if not 0x10000 <= value < 0x800000000000:
                    continue
                kind = identity(value)
                if 'unresolved' in kind:
                    continue
                item['objects'].append({'offset': hex(offset), 'address': hex(value), 'rtti': kind})
            roots.append(item)
        stable = all(reader.ptr(a) == v for a, v in checks)
        return {'pid': game[0], 'roots': roots, 'links_stable': stable,
                'bytes_read': reader.bytes_read, 'function_called': False, 'scope': __doc__}
    finally:
        reader.close()


if __name__ == '__main__':
    game, _ = open_session()
    report = observe(game)
    path = ROOT / 'research/runtime_observations' / ('client_stage_roots_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(path), **report}, indent=2))
    if not report['links_stable']:
        raise ValueError('Root links changed; discard associations')
