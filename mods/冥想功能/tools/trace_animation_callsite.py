"""Default read-only precheck; --observe enables at most one raw hit.

--binding also reads bounded resource, name and stack data at that hit.

The old public-loader trace remains prohibited. This narrower diagnostic does
not play an animation or prove the observed call belongs to the player.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import struct
import pefile
from probe_running_game import ROOT, Reader, find_game, inspect
from bounded_debugger import run_session
from one_shot_animation_setup import one_shot_setup, binding_setup, assignment_setup, end_setup
from debug_target_policy import reject_game_attachment

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--observe', action='store_true')
    parser.add_argument('--binding', action='store_true', help='One hit at either prepared body-binding callsite')
    parser.add_argument('--assignment', action='store_true', help='One hit at either clock request assignment callsite')
    parser.add_argument('--end', action='store_true', help='One hit before either native clock end notification')
    args = parser.parse_args()
    if args.observe:
        reject_game_attachment()
    if sum((args.binding, args.assignment, args.end)) > 1:
        raise ValueError('Choose one observation mode')
    folder = ROOT / 'research/debugger'
    for name in ('autonomous_cleanup_tests.json', 'animation_one_shot_test.json'):
        value = json.loads((folder / name).read_text(encoding='utf-8'))
        tests = value if isinstance(value, list) else [value]
        if not tests or not all(test['passed'] for test in tests):
            raise ValueError('Required fixture tests failed: ' + name)
    if args.binding and not json.loads((folder/'binding_capture_test.json').read_text())['passed']:
        raise ValueError('Binding fixture not verified')
    if args.assignment and not json.loads((folder/'assignment_capture_test.json').read_text())['passed']:
        raise ValueError('Assignment fixture not verified')
    if args.end:
        tests = json.loads((folder/'end_capture_test.json').read_text())
        if ({t.get('register') for t in tests} != {'rbx', 'rsi'}
                or not all(t['passed'] for t in tests)):
            raise ValueError('End notification fixtures not verified')
    signatures = json.loads((folder / 'signatures.json').read_text(encoding='utf-8-sig'))
    for signature in signatures:
        file = folder / 'portable/amd64' / signature['File']
        if signature['Status'] != 'Valid' or hashlib.sha256(file.read_bytes()).hexdigest().upper() != signature['SHA256']:
            raise ValueError('Debugger fingerprint changed')
    data = (ROOT / 'research/binary_copy/CrimsonDesert.exe').read_bytes()
    expected_hash = json.loads((ROOT / 'research/executable_inspection.json').read_text())['sha256']
    if hashlib.sha256(data).hexdigest() != expected_hash:
        raise ValueError('Pinned executable changed')
    pe = pefile.PE(data=data, fast_load=True)
    rva, destination = 0x2db939f, 0x2dbd5e0
    if args.binding:
        rva, destination = 0x9fdf85, 0x23784a0
    if args.end:
        rva, destination = 0x2d97b8e, 0x2d9a960
    instruction = b'\xe8' + struct.pack('<i', destination - rva - 5)
    if args.assignment:
        rva = 0x2db246f
        instruction = bytes.fromhex('ff9090000000')
        if pe.get_data(0x2db2908,6) != instruction:
            raise ValueError('Second assignment call differs')
    if pe.get_data(rva, len(instruction)) != instruction:
        raise ValueError('Static call differs')
    if args.end and pe.get_data(0x2d99803, 5) != b'\xe8' + struct.pack('<i', destination - 0x2d99803 - 5):
        raise ValueError('Second end notification call differs')
    initial = inspect()
    game = find_game()
    actor = initial.get('actor_survey', {})
    if not game or game[0] != initial.get('pid') or not actor.get('stable') or actor.get('identity') != 'Kliff':
        raise ValueError('Stable Kliff gameplay state required')
    reader = Reader(*game[:3])
    try:
        # Include surrounding argument setup, not just the CALL opcode.
        ranges = ((0x9fdf30, 90), (0x9fe2bd, 125)) if args.binding else ((0x2db9386, 35), (0x2db9240, 32))
        if args.assignment:
            ranges = ((0x2db242c,73), (0x2db28b4,90))
        if args.end:
            ranges = ((0x2d97b67,49), (0x2d997e8,32))
        for start, length in ranges:
            if reader.read(game[1] + start, length) != pe.get_data(start, length):
                raise ValueError('Live callsite code differs')
    finally:
        reader.close()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    stem = 'narrow_animation_' + stamp
    report = {'pid': game[0], 'callsite_rva': hex(rva), 'sha256': expected_hash,
              'code_checks_passed': True, 'debugger_started': False,
              'maximum_raw_hits': 1, 'maximum_armed_seconds': 10,
              'animation_playback_attempted': False}
    report['binding'] = args.binding
    report['assignment'] = args.assignment
    report['end_notification'] = args.end
    if args.end:
        report['callsite_rvas'] = ['0x2d97b8e', '0x2d99803']
        report['scope'] = 'First raw clock-end call; player association and release are not implied'
    if args.assignment:
        report['callsite_rvas'] = ['0x2db246f','0x2db2908']
    if args.binding:
        other = b'\xe8' + struct.pack('<i', destination - 0x9fe335 - 5)
        if pe.get_data(0x9fe335,5) != other:
            raise ValueError('Second binding call differs')
        report['callsite_rvas'] = ['0x9fdf85','0x9fe335']
    if args.observe:
        # Binding adds bounded debugger memory reads; still no target calls.
        setup = binding_setup(game[1]) if args.binding else one_shot_setup(game[1] + rva)
        if args.assignment:
            setup = assignment_setup(game[1])
        if args.end:
            setup = end_setup(game[1])
        report['session'] = run_session(game[0], setup, folder,
                                        stem, 10, autonomous_cleanup=True)
        report['debugger_started'] = True
    (folder / (stem + '.json')).write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))

if __name__ == '__main__':
    main()
