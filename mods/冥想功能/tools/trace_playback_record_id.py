"""Fresh player clock ID preflight; --observe watches one 4-byte write, 10s default.

Passive samples are not atomic and cannot guarantee ownership at the later hit.
No target function calls. Never identifies a write as natural completion.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from bounded_debugger import run_session
from one_shot_context_setup import record_id_setup
from probe_playback_clock import open_session, observe_clock
from probe_running_game import ROOT, find_game
from debug_target_policy import reject_game_attachment


def upper_leaf(report):
    if not report['links_stable']:
        raise ValueError('Player links unstable')
    channel = next(c for c in report['channels'] if c['channel'] == 0)
    leaf = channel['query_chain'][-1]
    if leaf['query_rva'] != '0x2d98c50' or leaf.get('embedded_request', {}).get('record_id') in (None, 0xffffffff):
        raise ValueError('Expected player leaf with a valid internal record')
    if leaf.get('end_callback', {}).get('context') != report['player']:
        raise ValueError('Callback context does not match current player')
    return leaf


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--observe', action='store_true')
    parser.add_argument('--seconds', type=int, default=10, choices=range(1,31), metavar='1..30')
    parser.add_argument('--pending', action='store_true', help='Watch player direct channel 0 request ID before consumption')
    args = parser.parse_args()
    if args.observe:
        reject_game_attachment()
    folder = ROOT/'research/debugger'
    for name in ('autonomous_cleanup_tests.json', 'record_id_write_test.json'):
        value = json.loads((folder/name).read_text())
        tests = value if isinstance(value, list) else [value]
        if not tests or not all(t['passed'] for t in tests):
            raise ValueError('Fixture tests failed: '+name)
    for signature in json.loads((folder/'signatures.json').read_text(encoding='utf-8-sig')):
        file = folder/'portable/amd64'/signature['File']
        if signature['Status'] != 'Valid' or hashlib.sha256(file.read_bytes()).hexdigest().upper() != signature['SHA256']:
            raise ValueError('Debugger fingerprint changed')
    game, anchor = open_session()
    before = observe_clock(game, anchor)
    first = upper_leaf(before)
    confirm = observe_clock(game, anchor)
    leaf = upper_leaf(confirm)
    if (before['actor'],before['player'],first['address'],first['embedded_request']) != (confirm['actor'],confirm['player'],leaf['address'],leaf['embedded_request']):
        raise ValueError('Clock changed during preflight; no debugger started')
    if find_game() != game:
        raise ValueError('Game instance changed')
    if before['direct_records'] != confirm['direct_records']:
        raise ValueError('Direct record array changed')
    watch = (int(confirm['direct_records'],16)+0x90 if args.pending else int(leaf['address'],16)+0xe0)
    setup = record_id_setup(watch)
    stem = 'playback_record_id_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    path = folder/(stem+'.json')
    report = {'pid':game[0], 'module_base':hex(game[1]), 'actor':confirm['actor'],
              'player':confirm['player'], 'watch_address':hex(watch), 'clock':leaf,
              'mode':'pending_request_id' if args.pending else 'embedded_request_id',
              'direct_records':confirm['direct_records'],
              'maximum_raw_hits':1, 'maximum_armed_seconds':args.seconds,
              'debugger_started':False, 'animation_playback_attempted':False,
              'limitations':__doc__}
    path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    if args.observe:
        report['debugger_started'] = True
        path.write_text(json.dumps(report,indent=2),encoding='utf-8')
        report['session'] = run_session(game[0],setup,folder,stem,args.seconds,autonomous_cleanup=True)
        path.write_text(json.dumps(report,indent=2),encoding='utf-8')
        try:
            if find_game() != game:
                raise ValueError('Game instance changed after observation')
            report['after'] = observe_clock(game,anchor)
        except (OSError,ValueError,UnicodeError) as exc:
            report['after_error'] = str(exc)
        path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'output':str(path), **{k:v for k,v in report.items() if k not in ('clock','after')}},indent=2))


if __name__ == '__main__':
    main()
