from pathlib import Path
import json,struct,hashlib
ROOT=Path(__file__).resolve().parents[1];d=ROOT/'research/f3-selection'
load=lambda n:json.loads((d/n).read_text())
u=lambda b,o,f:struct.unpack_from('<'+f,b,o)[0]
r=load('reserve-live.json')['tables'][0];h=bytes.fromhex(r['head']);assert u(h,8,'I')==28 and u(h,0xaa,'H')==19
s=next(x for x in r['entries'] if x['row']==19);assert s['key']==1000012 and u(bytes.fromhex(s['raw']),0x70,'I')==5
assert load('element-options.json')['rows']==[[30894,65535]]+[[30895+i,9198+i] for i in range(4)]
g=load('condition-graph.json');cs=load('conditions.json')[0];assert cs['count']==10785
for i,c in enumerate(cs['entries']):
 assert c['row']==9198+i and u(bytes.fromhex(c['raw']),0,'I')==0xf68ba+i
 n=g[c['object']];assert n['type']['vtable_rva']=='0x58aa900';b=bytes.fromhex(n['raw'])
 l=g[hex(u(b,8,'Q'))];r=g[hex(u(b,16,'Q'))];lb=bytes.fromhex(l['raw']);rb=bytes.fromhex(r['raw'])
 assert l['type']['vtable_rva']=='0x584abd8' and r['type']['vtable_rva']=='0x584f1f8'
 assert u(lb,0x10,'Q')==0 and u(lb,0x18,'H')==4883+i and u(lb,0x1c,'I')==1 and lb[0x20]==0
 assert u(rb,0x18,'I')==0x983475f8
record={'status':'offline identity evidence passed; gameplay pending','edits':4,'scope':'ElementalSelectSlot four conditional options; no knowledge/quest writes', 'evidence':{n:hashlib.sha256((d/n).read_bytes()).hexdigest() for n in ['reserve-live.json','element-options.json','conditions.json','condition-graph.json']}}
(d/'VERIFICATION.json').write_text(json.dumps(record,indent=2));print('PASS: all four original slot and condition identities match captured game data')
