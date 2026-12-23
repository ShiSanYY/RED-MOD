"""Rebase exact rules by native stable keys, validating every changed row link."""
from pathlib import Path
import json,re,struct
ROOT=Path(__file__).resolve().parents[1]

def main():
 old=json.loads((ROOT/'research/live-tables.json').read_text())['tables']
 new=json.loads((ROOT/'research/update-2944/live-tables.json').read_text())['tables']
 kinds=['tree-0x6d778a0','knowledge','faction-0x6d6be60']
 keys=[{e['key']:e for e in new[k]['entries']} for k in kinds]
 oldskills={e['row']:e for e in old['skill']['entries']}
 newskills={e['row']:e for e in new['skill']['entries']}
 changes=[]
 def spec(match):
  values=list(map(int,match[1].split(',')))
  kind,row,key,o,oc,i,ic,off,width,expected,target=values
  root=keys[kind][key];array=root['levels' if kind==1 else 'children'];assert len(array)==oc
  child=array[o]
  if kind==1:assert len(child['learn'])==ic;child=child['learn'][i]
  observed=int.from_bytes(bytes.fromhex(child['raw'])[off:off+width],'little')
  if observed!=expected:
   assert kind==2 and off==0xda and width==2 and target==65535
   assert oldskills[expected]['key']==newskills[observed]['key'],'Dispatch prerequisite skill identity changed'
  values[1]=root['row'];values[9]=observed
  if row!=root['row'] or observed!=expected:changes.append({'kind':kind,'key':key,'old_row':row,'row':root['row'],'old_expected':expected,'expected':observed})
  return '{'+','.join(map(str,values))+'}'
 source=(ROOT/'src/generated_plan.hpp').read_text('utf8')
 source=re.sub(r'\{([\d,]+)\}',spec,source)
 source=source.replace('reviewed 2850 data only','2944 records matched by stable keys; see rebase_2944.py')
 source=re.sub(r'inline constexpr char host_hash\[\] = "[a-f0-9]+";', 'inline constexpr char host_hash[] = "6d348be9d52f81bd35cf7c55e73a5dbfc96cc8268438387c91f7f62c82381fa7";',source)
 (ROOT/'src/game-2944/generated_plan.hpp').write_text(source,encoding='utf8')
 skills_by_key={e['key']:e for e in new['skill']['entries']};knowledge_by_key=keys[1];targets=[]
 def auto(match):
  row,key,kr,kk,cap,reason,parent=map(int,match[1].split(','))
  s=skills_by_key[key];k=knowledge_by_key[kk]
  assert struct.unpack_from('<H',bytes.fromhex(s['raw']),0xa0)[0]==k['row']
  assert len(k['levels'])==cap
  if parent!=999:assert cap==1 and any(bytes.fromhex(a['raw'])[0x44]==5 for a in k['levels'][0]['learn'])
  values=[s['row'],key,k['row'],kk,cap,reason,parent];targets.append(values)
  return '{'+','.join(map(str,values))+'}'
 source=re.sub(r'\{([\d,]+)\}',auto,(ROOT/'src/auto_targets.hpp').read_text('utf8'))
 assert len(targets)==174
 (ROOT/'src/game-2944/auto_targets.hpp').write_text(source,encoding='utf8')
 report={'status':'595 existing scalar rules and 174 target identities rebased; gameplay not verified','changed_rows_or_prerequisites':changes,'auto_targets':targets,'skill_count':new['skill']['count'],'knowledge_count':new['knowledge']['count']}
 (ROOT/'research/update-2944/PLAN-IDENTITIES.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print('Rebased',len(changes),'scalar identities/values; all 174 targets preserve original keys, caps and elemental-parent ordering')

if __name__=='__main__':main()
