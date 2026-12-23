"""Read bounded event prefixes from the pinned project revival .paseqc.

This is a partial decoder of observed reflection framing, not a general file
loader. It checks absolute payload offsets and embedded field schemas, decodes
only key/targets/times plus input strings or skill key, and leaves later fields
uninterpreted. No game access, calls, or changes to source resources.
"""
import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Cursor:
    def __init__(self, data, at=0):
        self.data, self.at = data, at

    def read(self, n):
        if n < 0 or self.at + n > len(self.data):
            raise ValueError('Truncated event prefix')
        raw = self.data[self.at:self.at + n]
        self.at += n
        return raw

    def number(self, fmt):
        return struct.unpack(fmt, self.read(struct.calcsize(fmt)))[0]

    def string(self):
        size = self.number('<I')
        if size > 256:
            raise ValueError('String exceeds prefix decoder bound')
        return self.read(size).decode('ascii')


def schemas(data):
    if data[:4] != bytes.fromhex('ffff0400'):
        raise ValueError('Unexpected reflection format')
    c = Cursor(data, 18)
    count = c.number('<H')
    if not 0 < count <= 128:
        raise ValueError('Schema count out of bounds')
    types = []
    for _ in range(count):
        name = c.string()
        count_fields = c.number('<H')
        if count_fields > 128:
            raise ValueError('Too many fields')
        fields = []
        for _ in range(count_fields):
            fields.append((c.string(), c.string(), c.read(8).hex()))
        types.append({'name': name, 'fields': fields})
    return types, c.at


def prefix(data, at, types):
    c = Cursor(data, at)
    size = c.number('<H')
    if size not in (1, 2):
        raise ValueError('Unrecognized field-mask width')
    mask = int.from_bytes(c.read(size), 'little')
    index = c.number('<H')
    kind = types[index]
    expected = {'GameData_TimelineEvent_Control_Input': ('_endInputAction', 'staticstringA'),
                'GameData_TimelineEvent_ApplySkill': ('_skillKey', 'SkillKey')}
    if kind['name'] not in expected:
        raise ValueError('Not one of the two bounded event types')
    framing_flag = c.number('<B')
    object_id = c.number('<Q')
    target = c.number('<I')
    if framing_flag != 0 or target != c.at:
        raise ValueError('Absolute object payload offset does not match')
    reserved = c.number('<I')
    if reserved != 0 or mask >> len(kind['fields']):
        raise ValueError('Unexpected framing or field mask')
    required = [('_key', 'SequencerGamePlayDataEventKey'),
                ('_targetActorNodeIdList', 'uint32'), ('_startTimePiece', 'int32'),
                ('_endTimePiece', 'int32'), expected[kind['name']]]
    if [tuple(x[:2]) for x in kind['fields'][:5]] != required:
        raise ValueError('Embedded event schema differs')
    fields = {}
    for i, (name, field_type) in enumerate(required):
        if not mask & (1 << i):
            continue
        start = c.at
        if i == 1:
            # Only this observed uncompressed vector encoding is accepted.
            if c.number('<B') != 0:
                raise ValueError('Unknown vector encoding')
            count = c.number('<I')
            if count > 16:
                raise ValueError('Too many event targets')
            value = [c.number('<I') for _ in range(count)]
        elif field_type == 'staticstringA':
            value = c.string()
        else:
            value = c.number('<i' if field_type == 'int32' else '<I')
        fields[name] = {'at': hex(start), 'end': hex(c.at), 'value': value}
    return {'frame_offset': hex(at), 'type_index': index, 'type': kind['name'],
            'field_mask': hex(mask), 'object_id': object_id, 'payload_offset': hex(target),
            'fields': fields, 'prefix_end': hex(c.at), 'later_fields_decoded': False}


def decode(data):
    types, end = schemas(data)
    found = []
    for at in range(end, len(data) - 24):
        try:
            item = prefix(data, at, types)
        except (ValueError, IndexError, UnicodeError):
            continue
        found.append(item)
    return {'schemas_end': hex(end), 'schema_types': [t['name'] for t in types],
            'event_prefixes': found}


def main():
    p = ROOT / 'research/extracted/0014/sequencer/binary__/stageseq/contents/revivepoint/cd_seq_meditation_revivepoint_00.paseqc'
    b = p.read_bytes()
    old = json.loads((ROOT / 'research/revival_sequence_strings.json').read_text())
    expected = next(x['sha256'] for x in old['files'] if Path(x['file']).name == p.name)
    if hashlib.sha256(b).hexdigest() != expected:
        raise ValueError('Pinned resource copy changed')
    report = {'source': str(p.relative_to(ROOT)), 'sha256': expected,
              'scope': __doc__, **decode(b)}
    out = ROOT / 'research/revival_input_event_prefixes_91.json'
    out.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
