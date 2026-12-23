"""Adapt the bounded read-only table survey to current independently mapped globals."""
from audit_2944 import *

def main():
 mod=ROOT/'mods/技能升级解限和派遣任务要求解除'
 source=(mod/'tools/live_survey.py').read_text('utf8')
 source=source.replace("ROOT=Path(__file__).resolve().parents[1]",'ROOT=Path('+repr(str(mod))+')')
 source=source.replace("json.loads((ROOT/'research/host.json').read_text())['sha256']",repr('6d348be9d52f81bd35cf7c55e73a5dbfc96cc8268438387c91f7f62c82381fa7'))
 source=source.replace("ROOT/'research/live-tables.json'","ROOT/'research/update-2944/live-tables.json'")
 mapping={0x6c30308:0x6d6be60,0x6c3bd18:0x6d778a0,0x6c2e330:0x6d69b10,0x6c2e2d8:0x6d69ab8}
 source=re.sub(r'\b0x([0-9a-fA-F]{5,8})\b',lambda m:hex(mapping.get(int(m[1],16),int(m[1],16))),source)
 # Table identity comes from relocated native global references, not old count.
 source=source.replace('if n in (31,1119):','if 0<n<10000:')
 source=source.replace("if cand['count']==31:","if cand['global']=='0x6d778a0':")
 source=source.replace("if cand['count']==1119:","if cand['global']=='0x6d6be60':")
 destination=mod/'research/update-2944/live_survey_2944.py'
 destination.write_text(source,encoding='utf8')
 exec(compile(source,str(destination),'exec'),{'__name__':'__main__','__file__':str(destination)})

if __name__=='__main__':main()
