"""Build only project copies. Fixed hashes prevent silent drift on updates."""
from pathlib import Path
import sys,struct,json,hashlib
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1];ASSETS=MOD/'research/native-2976/assets';OUT=MOD/'build/assets-0.1.0-2976'
sys.path.insert(0,str(MOD/'tools/dependencies'))
import paac_layout

def sha(b):return hashlib.sha256(b).hexdigest()
def verified_asset(path):
 rows=json.loads((MOD/'research/native-2976/ASSETS.json').read_text('utf8'))['assets']
 expected=next(r for r in rows if r['path']==path.relative_to(ASSETS).as_posix())
 data=path.read_bytes()
 if sha(data)!=expected['sha256']:raise ValueError('Changed extracted native input')
 return data
def table(name):
 h=verified_asset(next(ASSETS.rglob(name+'.staticinfoheader')));b=verified_asset(next(ASSETS.rglob(name+'.staticinfobody')));n=struct.unpack_from('<H',h)[0]
 if len(h)!=2+8*n:raise ValueError('Unexpected table index width')
 rows=list(struct.iter_unpack('<II',h[2:]));assert len({k for k,o in rows})==n
 return b,[(k,o,rows[i+1][1] if i+1<n else len(b)) for i,(k,o) in enumerate(rows)]
def keyed(name,key):
 b,rows=table(name);r=next((r for r in rows if r[0]==key),None)
 if r is None:raise ValueError('Missing stable key')
 _,start,end=r;assert 0<=start<end<=len(b)
 return b,start,b[start:end]
def patch_chart(data,spec):
 if sha(data)!=spec['chart_sha256']:raise ValueError('Unknown action chart hash')
 actions,tables,*_=paac_layout.read_layout(data);result=bytearray(data);spans=[]
 for a in spec['actions']:
  actual=actions[a['index']]
  if tables[1][actual.clip_index]!=a['clip'] or (tables[5][actual.blend_index] if actual.blend_index<len(tables[5]) else None)!=a['blend']:raise ValueError('Changed clip or motion blend identity')
  if '/cd_m0004_00_dragon/' not in a['clip'] or any(x in a['clip'] for x in ('wyvern','dodge','drift','jump','land','ground')):raise ValueError('Forbidden animation')
  for change in a['changes']:
   offset=change['offset'];old=bytes.fromhex(change['original']);new=bytes.fromhex(change['patched'])
   if len(old)!=4 or len(new)!=4 or data[offset:offset+4]!=old:raise ValueError('Original speed field changed')
   if not a['start']+156<=offset<offset+4<=a['end']:raise ValueError('Field outside action payload')
   if struct.unpack('<f',new)[0]!=1.5*struct.unpack('<f',old)[0]:raise ValueError('Unexpected multiplier')
   if any(offset<hi and lo<offset+4 for lo,hi in spans):raise ValueError('Overlapping changes')
   result[offset:offset+4]=new;spans.append((offset,offset+4))
 paac_layout.read_layout(result)
 if any(data[i]!=result[i] and not any(lo<=i<hi for lo,hi in spans) for i in range(len(data))):raise ValueError('Unexpected byte changes')
 return bytes(result),spans

def main():
 OUT.mkdir(parents=True,exist_ok=True);report={'game_build':2976,'game_written':False,'runtime_unlock_included':False,'game_effects_verified':False,'outputs':[]}
 baseline=json.loads((MOD/'research/native-2976/ASSETS.json').read_text('utf8'))
 def add(source,data,modifications):
  rel=source.relative_to(ASSETS);p=OUT/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
  report['outputs'].append({'path':rel.as_posix(),'source_sha256':sha(source.read_bytes()),'sha256':sha(data),'size':len(data),'modifications':modifications})
 chart=next(ASSETS.rglob('m0004_ride_dragon_lower.paac'));spec=json.loads((MOD/'src/speed-2976.json').read_text('utf8'));new,spans=patch_chart(chart.read_bytes(),spec)
 add(chart,new,{'speed_fields':len(spans),'action_indices':[a['index'] for a in spec['actions']],'ratio':1.5,'exclusions':spec['excluded_actions']})
 data,offset,row=keyed('characterinfo',1000799)
 if row!=(MOD/'research/native-2976/characterinfo-1000799.bin').read_bytes():raise ValueError('Changed character row')
 n=struct.unpack_from('<I',row,4)[0];assert row[8:8+n]==b'Riding_Dragon_1'
 assert struct.unpack_from('<qq',row,169)==(3600,600)
 assert struct.unpack_from('<I',row,2963)[0]==20 and struct.unpack_from('<qqq',row,2967)==(2500000,0,200)
 new=bytearray(data);changes=[]
 for relative,expected,value,name in [(169,3600,1,'callMercenaryCoolTime'),(177,600,2147483647,'callMercenarySpawnDuration'),(2983,200,1000000000,'HP regen')]:
  assert struct.unpack_from('<q',row,relative)[0]==expected;struct.pack_into('<q',new,offset+relative,value);changes.append({'key':1000799,'relative_offset':relative,'width':8,'old':expected,'new':value,'field':name})
 add(next(ASSETS.rglob('characterinfo.staticinfobody')),bytes(new),changes)
 data,offset,row=keyed('skill',12035)
 if row!=(MOD/'research/native-2976/skill-12035.bin').read_bytes():raise ValueError('Changed skill row')
 assert struct.unpack_from('<I',row,140)[0]==1 and row[144]==3 and struct.unpack_from('<I',row,145)[0]==1000026 and row[149]==1 and struct.unpack_from('<q',row,150)[0]==30000
 new=bytearray(data);struct.pack_into('<q',new,offset+150,1000000000)
 assert new[offset+149]==1
 add(next(ASSETS.rglob('skill.staticinfobody')),bytes(new),[{'key':12035,'relative_offset':150,'width':8,'old':30000,'new':1000000000,'field':'resourceUseValue','isRegen_preserved':True,'reference_four_byte_patch_rejected':True,'shared_skill_users_pending_audit':True}])
 (OUT/'BUILD.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps({'outputs':len(report['outputs']),'speed_fields':len(spans),'test_delivery_ready':False}))
if __name__=='__main__':main()
