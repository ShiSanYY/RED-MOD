"""Bounded read-only current equipment/attachment inventory. No game calls."""
import json
import struct
from datetime import datetime, timezone
from probe_playback_clock import open_session
from probe_running_game import ROOT, Reader


def main():
    game, anchor = open_session()
    reader = Reader(*game[:3])
    links = []
    def ptr(at):
        value = reader.ptr(at); links.append((at, value)); return value
    def kind(at):
        try: return reader.rtti(at)
        except (OSError, ValueError, UnicodeError): return None
    def indexed_name(key):
        pool = ptr(game[1] + 0x6b4ed70)
        limit = int.from_bytes(reader.read(pool + 0x54, 4), 'little')
        if not 0 < limit <= 0x30000 or not 0 <= key < limit: return None
        names = ptr(pool + 0x58); item = reader.read(names + key * 16, 16)
        chars, hash_value, length = struct.unpack_from('<QIH', item)
        if not 0 < length < 240: return None
        raw = reader.read(chars, length + 1)
        if raw[-1] or any(c < 32 or c > 126 for c in raw[:-1]): return None
        if reader.read(names + key * 16, 16) != item: return None
        return {'text': raw[:-1].decode('ascii'), 'hash': hex(hash_value)}
    try:
        world = ptr(game[1] + anchor); manager = ptr(world + 0x30)
        user = ptr(manager + 0x58); actor = ptr(user + 0xd8); table = ptr(actor + 0x68)
        equip = ptr(table + 0x38); control = ptr(table + 0x40)
        if kind(equip)['type'] != '.?AVClientEquipSlotActorComponent@pa@@':
            raise ValueError('Wrong equipment component')
        if ptr(equip + 8) != actor: raise ValueError('Foreign equipment')
        catalog = ptr(equip + 0x90); items = ptr(catalog + 8)
        count_raw = reader.read(catalog + 0x10, 4); count = int.from_bytes(count_raw, 'little')
        if count > 64: raise ValueError('Equipment count exceeds bound')
        slots = []
        for i in range(count):
            raw = reader.read(items + i * 0xd0, 0xd0)
            slots.append({'index': i, 'item_key': int.from_bytes(raw[8:10], 'little'),
                          'visual_key': int.from_bytes(raw[0x90:0x92], 'little'),
                          'slot_key': int.from_bytes(raw[0xc8:0xca], 'little'), 'raw': raw.hex()})
        member = ptr(control + 0x130); owner = ptr(member); state = ptr(owner + 8)
        attachment_map = ptr(state + 0x78); rows = ptr(attachment_map + 0x58)
        nraw = reader.read(attachment_map + 0x60, 4); n = int.from_bytes(nraw, 'little')
        if n > 64: raise ValueError('Attachment count exceeds bound')
        attachments = []
        for i in range(n):
            pair = reader.read(rows + i * 16, 16); key, _, value = struct.unpack('<IIQ', pair)
            raw = reader.read(value, 0x98)
            refs = []
            for off in range(0, 0x90, 8):
                candidate = struct.unpack_from('<Q', raw, off)[0]
                if not 0x10000 <= candidate < 0x800000000000: continue
                type_info = kind(candidate)
                if type_info: refs.append({'offset': hex(off), 'address': hex(candidate), 'type': type_info})
            name = indexed_name(key)
            record = {'key': hex(key), 'name': name, 'address': hex(value), 'raw': raw.hex(), 'typed_refs': refs}
            if name and name['text'] in ('CD_MainWeapon_Sword_R','CD_MainWeapon_Sword_IN_R',
                'CD_TwoHandWeapon_Sword','CD_TwoHandWeapon_Sword_IN','CD_MainWeapon_Shield_L','CD_Lantern','CD_Lantern_Ring'):
                scene_sub = struct.unpack_from('<Q',raw,0x30)[0]
                live_ref = struct.unpack_from('<Q',raw,0x28)[0]
                if live_ref:
                    live_sub = ptr(live_ref+8)
                    if live_sub and reader.read(live_sub+0x15,1)==b'\0':
                        live = live_sub-0x28
                        entity_ref=ptr(live+0x60);entity_sub=ptr(entity_ref+8);entity=entity_sub-0x28
                        record['live_model']={'component':hex(live),'component_type':kind(live),
                            'component_prefix':reader.read(live,48).hex(),
                            'entity':hex(entity),'entity_type':kind(entity),
                            'local_transform':reader.read(entity+0x1cc,44).hex(),
                            'inherit_flags':reader.read(entity+0x1a0,3).hex(),
                            'parent_ref':hex(reader.ptr(entity+0x80)),
                            'fields':{hex(o):reader.read(entity+o,32).hex() for o in (0xe0,0x200,0x230)}}
                        render_parameters=ptr(live+0xb8)
                        record['live_model'].update(render_parameters=hex(render_parameters),
                            render_mask=int.from_bytes(reader.read(render_parameters+0x158,4),'little'),
                            sockets=reader.read(entity+0x258,8).hex())
                        render=ptr(live+0x1c0);render_state=ptr(render+0x1c0)
                        record['live_model'].update(render=hex(render),render_state=hex(render_state),
                            render_flags=int.from_bytes(reader.read(render_state+0x1f8,4),'little'))
                if name['text']=='CD_Lantern' and 'live_model' in record:
                    components=ptr(entity+0x210)
                    component_count=int.from_bytes(reader.read(entity+0x218,4),'little')
                    if not 0<=component_count<=8:raise ValueError('Lamp component count bound')
                    record['lamp_components']=[]
                    for ci in range(component_count):
                        cr=reader.read(components+ci*8,8)
                        candidates=[]
                        for co in (0,):
                            ca=struct.unpack_from('<Q',cr,co)[0]
                            if not 0x10000<=ca<0x800000000000:continue
                            try:
                                candidates.append({'offset':co,'address':hex(ca),'type':kind(ca),
                                    'prefix':reader.read(ca,112).hex()})
                            except (OSError,ValueError):pass
                        record['lamp_components'].append({'raw':cr.hex(),'candidates':candidates})
                if scene_sub:
                    scene = scene_sub - 0x28
                    detail = {'scene':hex(scene), 'type':kind(scene), 'local_transform':reader.read(scene+0x1cc,44).hex(),
                              'inherit_flags':reader.read(scene+0x1a0,3).hex(), 'fields':[]}
                    for off in (0x50,0x58,0x80,0xe8,0x200,0x208,0x210,0x220):
                        candidate=reader.ptr(scene+off)
                        field={'offset':hex(off),'value':hex(candidate)}
                        if 0x10000<=candidate<0x800000000000:
                            try: field.update(type=kind(candidate),prefix=reader.read(candidate,64).hex())
                            except (OSError,ValueError): pass
                        detail['fields'].append(field)
                    record['scene_detail']=detail
            attachments.append(record)
        stable = all(reader.ptr(at) == value for at,value in links)
        stable = stable and reader.read(catalog + 0x10, 4) == count_raw and reader.read(attachment_map + 0x60, 4) == nraw
        out = {'pid': game[0], 'read_only': True, 'actor': hex(actor), 'equipment': hex(equip),
               'model_state': hex(state), 'attachment_map': hex(attachment_map), 'slots': slots,
               'attachments': attachments, 'stable_links': stable, 'bytes_read': reader.bytes_read,
               'model_state_object':hex(state-0x28),
               'model_state_vtable':hex(reader.ptr(state-0x28)-game[1]),
               'model_state_root_ref':hex(reader.ptr(state-0x28+0x60))}
    finally:
        reader.close()
    path = ROOT / 'research/runtime_observations' / ('equipment_models_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
    path.write_text(json.dumps(out, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(path), 'pid':game[0], 'stable':stable,
                      'attachments':[{'key':x['key'],'name':x['name'],'live':x.get('live_model')} for x in attachments if 'scene_detail' in x]}, indent=2))


if __name__ == '__main__': main()
