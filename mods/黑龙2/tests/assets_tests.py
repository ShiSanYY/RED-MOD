from pathlib import Path
import sys,json,copy,struct,hashlib
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1];sys.path.insert(0,str(MOD/'tools'))
import build_assets as b
checks=[]
def check(name,condition):
 if not condition:raise AssertionError(name)
 checks.append(name)
def reject(name,fn):
 try:fn()
 except (ValueError,IndexError):checks.append(name);return
 raise AssertionError('Not refused: '+name)
chart=next(b.ASSETS.rglob('m0004_ride_dragon_lower.paac')).read_bytes();spec=json.loads((MOD/'src/speed-2976.json').read_text('utf8'));new,spans=b.patch_chart(chart,spec)
check('exactly 30 fields',len(spans)==30)
# This exclusion list was taken from independently parsed original animation paths.
audit=json.loads((MOD/'research/native-2976/SPEED-CHART-AUDIT.json').read_text('utf8'))
for action in audit['actions']:
 if action['index'] not in {4,6,8,10,12,24,26,28,30,32,34,40,46,67,69,72,73}:
  lo,hi=action['start'],action['end'];check('unchanged action '+str(action['index']),chart[lo:hi]==new[lo:hi])
check('animation and event layout preserved',b.paac_layout.read_layout(chart)==b.paac_layout.read_layout(new))
for name,edit in [('foreign clip',lambda x:x['actions'][0].update(clip='wyvern')),('wrong record',lambda x:x['actions'][0].update(index=5)),('wrong multiplier',lambda x:x['actions'][0]['changes'][0].update(patched='00002041')),('out of payload',lambda x:x['actions'][0]['changes'][0].update(offset=0)),('duplicate field',lambda x:x['actions'][0]['changes'].append(x['actions'][0]['changes'][0]))]:
 bad=copy.deepcopy(spec);edit(bad);reject(name,lambda:b.patch_chart(chart,bad))
reject('truncated native chart',lambda:b.patch_chart(chart[:-1],spec));corrupt=bytearray(chart);corrupt[20]^=1;reject('changed native chart',lambda:b.patch_chart(corrupt,spec))
report=json.loads((b.OUT/'BUILD.json').read_text('utf8'))
for row in report['outputs']:
 original=(b.ASSETS/row['path']).read_bytes();built=(b.OUT/row['path']).read_bytes()
 check('size unchanged '+row['path'],len(original)==len(built));check('built digest '+row['path'],b.sha(built)==row['sha256'])
 if row['path'].endswith('characterinfo.staticinfobody'):
  data,offset,record=b.keyed('characterinfo',1000799);ranges=[(offset+169,offset+177),(offset+177,offset+185),(offset+2983,offset+2991)]
  # Gap equality proves all other characters and all other Dragon fields unchanged.
 elif row['path'].endswith('skill.staticinfobody'):
  data,offset,record=b.keyed('skill',12035);ranges=[(offset+150,offset+158)]
  check('isRegen retained',built[offset+149]==1);check('Stamina key retained',struct.unpack_from('<I',built,offset+145)[0]==1000026)
  check('reference patch would disable regen',bytes.fromhex('00ca9a3b')[0]!=original[offset+149])
 else:continue
 cursor=0
 for lo,hi in ranges:check('untouched bytes '+row['path']+' '+str(cursor),original[cursor:lo]==built[cursor:lo]);cursor=hi
 check('untouched suffix '+row['path'],original[cursor:]==built[cursor:])
summary={'passed':len(checks),'checks':checks,'native_game_effects_verified':False,'unlock_implemented':False}
(MOD/'build/assets-0.1.0-2976/TESTS.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8');print('Asset checks passed:',len(checks))
