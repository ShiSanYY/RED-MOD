"""One bounded read-only revival session, with independent fast/detail streams.

Fresh world/actor links on every sample. No DLL, debugger, function call, input,
focus change, or game-memory write. Polling is not a frame/event trace and may
miss short-lived transitions; all actual sampling intervals are retained.
"""
import argparse
from datetime import datetime, timezone
import json
import struct
import threading
import time

from match_action_name_hashes import name_hash

INPUT_NAME = 'SIT_MEDIATION_REVIVE'
INPUT_KEY = name_hash(INPUT_NAME.lower().encode('ascii'))
COMPONENT_VTABLE = 0x54acec0


def input_state(reader, base, anchor, include_prefix=False):
    """Read the field used by 1A1B0A0, E7687A0 and 9758B0; never set it."""
    links = []

    def ptr(address):
        value = reader.ptr(address)
        links.append((address, value))
        return value

    def require(address, expected):
        kind = reader.rtti(address)
        if kind['type'] != expected or kind['subobject_offset'] != 0:
            raise ValueError('Unexpected component/actor identity: ' + str(kind))

    world = ptr(base + anchor)
    actors = ptr(world + 0x30)
    user = ptr(actors + 0x58)
    require(user, '.?AVClientUserActor@pa@@')
    actor = ptr(user + 0xd8)
    require(actor, '.?AVClientChildOnlyInGameActor@pa@@')
    table = ptr(actor + 0x68)
    component = ptr(table + 0xb0)
    require(component, '.?AVClientSequencerPlayDataActorComponent@pa@@')
    if ptr(component) != base + COMPONENT_VTABLE or ptr(component + 8) != actor:
        raise ValueError('Pinned component vtable/owner mismatch')
    key = struct.unpack('<I', reader.read(component + 0x148, 4))[0]
    result = {'actor': hex(actor), 'component': hex(component),
              'end_input_key': hex(key), 'matches_resource_input_key': key == INPUT_KEY}
    if include_prefix:
        result['component_prefix_180'] = reader.read(component, 0x180).hex()
    key_after = struct.unpack('<I', reader.read(component + 0x148, 4))[0]
    result.update(end_input_key_after=hex(key_after), key_stable=key == key_after,
                  links_stable=all(reader.ptr(a) == v for a, v in links),
                  bytes_read=reader.bytes_read, atomic_snapshot=False,
                  state_entry_verified=False, function_called=False)
    return result


def paired_identity(before, clock, after):
    """Association only; a stable key does not establish a causal state entry."""
    return (before['links_stable'] and before['key_stable']
            and after['links_stable'] and after['key_stable']
            and clock['links_stable']
            and before['actor'] == clock['actor'] == after['actor']
            and before['component'] == after['component']
            and before['end_input_key'] == after['end_input_key'])


def revival_names():
    # Exact alternatives derived from project copies, not substring filters.
    stems = ('stageseq/contents/revivepoint/cd_seq_meditation_revivepoint_00',
             'stageseq/contents/revivepoint/cd_seq_stand_revivepoint_00',
             'baseseq/itemcalledseq/cd_meditation_base')
    return tuple(prefix + stem for stem in stems
                 for prefix in ('', 'binary__/', 'binarydev__/'))


def actual_clips(clock):
    result = []
    for channel in clock.get('channels', []):
        for node in channel.get('query_chain', []):
            request = node.get('embedded_request', {})
            name = request.get('resource_name', {})
            if name.get('length_matches') and name.get('hash_matches'):
                result.append({'channel': channel['channel'], 'name': name['text'],
                               'record_id': request['record_id']})
    return result


