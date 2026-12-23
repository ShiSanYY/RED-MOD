"""Summarize captured reflection member offsets and bounded local state-hash evidence."""
import json,struct,sys,xml.etree.ElementTree as ET
from pathlib import Path
from match_action_name_hashes import name_hash
OUT=Path(__file__).resolve().parents[1]/'research/campfire-update'
pid=int(sys.argv[1]);meta=json.loads((OUT/f'field-gimmick-metadata-{pid}.json').read_text())
fields=[]
for prop in meta['properties']:
    names=[s['text'] for s in prop.get('strings',[]) if s['offset']=='0x30' and s['indirect']]
    if len(names)!=1:continue
    kind=prop['type']['type'];raw=bytes.fromhex(prop['raw'])
    offset=struct.unpack_from('<i',raw,0x70)[0]
    simple='SimpleReflectPropertyBind' in kind
    fields.append({'name':names[0],'offset_candidate':hex(offset) if simple else None,
                   'binding':kind,'direct_simple_member': simple,
                   'property':prop['address']})
states=[]
binary=(OUT/'research/extracted/0008/gamedata/binarygimmickchart__/bin/gimmick_craft_cook_campfire_05.binarygimmick').read_bytes()
for state in ET.parse(OUT/'native-campfire-state-handlers.xml').find('StateHandlerList'):
    for text in (state.tag,state.tag.lower()):
        value=name_hash(text.encode('ascii'));needle=struct.pack('<I',value)
        positions=[];at=binary.find(needle)
        while at>=0 and len(positions)<16:
            positions.append(hex(at));at=binary.find(needle,at+1)
        states.append({'text':text,'hash_candidate':hex(value),'binary_occurrences':positions})
report={'pid':pid,'fields':fields,'states':states,
        'evidence':'Property getter 3d9f80 reads signed offset at property+0x70 and adds it to the root (reflect interface minus 8).',
        'limits':['Only simple-member binding offset interpretation is traced here.',
                  'Computed hashes/byte occurrences alone do not validate initial state injection.',
                  'No game code invoked and no config values written.']}
(OUT/f'field-gimmick-schema-{pid}.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(json.dumps({'fields':[{k:f[k] for k in ('name','offset_candidate','direct_simple_member')} for f in fields], 'states':states}))
