"""Check the five actual skill-learned sequence resources, project copies only."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    pairs = json.loads((ROOT / 'research/dance_pair_catalog.json').read_text())['pairs']
    records = []
    for index, pair in enumerate(pairs):
        suffix = '' if index == 0 else f'_{index:02}'
        stem = 'baseseq/contents/cd_seq_skill_learned_sword' + suffix
        files = []
        for ext in ('paseq', 'paseqc', 'pastage'):
            relative = 'research/extracted/0014/sequencer/binary__/' + stem + '.' + ext
            data = (ROOT / relative).read_bytes()
            body_offset = data.find(pair['body'].encode('ascii'))
            if ext in ('paseq', 'paseqc') and body_offset < 0:
                raise ValueError(f'Expected paired body missing: {relative}')
            camera = data.find(b'CameraSelectorEventData')
            if ext == 'paseq' and camera < 0:
                raise ValueError(f'Camera event missing: {relative}')
            files.append({'file': relative, 'bytes': len(data),
                'sha256': hashlib.sha256(data).hexdigest(),
                'body_path_offset': body_offset if body_offset >= 0 else None,
                'camera_selector_name_offset': camera if camera >= 0 else None,
                'contains_input_control_event_name': b'Control_Input' in data,
                'contains_equipment_event_name': b'EquipmentInOut' in data,
                'contains_apply_skill_event_name': b'ApplySkill' in data})
        records.append({'variant': index, 'body': pair['body'],
            'standalone_camera_sequence': pair['camera_sequence'],
            'gameplay_sequence_stem': stem,
            'observed_name_candidate': 'binarydev__/' + stem,
            'files': files,
            'native_independent_playback_verified': False})
    report = {'scope': 'Exact body references and camera event names, not a decoded event graph or proof of identical camera curves. Only variant 00 name has been observed live.',
              'pairs': records}
    path = ROOT / 'research/gameplay_dance_catalog.json'
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(path), 'validated_pairs': len(records)}))


if __name__ == '__main__':
    main()
