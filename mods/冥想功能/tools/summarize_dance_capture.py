"""Summarize a closed local dance recording; no live game observation."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from capture_dance_sequence import allowed_names
from probe_running_game import ROOT


def summarize(path):
    path = path.resolve()
    if not path.is_relative_to((ROOT / 'research/runtime_observations').resolve()):
        raise ValueError('Only project recordings are accepted')
    if path.suffix != '.jsonl' or path.stat().st_size > 32 * 1024 * 1024:
        raise ValueError('Recording outside bounds')
    raw = path.read_bytes()
    records = [json.loads(line) for line in raw.splitlines() if line]
    if not records or records[-1].get('event') != 'end':
        raise ValueError('Recording is not closed')
    allowed = allowed_names()
    groups = {}
    for record in records:
        if record.get('event') != 'sample':
            continue
        inventory = record['inventory']
        if not inventory['links_stable']:
            continue
        seen = set()
        for vector in inventory['lists']:
            for player in vector['entries']:
                text = player.get('name', {}).get('text')
                if text not in allowed:
                    continue
                key = (player['id'], text)
                if key in seen:
                    continue
                seen.add(key)
                group = groups.setdefault(key, {'id': key[0], 'name': text,
                    'pair': allowed[text], 'samples': 0, 'first_elapsed': record['elapsed'],
                    'stable_body_samples': 0, 'actors': set(), 'channels': {},
                    'stage_context_samples': 0, 'stage_context_errors': Counter(),
                    'stage_associations': {},
                    'related_objects_first_sample': player.get('related_objects', [])})
                group['samples'] += 1
                group['last_elapsed'] = record['elapsed']
                body = record.get('body_clock', {})
                for related in player.get('related_objects', []):
                    if related.get('field') != '0x1f8':
                        continue
                    if related.get('stage_context_error'):
                        group['stage_context_errors'][related['stage_context_error']] += 1
                    stage = related.get('stage_context')
                    if not stage:
                        continue
                    group['stage_context_samples'] += 1
                    # Retain failed associations as explicit evidence; they must
                    # not be merged into a verified player binding count.
                    issues = []
                    if not stage.get('links_stable'):
                        issues.append('stage_links_changed')
                    if stage.get('sequence_id_298') != player['id']:
                        issues.append('stage_sequence_id_differs')
                    if not body.get('links_stable') or stage.get('actor') != body.get('actor'):
                        issues.append('stage_actor_not_matched_to_stable_body')
                    expected_definition = group['pair']['sequence_name'].rsplit('/', 1)[-1]
                    if stage.get('definition', {}).get('name_1b8') != expected_definition:
                        issues.append('definition_name_differs')
                    descriptor = {k: stage.get(k) for k in ('stage', 'manager', 'actor', 'stage_key_30')}
                    descriptor['definition'] = {k: stage.get('definition', {}).get(k)
                                                for k in ('address', 'rtti', 'name_1b8')}
                    descriptor['bindings'] = stage.get('bindings', [])
                    descriptor['issues'] = issues
                    signature = json.dumps(descriptor, sort_keys=True)
                    association = group['stage_associations'].setdefault(signature,
                        {**descriptor, 'samples': 0, 'first_elapsed': record['elapsed']})
                    association['samples'] += 1
                    association['last_elapsed'] = record['elapsed']
                if not body.get('links_stable'):
                    continue
                group['stable_body_samples'] += 1
                group['actors'].add(body['actor'])
                for channel in body['channels']:
                    out = group['channels'].setdefault(channel['channel'], {'names': Counter(),
                        'exact_body_samples': 0, 'exact_body_record_ids': set()})
                    for node in channel.get('query_chain', []):
                        request = node.get('embedded_request', {})
                        name = request.get('resource_name', {}).get('text')
                        if name:
                            out['names'][name] += 1
                            if name == group['pair']['body']:
                                out['exact_body_samples'] += 1
                                out['exact_body_record_ids'].add(request['record_id'])
                                if 'body_example' not in group:
                                    group['body_example'] = {'elapsed': record['elapsed'],
                                        'channel': channel['channel'], 'native_clock': node}
    for group in groups.values():
        group['actors'] = sorted(group['actors'])
        group['stage_context_errors'] = dict(group['stage_context_errors'])
        group['stage_associations'] = list(group['stage_associations'].values())
        for channel in group['channels'].values():
            channel['names'] = dict(channel['names'])
            channel['exact_body_record_ids'] = sorted(channel['exact_body_record_ids'])
    return {'capture': str(path), 'sha256': hashlib.sha256(raw).hexdigest(),
            'capture_summary': records[-1], 'groups': list(groups.values()),
            'native_mod_playback': False, 'completion_callback_observed': False,
            'scope': 'Stable sampled sequence/body association; historical pointers must not be reused'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('recording', type=Path)
    args = parser.parse_args()
    result = summarize(args.recording)
    output = args.recording.resolve().with_suffix('.association.json')
    output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(output), 'groups': [
        {k: v for k, v in group.items() if k not in ('body_example', 'related_objects_first_sample')}
        for group in result['groups']]}, indent=2))
