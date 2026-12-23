"""Verify the native end-input route; optionally inspect a running game read-only.

Never calls the entry, writes process memory, injects a DLL or starts the game.
Passing these checks is NOT approval or evidence that independent entry works.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import struct

import pefile
from capture_native_revival import input_state, INPUT_KEY

ROOT = Path(__file__).resolve().parents[1]
ENTRY_RVA = 0x1eafe40
BODY_RVA = 0xda883d0
# Independently identified call-chain windows, not signatures for other versions.
WINDOWS = ((ENTRY_RVA, 5), (BODY_RVA, 0x137),
           (0x1eab238, 7), (0x1eab521, 0x1b))


def check_code(read, base):
    """Check essential parameter routing and no-target branch, without executing."""
    thunk = read(base + ENTRY_RVA, 5)
    if thunk[0] != 0xe9 or ENTRY_RVA + 5 + struct.unpack_from('<i', thunk, 1)[0] != BODY_RVA:
        raise ValueError('Native entry thunk changed')
    # These bytes were identified in the pinned disassembly above.
    checks = (
        (0xda883e3, '4489c74889ce', 'input key and component parameters'),
        (0xda883ef, '85d27446', 'zero target skips target handling'),
        (0xda88476, '89be48010000', 'input key field store'),
        (0x1eab238, '458bafb8000000', 'event cached end-input key read'),
        (0x1eab52e, '458bc5418bd4488bcf', 'event forwards key, target and component'),
    )
    for rva, raw, label in checks:
        expected = bytes.fromhex(raw)
        if read(base + rva, len(expected)) != expected:
            raise ValueError('Native route changed: ' + label)
    return [label for _, _, label in checks]


def inspect_live(reader, game, anchor, pe):
    before = input_state(reader, game[1], anchor)
    if not before['links_stable'] or not before['key_stable']:
        raise ValueError('Unstable initial actor')
    for rva, size in WINDOWS:
        if reader.read(game[1] + rva, size) != pe.get_data(rva, size):
            raise ValueError('Live code differs from pinned copy: ' + hex(rva))
    check_code(reader.read, game[1])
    actor = int(before['actor'], 16)
    table = reader.ptr(actor)
    table_rva = table - game[1]
    if not 0 <= table_rva < pe.OPTIONAL_HEADER.SizeOfImage - 0x408:
        raise ValueError('Actor vtable outside pinned image')
    methods = []
    for slot in (0x3c8, 0x400):
        function = reader.ptr(table + slot)
        expected = struct.unpack('<Q', pe.get_data(table_rva + slot, 8))[0] - pe.OPTIONAL_HEADER.ImageBase
        if function - game[1] != expected or not any(
            s.Characteristics & 0x20000000 and s.VirtualAddress <= expected < s.VirtualAddress+s.Misc_VirtualSize
            for s in pe.sections
        ):
            raise ValueError('Unexpected actor virtual method')
        if reader.read(function, 32) != pe.get_data(expected, 32):
            raise ValueError('Actor method code differs from copy')
        methods.append({'slot': hex(slot), 'rva': hex(expected)})
    after = input_state(reader, game[1], anchor)
    if (not after['links_stable'] or not after['key_stable'] or
            any(before[k] != after[k] for k in ('actor', 'component', 'end_input_key')) or
            reader.ptr(actor) != table):
        raise ValueError('Actor, component or pending input changed during read')
    return {'pid': game[0], 'actor': before['actor'], 'component': before['component'],
            'pending_input_key': before['end_input_key'], 'actor_vtable_rva': hex(table_rva),
            'actor_methods': methods, 'association_stable': True,
            'pending_input_empty': int(before['end_input_key'], 16) == 0,
            'bytes_read': reader.bytes_read, 'atomic_snapshot': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    args = parser.parse_args()
    data = (ROOT / 'research/binary_copy/CrimsonDesert.exe').read_bytes()
    expected = json.loads((ROOT/'research/executable_inspection.json').read_text())['sha256']
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('Pinned EXE hash changed')
    pe = pefile.PE(data=data, fast_load=True)
    verified = check_code(pe.get_data, 0)
    report = {'scope': __doc__, 'sha256': expected, 'static_checks': verified,
              'entry_rva': hex(ENTRY_RVA), 'body_rva': hex(BODY_RVA),
              'candidate_parameters': {'target_actor_key': 0, 'end_input_key': hex(INPUT_KEY)},
              'state_entry_verified': False, 'game_function_called': False,
              'ready_for_execution': False, 'live_status': 'not_requested'}
    if args.live:
        from probe_running_game import Reader, find_game
        game = find_game()
        if game is None:
            report['live_status'] = 'game_not_running'
        else:
            from probe_playback_clock import open_session
            opened, anchor = open_session()
            if opened != game:
                raise ValueError('Game changed during initial validation')
            reader = Reader(*game[:3])
            try:
                report['live'] = inspect_live(reader, game, anchor, pe)
            finally:
                reader.close()
            if find_game() != game:
                raise ValueError('Game changed during read')
            report['live_status'] = 'read_only_checks_passed'
    path = ROOT/'research/runtime_observations'/('native_input_entry_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(path), **report}, indent=2))


if __name__ == '__main__':
    main()
