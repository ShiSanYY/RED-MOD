from pathlib import Path
import pefile,struct,json,collections
M=Path(__file__).resolve().parents[1];O=M/'research/fade-blend-0.2.7'
pe=pefile.PE('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe',fast_load=True)
base=pe.OPTIONAL_HEADER.ImageBase
print('BLEND VTABLE',[(hex(i),hex(struct.unpack('<Q',pe.get_data(0x5a49de0+i,8))[0]-base)) for i in range(0,0x98,8)])
print('HOLDER VTABLE',[(hex(i),hex(struct.unpack('<Q',pe.get_data(0x5a49e68+i,8))[0]-base)) for i in range(0,0x80,8)])
if (O/'LIVE-GRAPH.json').exists():
 g=json.loads((O/'LIVE-GRAPH.json').read_text());b=bytes.fromhex(g['holder_bytes'])
 print('HOLDER DATA',[(hex(i),hex(struct.unpack_from('<I',b,i)[0]),round(struct.unpack_from('<f',b,i)[0],5)) for i in range(0x28,0xa0,4)])
r=json.loads((O/'TRANSITIONS.json').read_text())
for t in r['transitions'][:12]:
 print('\n',round(t['t'],3),t['name'].split('/')[-1])
 for n in t['channel']['query_chain']:
  b=bytes.fromhex(n['raw_200']);print(n['vtable_rva'],'floats',[(hex(i),round(struct.unpack_from('<f',b,i)[0],5)) for i in range(0x50,0xe0,4) if .000001<abs(struct.unpack_from('<f',b,i)[0])<10])
  print('children',[(x['offset'],x['address'],x['query_rva']) for x in n.get('adjacent_children',[])])
