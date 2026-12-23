"""Opt-in read-only name-chain probe derived from RVA 0x9E30B0.

Never starts the game or changes memory. Candidate names require agreement
between the text hash, cached string hash and sampled published field.
"""
import json
from datetime import datetime, timezone
from probe_running_game import ROOT, Reader, inspect, find_game
from match_action_name_hashes import name_hash


def probe():
    initial = inspect()
    survey = initial.get('actor_survey', {})
    if survey.get('identity') != 'Kliff' or not survey.get('stable'):
        raise ValueError('Requires an already running, stable Kliff actor')
    comps = [c for c in survey['components'] if c['rtti']['type'] == '.?AVClientCharacterControlActorComponent@pa@@']
    if len(comps) != 1: raise ValueError('Ambiguous controller')
    controller = int(comps[0]['address'], 16)
    game = find_game()
    if not game or game[0] != initial['pid']: raise ValueError('Process changed')
    reader = Reader(game[0], int(initial['module_base'], 16), game[2])
    result = {'scope': 'Candidate state names, not callable animations', 'channels': []}
    try:
        actor = int(next(o['address'] for o in initial['objects'] if o['candidate']=='controlled_actor'),16)
        user = int(next(o['address'] for o in initial['objects'] if o['candidate']=='user_actor'),16)
        for channel in (0, 1):
            links = []
            def link(address):
                value = reader.ptr(address)
                links.append((address, value))
                return value
            if reader.ptr(user+0xd8) != actor: raise ValueError('Actor replaced')
            control_member = link(controller+0xe8)
            holder = link(control_member+0x88)
            slot = link(holder+0x88+channel*8)
            state = link(slot+8)
            string = link(state+0x18)
            buffer = link(string)
            raw = reader.read(buffer, 240)
            if b'\0' not in raw: raise ValueError('Name exceeds 239 bytes')
            name = raw.split(b'\0',1)[0]
            if not name or any(c<32 or c>126 for c in name): raise ValueError('Not a printable ASCII name')
            cached = int.from_bytes(reader.read(string+0xc,4),'little')
            published = int.from_bytes(reader.read(control_member+0xdc+channel*4,4),'little')
            computed = name_hash(name)
            stable = all(reader.ptr(a)==v for a,v in links) and reader.ptr(user+0xd8)==actor
            stable = stable and reader.read(buffer,len(name)+1)==name+b'\0'
            stable = stable and int.from_bytes(reader.read(control_member+0xdc+channel*4,4),'little')==published
            result['channels'].append({'channel':channel,'name':name.decode('ascii'),
                'cached':hex(cached),'published':hex(published),'computed':hex(computed),
                'stable':stable,'three_way_agreement':stable and cached==published==computed})
        result['bytes_read']=reader.bytes_read
    finally:
        reader.close()
    return result


if __name__ == '__main__':
    result = probe()
    result['utc'] = datetime.now(timezone.utc).isoformat()
    folder = ROOT/'research/runtime_observations'
    folder.mkdir(exist_ok=True)
    path = folder/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'_action_names.json')
    path.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))
