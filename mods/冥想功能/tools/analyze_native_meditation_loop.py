"""Extract loop/stand transitions from saved clocks, never infer input callbacks.

The time brackets are observation intervals, not exact animation completion or
key-press times. Only stable, uniquely resolved channels are joined.
"""
import argparse
import json
import math
from pathlib import Path
import re

from summarize_native_revival import rows

ROOT = Path(__file__).resolve().parents[1]
STEM = 'character/motion/1_pc/1_phm/cd_phm_basic_00_00_'
ING = STEM+'sit_std_meditation_ing_02.paa'
END = STEM+'sit_std_meditation_end_02.paa'
IDLE = STEM+'nor_std_idle_00.paa'


def analyze(samples):
    previous, runs, transitions = {}, {'0': [], '1': []}, []
    rejected = 0
    for row in samples:
        if row.get('kind') == 'header':
            continue
        body = row.get('body_clock', {}).get('value', {})
        if not row.get('association_stable') or not body.get('links_stable'):
            previous.clear()
            rejected += 1
            continue
        for ch in (0, 1):
            candidates = []
            for channel in body.get('channels', []):
                if channel['channel'] != ch:
                    continue
                for node in channel.get('query_chain', []):
                    request = node.get('embedded_request', {})
                    name = request.get('resource_name', {})
                    if name.get('length_matches') and name.get('hash_matches'):
                        candidates.append((node, request, name['text']))
            if len(candidates) != 1:
                previous.pop(ch, None)
                rejected += 1
                continue
            node, request, name = candidates[0]
            fields = node.get('query_fields', {})
            current, duration = fields.get('0x100'), fields.get('0xf0')
            at = row['body_clock']['end']
            if (current is None or duration is None or
                    not all(math.isfinite(x) for x in (at, current, duration)) or
                    not 0 <= current <= duration+1 or not 0 < duration <= 60 or
                    request.get('record_id', 0xffffffff) == 0xffffffff):
                previous.pop(ch, None)
                rejected += 1
                continue
            identity = (body['actor'], request['record_id'], name)
            prior = previous.get(ch)
            contiguous = (prior is not None and prior['actor'] == body['actor'] and
                          0 < at-prior['last_observed'] <= .5)
            if contiguous and prior['identity'] == identity:
                if duration not in prior['observed_durations']:
                    prior['observed_durations'].append(duration)
                if current < prior['last_clock']:
                    prior['clock_reversals'] += 1
                prior.update(last_observed=at, last_clock=current, samples=prior['samples']+1)
                prior['last_duration'] = duration
                continue
            run = {'identity': identity, 'actor': body['actor'], 'record_id': request['record_id'],
                   'name': name, 'first_observed': at, 'last_observed': at,
                   'first_clock': current, 'last_clock': current, 'duration': duration,
                   'last_duration': duration, 'observed_durations': [duration], 'clock_reversals': 0,
                   'wrap_field': node.get('wrap_mode_91'), 'samples': 1}
            if contiguous:
                kind = ('loop_record_replaced' if prior['name'] == name == ING else
                        'stand_observed' if prior['name'] == ING and name == END else
                        'idle_after_stand' if prior['name'] == END and name == IDLE else None)
                if kind:
                    transitions.append({'channel': ch, 'kind': kind,
                        'observation_bracket': [prior['last_observed'], at],
                        'previous_record_id': prior['record_id'], 'new_record_id': request['record_id'],
                        'previous_last_clock': prior['last_clock'], 'previous_duration': prior['last_duration'],
                        'new_first_clock': current, 'exact_event_time_known': False})
            runs[str(ch)].append(run)
            previous[ch] = run
    for group in runs.values():
        for run in group:
            del run['identity']
    return {'scope': __doc__, 'runs': {ch: [r for r in rs if r['name'] in (ING, END)] for ch, rs in runs.items()},
            'transitions': transitions, 'rejected_channel_or_row_count': rejected,
            'state_entry_verified': False, 'input_callback_observed': False,
            'natural_end_callback_observed': False, 'game_function_called': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', required=True)
    args = parser.parse_args()
    if not re.fullmatch(r'native_revival_\d{8}T\d{12}Z', args.capture):
        raise ValueError('Expected saved capture stem')
    source = ROOT/'research/runtime_observations'/(args.capture+'.details.jsonl')
    report = analyze(rows(source))
    output = source.with_suffix('.loop-analysis.json')
    report['source'] = str(source.relative_to(ROOT))
    output.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(output), 'runs': {ch: len(r) for ch, r in report['runs'].items()},
                      'transitions': report['transitions']}, indent=2))


if __name__ == '__main__':
    main()
