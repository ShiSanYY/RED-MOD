"""Pure, fail-closed planner: fill open slots; preserve every other byte."""
import struct, copy

REQUESTS={0:(3381,),13:(3381,),4:(3370,3386)}

def plan_with_armor_unlock(snapshot):
    """Only the exact armor with saved native witch 0->2 evidence is supported."""
    projected=copy.deepcopy(snapshot);unlocks=[]
    if snapshot['differences']:raise ValueError('Client/server equipment disagreement')
    for realm in ('server','client'):
        armor=[i for i in projected[realm]['items'] if i['tag']==4]
        if len(armor)!=1:raise ValueError('Ambiguous armor')
        item=armor[0]
        if item['unlocked']>=2:continue
        if item['unlocked']!=0 or item['row']!=5433 or item.get('key')!='Mercenary_Leather_Armor':
            raise ValueError('Armor opening lacks independent native/witch evidence')
        sockets=bytes.fromhex(item['sockets'])
        if any(struct.unpack_from('<HHB',sockets,n*6)!=(65535,0,255) for n in range(5)):
            raise ValueError('Unexpected closed armor socket content')
        raw=bytearray.fromhex(item['raw']);raw[0x70]=2;item['raw']=raw.hex();item['unlocked']=2
        unlocks.append(dict(kind='unlock_count',realm=realm,tag=4,instance=item['instance'],item_address=item['address'],
                            address=hex(int(item['address'],16)+0x70),before='00',after='02'))
    # Populate records first and publish the opened count last; no vector growth.
    return plan(projected)+unlocks

def plan(snapshot):
    if snapshot['differences']:raise ValueError('Client/server equipment disagreement')
    output=[]
    for realm in ('server','client'):
        items=snapshot[realm]['items']
        if sorted(i['tag'] for i in items)!=[0,4,13]:raise ValueError('Targets missing or duplicated')
        for item in items:
            if item['location']!='bag':raise ValueError('Unequip all three selected items first')
            raw=bytes.fromhex(item['raw']);sockets=bytes.fromhex(item['sockets'])
            if len(raw)!=0xc8 or len(sockets)!=30:raise ValueError('Unexpected item size')
            if struct.unpack_from('<q',raw,0x10)[0]!=1:raise ValueError('Expected a single equipment item')
            if struct.unpack_from('<Q',raw)[0]!=item['instance'] or struct.unpack_from('<H',raw,8)[0]!=item['row']:raise ValueError('Identity mismatch')
            if not 0<=item['unlocked']<=5 or raw[0x70]!=item['unlocked']:raise ValueError('Invalid unlocked count')
            entries=[struct.unpack_from('<HHB',sockets,i*6) for i in range(5)]
            needed=[g for g in REQUESTS[item['tag']] if not any(e[0]==g for e in entries[:item['unlocked']])]
            free=[i for i,e in enumerate(entries[:item['unlocked']]) if e[0] in (0,65535)]
            if len(free)<len(needed):raise ValueError('Insufficient open empty slots; use the witch to open slots first')
            for index,gear in zip(free,needed):
                definition=snapshot['gear_definitions'].get(gear,snapshot['gear_definitions'].get(str(gear)))
                if not definition:raise ValueError('Unverified gear definition')
                before=sockets[index*6:index*6+5]
                after=struct.pack('<HHB',gear,definition['endurance'],index)
                output.append(dict(realm=realm,tag=item['tag'],instance=item['instance'],item_address=item['address'],socket_base=item['socket_address'],slot=index,gear=gear,address=hex(int(item['socket_address'],16)+index*6),before=before.hex(),after=after.hex()))
    # Reject aliases across unrelated gear records rather than silently deduplicate.
    ranges=[(int(p['address'],16),int(p['address'],16)+5) for p in output]
    if any(a<d and c<b for i,(a,b) in enumerate(ranges) for c,d in ranges[i+1:]):raise ValueError('Overlapping target records')
    return output
