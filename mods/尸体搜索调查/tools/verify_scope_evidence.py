"""Validate the saved failure independently of the implementation's offsets."""
from pathlib import Path
import re,json,hashlib
MOD=Path(__file__).resolve().parents[1]
log=MOD/'research/failure-0.2.1/FanZhao-31692.log'
text=log.read_text('utf8');lines=text.splitlines();samples=[]
assert 'ready_0.2.1_build2976_diagnostic' in text
for i,line in enumerate(lines):
 if 'scope_rejected_reason' not in line:continue
 assert 'value=6 ' in line
 fields=dict(re.findall(r'(\w+)=([0-9a-f]+)',lines[i+1]))
 pub=dict(re.findall(r'(\w+)=([^ ]+)',lines[i+2]));src=dict(re.findall(r'(\w+)=([^ ]+)',lines[i+3]))
 v={k:int(n,16) for k,n in fields.items()}
 assert pub['name']=='upperaction/1_pc/1_phm/basic_upper'
 assert src['name']=='upperaction/1_pc/1_phm/basic_upper_interactive'
 assert v['state_owner']==int(src['package'],16)==v['strings']-32
 assert v['package']==int(pub['package'],16)!=v['state_owner']
 assert int(src['bytes'])==3632 and int(src['indices'])==621
 assert v['token']-int(src['words'],16)==3600 and v['kind']==1
 samples.append(v)
assert len(samples)==6
native=(MOD/'research/restore-native/242d370.txt').read_text('utf8')
assert '0242d680 mov r8, qword ptr [rsi + 0x10]' in native
report={'log_sha256':hashlib.sha256(log.read_bytes()).hexdigest(),'samples':samples,
 'verified':'Six real failures: published outer != active state owner; leaf source == active state owner + 32; token in exact interactive private table.',
 'old_equality_rejects_all':True,'gameplay_fixed_verified':False}
out=MOD/'build/restore-0.2.3';out.mkdir(exist_ok=True)
(out/'SCOPE-EVIDENCE.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print('PASS 6 independent saved failure records and native third-argument evidence')