def main():
    # Defer Windows bindings so association checks can run with synthetic data.
    from probe_running_game import ROOT, Reader, find_game
    from probe_playback_clock import open_session, observe_clock
    from probe_sequence_players import observe_sequences
    from probe_context_resources import observe as observe_resources
    from capture_revival_state import frame

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seconds', type=int, default=240, choices=range(1, 301), metavar='1..300')
    parser.add_argument('--preflight', action='store_true', help='Two seconds, no user action required')
    args = parser.parse_args()
    duration = 2 if args.preflight else args.seconds
    game, anchor = open_session()  # Pinned EXE, fresh process and current Kliff.

    def read_input(full=False):
        reader = Reader(*game[:3])
        try:
            return input_state(reader, game[1], anchor, full)
        finally:
            reader.close()

    initial = read_input(True)
    if not initial['links_stable'] or not initial['key_stable']:
        raise ValueError('Unstable preflight actor/component')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    path = ROOT / 'research/runtime_observations' / ('native_revival_' + stamp)
    paths = {kind: path.with_suffix('.' + kind + '.jsonl') for kind in ('fast', 'details')}
    summary_path = path.with_suffix('.summary.json')
    stop = threading.Event()
    summary = {'pid': game[0], 'preflight': args.preflight, 'duration_limit': duration,
               'fast_samples': 0, 'fast_errors': 0, 'fast_unstable': 0,
               'detail_samples': 0, 'detail_errors': {}, 'associations_stable': 0,
               'keys_observed': {}, 'clips_observed': {}, 'stop_reason': 'deadline',
               'game_function_called': False, 'state_entry_verified': False,
               'requested_fast_hz': 50, 'requested_detail_hz': 5,
               'polling_can_miss_transitions': True}
    start = time.monotonic()
    header = {'kind': 'header', 'pid': game[0], 'base': hex(game[1]), 'anchor': hex(anchor),
              'utc': datetime.now(timezone.utc).isoformat(), 'duration_limit': duration,
              'scope': __doc__, 'input_name': INPUT_NAME, 'input_key': hex(INPUT_KEY),
              'initial': initial, 'preflight': args.preflight}

    def write(output, row):
        output.write(json.dumps(row) + '\n')
        output.flush()

    def timed_read(operation):
        began = time.monotonic() - start
        try:
            value = operation()
            return {'begin': began, 'end': time.monotonic() - start, 'value': value}
        except (OSError, ValueError, UnicodeError, struct.error) as exc:
            return {'begin': began, 'end': time.monotonic() - start, 'error': str(exc)}

    def fast_capture():
        try:
            with paths['fast'].open('x', encoding='utf-8') as output:
                write(output, header)
                while not stop.is_set() and time.monotonic() - start < duration:
                    tick = time.monotonic()
                    row = timed_read(read_input)
                    write(output, row)
                    summary['fast_samples'] += 1
                    if 'error' in row:
                        summary['fast_errors'] += 1
                    else:
                        value = row['value']
                        summary['fast_unstable'] += not (value['links_stable'] and value['key_stable'])
                        if value['links_stable']:
                            for key in set((value['end_input_key'], value['end_input_key_after'])):
                                summary['keys_observed'][key] = summary['keys_observed'].get(key, 0) + 1
                    # Never catch up with an unbounded burst after a slow read.
                    stop.wait(max(0, tick + 0.02 - time.monotonic()))
        except BaseException as exc:
            summary['fast_stream_failure'] = str(exc)
            summary['stop_reason'] = 'fast_stream_failure'
            stop.set()

    def resources():
        reader = Reader(*game[:3])
        try:
            return observe_resources(reader, game[1], anchor)
        finally:
            reader.close()

    def charts():
        reader = Reader(*game[:3])
        try:
            return frame(reader, game[1], anchor)
        finally:
            reader.close()

    worker = threading.Thread(target=fast_capture, name='read-only-end-input')
    try:
        with paths['details'].open('x', encoding='utf-8') as output:
            write(output, header)
            worker.start()
            print('CAPTURE_STARTED ' + str(summary_path), flush=True)
            next_process_check = next_status = 0
            while not stop.is_set() and time.monotonic() - start < duration:
                tick = time.monotonic()
                if tick >= next_process_check:
                    if find_game() != game:
                        summary['stop_reason'] = 'process_changed'
                        break
                    next_process_check = tick + 1
                row = {'kind': 'details', 'begin': tick - start}
                # Save each independent result even if another becomes unavailable
                # while death/loading replaces the actor or scene.
                for label, operation in (
                    ('input_before', lambda: read_input(True)),
                    ('body_clock', lambda: observe_clock(game, anchor)),
                    ('input_after', read_input), ('charts', charts),
                    ('resources', resources),
                    ('sequences', lambda: observe_sequences(game, revival_names())),
                ):
                    row[label] = timed_read(operation)
                    if 'error' in row[label]:
                        counts = summary['detail_errors']
                        counts[label] = counts.get(label, 0) + 1
                triple = [row[label].get('value') for label in ('input_before', 'body_clock', 'input_after')]
                row['association_stable'] = all(v is not None for v in triple) and paired_identity(*triple)
                summary['associations_stable'] += bool(row['association_stable'])
                clock = row['body_clock'].get('value', {})
                if clock.get('links_stable'):
                    for clip in actual_clips(clock):
                        key = str(clip['channel']) + ':' + clip['name']
                        summary['clips_observed'][key] = summary['clips_observed'].get(key, 0) + 1
                row['end'] = time.monotonic() - start
                write(output, row)
                summary['detail_samples'] += 1
                if tick >= next_status:
                    print(json.dumps({'elapsed': round(row['end'], 1),
                                      'fast_samples': summary['fast_samples'],
                                      'detail_samples': summary['detail_samples'],
                                      'keys_observed': summary['keys_observed'],
                                      'clips': sorted(summary['clips_observed'])}), flush=True)
                    next_status = tick + 5
                stop.wait(max(0, tick + 0.2 - time.monotonic()))
    except KeyboardInterrupt:
        summary['stop_reason'] = 'operator_interrupt'
    finally:
        stop.set()
        if worker.ident is not None:
            worker.join()
        summary['elapsed'] = time.monotonic() - start
        summary['outputs'] = {key: str(value) for key, value in paths.items()}
        summary_path.write_text(json.dumps(summary, indent=2), encoding='utf-8')
        print(json.dumps({'output': str(summary_path), **summary}), flush=True)


if __name__ == '__main__':
    main()
