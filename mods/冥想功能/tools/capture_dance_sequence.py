"""Bounded passive capture of the five named sword-dance sequences and body clocks.

No debugger, game call, remote thread, input event, or game-memory write.
Stops after an observed dance leaves the queried lists, or the deadline.
"""
import argparse
import json
import time
from datetime import datetime, timezone
from probe_sequence_players import observe_sequences
from probe_playback_clock import open_session, observe_clock
from probe_running_game import ROOT


def allowed_names():
    catalog = json.loads((ROOT / 'research/gameplay_dance_catalog.json').read_text())['pairs']
    allowed = {}
    for pair in catalog:
        # Parent gameplay sequence observed in stage 66, plus the previously
        # verified standalone body/camera asset pairs. Do not confuse them.
        stems = (('gameplay', pair['gameplay_sequence_stem']),
                 ('standalone_camera', pair['standalone_camera_sequence'].removeprefix('sequencer/').removesuffix('.paseq')))
        for kind, stem in stems:
            for name in (stem, 'binarydev__/' + stem, 'binary__/' + stem):
                allowed[name] = {'variant': pair['variant'], 'body': pair['body'],
                                 'sequence_kind': kind, 'sequence_name': name}
    return allowed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--seconds', type=int, default=90)
    parser.add_argument('--preflight', action='store_true')
    parser.add_argument('--require-idle', action='store_true',
                        help='Refuse an already active dance when observing its startup')
    args = parser.parse_args()
    if not 1 <= args.seconds <= 120:
        raise ValueError('Duration must be 1..120 seconds')
    game, anchor = open_session()
    # Engine names omit sequencer/ and .paseq. Compare the complete observed
    # name to these exact alternatives; never substring-match arbitrary scenes.
    allowed = allowed_names()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    path = ROOT / 'research/runtime_observations' / ('dance_sequence_capture_' + stamp + '.jsonl')
    initial = observe_sequences(game)
    if not initial['links_stable']:
        raise ValueError('Unstable initial sequence inventory')
    if args.require_idle and any(entry.get('name', {}).get('text') in allowed
                                 for group in initial['lists'] for entry in group['entries']):
        raise ValueError('Dance already active before capture; startup cannot be attributed to this observation')
    summary = {'pid': game[0], 'preflight': args.preflight, 'samples': 0,
               'read_errors': 0, 'body_clock_errors': 0, 'unstable_samples': 0, 'matched_ids': [],
               'reason': 'deadline', 'function_called': False, 'debugger_started': False,
               'scope': 'List membership and body-clock observation; disappearance is not proven natural completion'}
    start = time.monotonic()
    last_seen = None
    with path.open('w', encoding='utf-8', buffering=1) as out:
        def write(value):
            out.write(json.dumps(value) + '\n')
        write({'event': 'begin', 'utc': datetime.now(timezone.utc).isoformat(),
               'initial': initial, 'allowed_names': sorted(allowed), **summary})
        print(json.dumps({'event': 'READ_ONLY_CAPTURE_READY', 'output': str(path),
                          'pid': game[0], 'seconds': args.seconds}), flush=True)
        while time.monotonic() - start < args.seconds:
            tick = time.monotonic()
            try:
                inventory = observe_sequences(game, tuple(allowed))
                summary['samples'] += 1
                if not inventory['links_stable']:
                    summary['unstable_samples'] += 1
                    write({'event': 'unstable', 'elapsed': tick - start})
                else:
                    matches = [entry for group in inventory['lists'] for entry in group['entries']
                               if entry.get('name', {}).get('text') in allowed]
                    record = {'event': 'sample', 'elapsed': tick - start,
                              'inventory': inventory}
                    if matches:
                        last_seen = tick
                        for match in matches:
                            if match['id'] not in summary['matched_ids']:
                                summary['matched_ids'].append(match['id'])
                        record['matching_pairs'] = [allowed[m['name']['text']] for m in matches]
                        try:
                            record['body_clock'] = observe_clock(game, anchor)
                        except (OSError, ValueError, UnicodeError) as exc:
                            # Keep the useful sequence snapshot if the actor's
                            # separate body clock changes during the read.
                            summary['body_clock_errors'] += 1
                            record['body_clock_error'] = str(exc)
                    write(record)
                    if last_seen is not None and not matches and tick - last_seen >= 0.8:
                        summary['reason'] = 'observed_dance_left_lists'
                        break
                if args.preflight:
                    summary['reason'] = 'preflight_complete'
                    break
            except (OSError, ValueError, UnicodeError) as exc:
                summary['read_errors'] += 1
                write({'event': 'read_error', 'elapsed': tick - start, 'error': str(exc)})
                if summary['read_errors'] >= 3:
                    summary['reason'] = 'read_error_limit'
                    break
            time.sleep(max(0, 0.2 - (time.monotonic() - tick)))
        write({'event': 'end', **summary})
    path.with_suffix('.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(path), **summary}), flush=True)


if __name__ == '__main__':
    main()
