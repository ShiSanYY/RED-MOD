"""Read the bounded context of an already observed ClientSequencerStage.

Constructor DD05430 establishes +28 manager and +120/+128 bindings storage;
5941B0 uses binding records of size 0x28. 1EC0E80 reads definition+1B8.
The survey does not reconstruct an invocable request or retain any objects.
"""
import struct


def read_stage_context(reader, game, callback):
    checks = []

    def read(address, count):
        data = reader.read(address, count)
        checks.append((address, data))
        return data

    def pointer(address):
        return struct.unpack('<Q', read(address, 8))[0]

    def kind(address):
        try:
            return reader.rtti(address)
        except (ValueError, OSError, UnicodeError) as exc:
            return {'unresolved': str(exc)}

    callback_type = kind(callback)
    if callback_type.get('type') != '.?AVClientSequencerStage@pa@@' or callback_type.get('subobject_offset') != 0x290:
        raise ValueError('Callback is not the verified stage subobject')
    stage = callback - 0x290
    if pointer(stage) != game[1] + 0x5479528 or pointer(callback) != game[1] + 0x5479760:
        raise ValueError('Stage vtable differs from pinned version')
    if read(stage + 0x15, 1) != b'\0':
        raise ValueError('Stage is already invalid')
    manager = pointer(stage + 0x28)
    manager_type = kind(manager)
    if manager_type.get('type') != '.?AVClientSequencerStageManager@pa@@' or pointer(manager) != game[1] + 0x54b7670:
        raise ValueError('Stage does not belong to the verified manager type')
    actor = pointer(manager + 0x18)
    actor_type = kind(actor)
    if actor_type.get('type') != '.?AVClientChildOnlyInGameActor@pa@@':
        raise ValueError('Stage manager actor type differs')
    definition = pointer(stage + 0x48)
    controller = pointer(stage + 0x58)
    result = {'stage': hex(stage), 'manager': hex(manager), 'manager_rtti': manager_type,
              'actor': hex(actor), 'actor_rtti': actor_type,
              'sequence_id_298': struct.unpack('<I', read(stage + 0x298, 4))[0],
              'stage_key_30': read(stage + 0x30, 8).hex(),
              'definition': {'address': hex(definition)},
              'controller': {'address': hex(controller)}, 'bindings': [],
              'scope': __doc__, 'function_called': False, 'owns_references': False}
    # Raw snapshots are explicitly not stability-checked wholesale: animation
    # and task state legitimately changes. Only association fields are checked.
    result['stage_bytes'] = b''.join(reader.read(stage + offset, min(512, 0x448 - offset))
                                  for offset in range(0, 0x448, 512)).hex()
    if controller:
        result['controller'].update(rtti=kind(controller), prefix=reader.read(controller, 128).hex())
    if definition:
        result['definition'].update(rtti=kind(definition), prefix=reader.read(definition, 0x1c0).hex())
        # Static code hashes a zero-terminated byte string through this field.
        try:
            chars = pointer(definition + 0x1b8)
            raw = reader.read(chars, 240)
            if b'\0' not in raw:
                raise ValueError('Definition name exceeds bound')
            value = raw.split(b'\0', 1)[0]
            if not value or not all(32 <= x < 127 for x in value):
                raise ValueError('Definition name is not bounded ASCII')
            checks.append((chars, value + b'\0'))
            result['definition']['name_1b8'] = value.decode('ascii')
        except (ValueError, OSError, UnicodeError) as exc:
            result['definition']['name_error'] = str(exc)
    vector = pointer(stage + 0x120)
    count = struct.unpack('<I', read(stage + 0x128, 4))[0]
    if count > 16:
        raise ValueError('Stage binding count exceeds budget')
    for index in range(count):
        raw = read(vector + index * 0x28, 0x28)
        target = struct.unpack_from('<Q', raw)[0]
        item = {'index': index, 'bytes': raw.hex(), 'target': hex(target)}
        if target:
            item.update(target_rtti=kind(target), target_prefix=reader.read(target, 0x50).hex())
        result['bindings'].append(item)
    result['links_stable'] = all(reader.read(a, len(v)) == v for a, v in checks)
    return result
