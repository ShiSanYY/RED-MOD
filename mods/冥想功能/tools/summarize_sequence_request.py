"""Associate closed original-request and stage/body captures; no live reads."""
import argparse
import hashlib
import json
import struct
from pathlib import Path
from probe_running_game import ROOT


def bind_matches(event, stages):
    if event.get('bindings_read') is not True:
        return {'captured': False, 'all_matched': False, 'reason': 'No valid synchronous binding capture'}
    count = event.get('binding_count')
    if not isinstance(count, int) or not 0 <= count <= 8:
        raise ValueError('Binding count exceeds observer bounds')
    raw = bytes.fromhex(event['binding_records'])
    if len(raw) != count * 12:
        raise ValueError('Binding record length differs')
    entries = []
    for index in range(count):
        slot, actor, kind, flag09, flag0a = struct.unpack_from('<IIBBB', raw, index * 12)
        matches = []
        for stage in stages:
            for binding in stage['bindings']:
                prefix = bytes.fromhex(binding.get('target_prefix', ''))
                actual = bytes.fromhex(binding['bytes'])
                if len(prefix) < 0x34 or len(actual) < 13:
                    continue
                if (struct.unpack_from('<I', prefix, 0x30)[0] == slot
                        and struct.unpack_from('<I', actual, 8)[0] == actor and actual[12] == kind):
                    matches.append({'stage': stage['stage'], 'binding_index': binding['index'],
                                    'target_type': binding['target_rtti']['type']})
        entries.append({'slot': hex(slot), 'actor': hex(actor), 'type': kind,
                        'flag09': flag09, 'flag0a': flag0a, 'matches': matches,
                        'unique_match': len(matches) == 1})
    return {'captured': True, 'entries': entries,
            'all_matched': bool(entries) and all(e['unique_match'] for e in entries),
            'padding_0b_ignored': True}


def summarize(request_path, association_path):
    request_path, association_path = request_path.resolve(), association_path.resolve()
    if not request_path.is_relative_to((ROOT / 'build').resolve()) or not association_path.is_relative_to((ROOT / 'research/runtime_observations').resolve()):
        raise ValueError('Only project evidence is accepted')
    if request_path.stat().st_size > 65536 or association_path.stat().st_size > 2 * 1024 * 1024:
        raise ValueError('Evidence exceeds bounds')
    raw = request_path.read_bytes()
    saved = json.loads(raw)
    association = json.loads(association_path.read_bytes())
    if saved['pid'] != association['capture_summary']['pid']:
        raise ValueError('Captures belong to different processes')
    linked = []
    for event in map(json.loads, saved['native_log'].splitlines()):
        if event.get('event') != 'native_request_observed':
            continue
        request = bytes.fromhex(event['before'])
        if len(request) != 0x70:
            raise ValueError('Native request size differs')
        stage_key = struct.unpack_from('<Q', request, 8)[0]
        found = []
        for group in association['groups']:
            for stage in group.get('stage_associations', []):
                if stage['issues'] or stage['manager'] != event['manager'] or stage['actor'] != event['actor']:
                    continue
                if int.from_bytes(bytes.fromhex(stage['stage_key_30']), 'little') == stage_key:
                    found.append({'sequence_id': group['id'], 'sequence': group['name'],
                                  'stage': stage['stage'], 'stage_samples': stage['samples'],
                                  'definition': stage['definition'], 'bindings': stage['bindings'],
                                  'body_channels': group['channels']})
        decoded = {'actor_key_00': hex(struct.unpack_from('<I', request)[0]),
                   'stage_key_08': hex(stage_key), 'stage_type_10': request[0x10],
                   'definition_category_11': request[0x11],
                   'definition_key_18': hex(struct.unpack_from('<Q', request, 0x18)[0]),
                   'name_hash_20': hex(struct.unpack_from('<I', request, 0x20)[0]),
                   'position_28': struct.unpack_from('<3f', request, 0x28),
                   'angle_34': struct.unpack_from('<f', request, 0x34)[0],
                   'scope': 'Partial field interpretation from callers and initializer; remaining bytes are not a replay recipe'}
        linked.append({'observed_request': event, 'decoded_fields': decoded,
                       'matching_stages': found, 'unique_stage_match': len(found) == 1,
                       'binding_association': bind_matches(event, found)})
    return {'request_capture': str(request_path), 'request_sha256': hashlib.sha256(raw).hexdigest(),
            'stage_association': str(association_path), 'pid': saved['pid'], 'requests': linked,
            'independent_full_playback_verified': False, 'natural_end_callback_observed': False,
            'scope': 'Association of original game behavior; no old pointer is authorized for reuse'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request_report', type=Path)
    parser.add_argument('association_report', type=Path)
    args = parser.parse_args()
    result = summarize(args.request_report, args.association_report)
    output = args.request_report.resolve().with_suffix('.association.json')
    output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(output), 'requests': [
        {'decoded_fields': item['decoded_fields'], 'unique_stage_match': item['unique_stage_match'],
         'binding_association': item['binding_association']}
        for item in result['requests']]}, indent=2))
