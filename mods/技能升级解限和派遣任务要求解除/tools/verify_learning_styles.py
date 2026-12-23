from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[1]
tables=json.loads((ROOT/'research/live-tables.json').read_text())['tables']
plan=json.loads((ROOT/'research/patch-plan.json').read_text())['patches']
old=json.loads((ROOT/'research/crash-15033/removed-style-patches.json').read_text())
assert len(old)==111 and sum(x['old']==5 for x in old)==24
assert len(plan)==595 and not any(x['kind']==1 and x['offset']<=0x44<x['offset']+x['width'] for x in plan)
rows={x['row']:x for x in tables['knowledge']['entries']}
checked=0
for record in old:
 row,level,index=record['row'],record['outer'],record['inner']
 before=bytes.fromhex(rows[row]['levels'][level]['learn'][index]['raw']);after=bytearray(before)
 for p in plan:
  if p['kind']==1 and (p['row'],p['outer'],p['inner'])==(row,level,index):
   o=p['offset'];w=p['width'];assert int.from_bytes(before[o:o+w],'little')==p['old'];after[o:o+w]=p['new'].to_bytes(w,'little')
 assert after[0x44]==before[0x44]==record['old']
 if record['old']==5:
  assert before[0x44]==5 and after[0x44]==5
  checked+=1
exception=json.loads((ROOT/'research/crash-15033/exception.json').read_text())
assert exception['code']=='0xc0000005' and exception['address'].endswith('+0x26ba302') and exception['registers']['rcx']=='0x0'
record={'preserved_learning_types':111,'preserved_linked_records':checked,'patch_count':595,'crash_instruction':'26ba302 mov r8,[rcx+30]; rcx=0 after no style-5 record found','runtime_verification':'pending','patch_plan_sha256':hashlib.sha256((ROOT/'research/patch-plan.json').read_bytes()).hexdigest()}
(ROOT/'research/crash-15033/STYLE-VERIFICATION.json').write_text(json.dumps(record,indent=2));print('PASS: all 111 original learning types preserved, including 24 linked records; crash signature verified')
