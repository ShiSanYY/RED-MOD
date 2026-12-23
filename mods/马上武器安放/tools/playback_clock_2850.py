"""Bounded read-only resolution of the player used by 7ECE4D/2DACA30."""
import json
import struct
from datetime import datetime, timezone
from probe_running_game import ROOT, Reader, inspect, find_game
from capture_revival_state import frame
from match_action_name_hashes import name_hash


def open_session():
    initial = inspect(); game = find_game()
    if not game or game[0] != initial.get('pid') or initial.get('actor_survey',{}).get('identity') != 'Kliff':
        raise ValueError('Current Kliff required')
    scan = json.loads((ROOT/'research/runtime_candidate_scan.json').read_text())
    anchors = {int(p['hits'][0]['global_pointer_rva'],16) for p in scan['patterns']
               if p['role']=='WorldSystem' and len(p['hits'])==1}
    if len(anchors)!=1: raise ValueError('Ambiguous anchor')
    return game, anchors.pop()


def observe_clock(game, anchor, ui_candidate=False):
    reader = Reader(*game[:3]); links = []; identity_checks=[]
    def ptr(address):
        value=reader.ptr(address); links.append((address,value)); return value
    def kind(address):
        try: return reader.rtti(address)
        except (OSError,ValueError,UnicodeError) as exc: return {'unresolved':str(exc)}
    def resource_name(address):
        # 9D7CF0 passes resource+18 to 3A81B0. The latter reads a wrapper's
        # string pointer and cached length/hash. Reproduce reads only, never
        # invoke its lazy-cache writes or treat the hash as a unique identity.
        try:
            wrapper=ptr(address+0x18); chars=ptr(wrapper)
            cached=reader.read(wrapper+8,8)
            length,key=struct.unpack('<II',cached)
            raw=reader.read(chars,240)
            if b'\0' not in raw: raise ValueError('Name exceeds read limit')
            value=raw.split(b'\0',1)[0]
            if not value or not all(32<=x<127 for x in value): raise ValueError('Name is not bounded ASCII')
            identity_checks.extend(((wrapper+8,cached),(chars,value+b'\0')))
            return {'text':value.decode('ascii'),'cached_length':length,'cached_hash':hex(key),
                    'length_matches':length==len(value), 'hash_matches':key==name_hash(value)}
        except (OSError,ValueError,UnicodeError) as exc:
            return {'unresolved':str(exc)}
    try:
        before=frame(reader,game[1],anchor,ui_candidate)
        if not before['stable']: raise ValueError('Unstable actor')
        controller=int(before['controller'],16)
        member=ptr(controller+0x130); owner=ptr(member); state=ptr(owner+8)
        reference=ptr(state+0x50); subobject=ptr(reference+8)
        flag=reader.read(subobject+0x15,1)
        if flag!=b'\0': raise ValueError('Inactive referenced object')
        complete=subobject-0x28; player=ptr(complete+0x200)
        direct=ptr(player+0x1d8); indirect=ptr(player+0x1c8)
        channels=[]
        for channel in (0,1):
            record=reader.read(direct+channel*0x98,0x98)
            item={'channel':channel,'record':record.hex(),
                  'signed_tag':struct.unpack_from('<b',record)[0],
                  'name_key_10':struct.unpack_from('<I',record,0x10)[0],
                  'record_id_90':struct.unpack_from('<I',record,0x90)[0],
                  'resource_reference_18':hex(struct.unpack_from('<Q',record,0x18)[0]),
                  'time_candidates':{hex(o):struct.unpack_from('<f',record,o)[0] for o in (0x2c,0x30,0x34,0x38)}}
            if indirect:
                holder=ptr(indirect+channel*0x20+8)
                if holder:
                    clock=ptr(holder+0x38)
                    if clock:
                        vtable=ptr(clock); target=ptr(vtable+0x38)
                        item.update(clock=hex(clock),clock_rtti=kind(clock))
                        if game[1]<=target<game[1]+game[2]:
                            item['query_rva']=hex(target-game[1]); item['query_prefix']=reader.read(target,16).hex()
                        chain=[]; seen=set()
                        for depth in range(4):
                            if clock in seen: raise ValueError('Clock delegation cycle')
                            seen.add(clock)
                            table=ptr(clock); target=ptr(table+0x38); rva=target-game[1]
                            node={'address':hex(clock),'query_rva':hex(rva),'vtable_rva':hex(table-game[1])}
                            chain.append(node)
                            if rva==0x2d9ad90:
                                embedded=reader.read(clock+0x50,0x98)
                                identity_checks.extend(((clock+0x50,embedded[:1]),
                                                        (clock+0xe0,embedded[0x90:0x94])))
                                embedded_resource=ptr(clock+0x68)
                                identity_checks.append((clock+0x68,embedded[0x18:0x20]))
                                node['embedded_request']={'bytes':embedded.hex(),
                                    'record_id':struct.unpack_from('<I',embedded,0x90)[0],
                                    'resource':hex(embedded_resource)}
                                if embedded_resource:
                                    node['embedded_request']['resource_rtti']=kind(embedded_resource)
                                    node['embedded_request']['resource_bytes']=reader.read(embedded_resource,0xa0).hex()
                                    node['embedded_request']['resource_name']=resource_name(embedded_resource)
                                raw=reader.read(clock+0xf0,0x22)
                                node['query_fields']={hex(off):struct.unpack_from('<f',raw,off-0xf0)[0]
                                                      for off in (0xf0,0xfc,0x100,0x104)}
                                node['flag_111']=raw[0x21]
                                source=ptr(clock+0x120)
                                if source:
                                    resource=ptr(source+0x28)
                                    node['source']={'address':hex(source),'resource':hex(resource)}
                                    if resource:
                                        node['source']['resource_rtti']=kind(resource)
                                        node['source']['resource_bytes']=reader.read(resource,0xa0).hex()
                                node['wrap_mode_91']=reader.read(clock+0x91,1)[0]
                                callback_owner=ptr(clock+0x18)
                                if callback_owner:
                                    callback=ptr(callback_owner+0x48)
                                    node['end_callback']={'owner':hex(callback_owner),'address':hex(callback),
                                        'rva':hex(callback-game[1]) if game[1]<=callback<game[1]+game[2] else None,
                                        'context':hex(ptr(callback_owner+0x40)),
                                        'channel_50':reader.read(clock+0x50,1)[0],
                                        'argument_110':reader.read(clock+0x110,1)[0]}
                                break
                            if rva!=0x2d94fc0: break
                            clock=ptr(clock+0x98)
                            if not clock: break
                        item['query_chain']=chain
            channels.append(item)
        after=frame(reader,game[1],anchor,ui_candidate)
        stable=(after['stable'] and before['actor']==after['actor'] and before['controller']==after['controller']
                and reader.read(subobject+0x15,1)==flag and all(reader.ptr(a)==v for a,v in links)
                and all(reader.read(a,len(value))==value for a,value in identity_checks))
        report={'pid':game[0],'actor':before['actor'],'controller':hex(controller),
                'actor_source':before['actor_source'],
                'object':hex(complete),'object_rtti':kind(complete),'player':hex(player),'player_rtti':kind(player),
                'direct_records':hex(direct),'channels':channels,'links_stable':stable,'bytes_read':reader.bytes_read,
                'time_values_atomic':False,'debugger_started':False,'function_called':False}
    finally: reader.close()
    return report


def main():
    report=observe_clock(*open_session())
    path=ROOT/'research/runtime_observations'/('playback_clock_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'output':str(path),**report},indent=2))
    if not report['links_stable']: raise ValueError('Links changed; discard association')


if __name__=='__main__': main()
