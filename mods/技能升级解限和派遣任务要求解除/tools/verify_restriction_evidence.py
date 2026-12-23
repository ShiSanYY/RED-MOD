"""Offline verification only; no game calls and no game-directory writes."""
from code import ROOT,pe
import json,hashlib,struct
binary=ROOT/'research/binary/CrimsonDesert.exe'
assert hashlib.sha256(binary.read_bytes()).hexdigest()==json.loads((ROOT/'research/host.json').read_text())['sha256']
for rva,expected in [(0x208b070,'44894c24204c89442418'),(0x2b27e90,'48895c2410'),(0xa55ebc,'498b7f284883c708')]:
 assert pe.get_data(rva,len(bytes.fromhex(expected)))==bytes.fromhex(expected)
base=pe.OPTIONAL_HEADER.ImageBase
for vt,name in [(0x54af200,b'.?AVClientKnowledgeActorComponent@pa@@'),(0x5a13200,b'.?AVServerKnowledgeActorComponent@pa@@')]:
 col=struct.unpack('<Q',pe.get_data(vt-8,8))[0]-base
 signature,offset,cd,td,ch,self_rva=struct.unpack('<6I',pe.get_data(col,24))
 assert signature==1 and offset==0 and self_rva==col
 assert pe.get_data(td+16,len(name))==name
targets=json.loads((ROOT/'research/element-fix/auto-targets.json').read_text())
tables=json.loads((ROOT/'research/live-tables.json').read_text())['tables']
knowledge={x['row']:x for x in tables['knowledge']['entries']}
assert len(targets)==174 and len({x[2] for x in targets})==174
for sr,sk,kr,kk,cap,reason,parent in targets:assert knowledge[kr]['key']==kk and len(knowledge[kr]['levels'])==cap
trees=[t for t in tables['tree-0x6c3bd18']['entries'] if t['key']<100]
assert all(struct.unpack_from('<I',bytes.fromhex(t['raw']),0x70)[0]==0 for t in trees)
out={'status':'PASS offline evidence only','targets':174,'levels':sum(t[4] for t in targets),
 'known_abi':{'learning_check':'208b070: component,out,u16 index*,level,u8 reason,empty vector*,u16 total*; return out; zero succeeds',
 'native_request':'2997f90 -> 2b7d890 -> 2b27e90 -> 2aa8880 (protected)',
 'knowledge_transaction':'2aa6a10 calls 208b070 at 2aa6c65'},
 'rtti_vtables':['54af200 client','5a13200 server'],'independent_attribute_nodes_in_retained_character_trees':0,
 'attribute_skill_keys':[t[1] for t in targets if 614<=t[0]<=622],
 'gameplay_verified':False,'field_error_fixed':False,
 'limitations':'Protected intermediate path and F3 effect selection still require in-game verification; native result logging only sees request return, not all asynchronous errors.'}
(ROOT/'research/update-0.3.0/restriction-evidence.json').write_text(json.dumps(out,indent=2))
print('PASS: host hash, hook bytes, client/server RTTI, 174 original caps, attribute-tree scope')
