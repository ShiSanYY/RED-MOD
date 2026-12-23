"""Read current candidate bytes and visible module ownership only."""
from probe_mount import MOD,ROOT,Reader,find_game
import sys,json,re
sys.path.insert(0,str(ROOT/'tools/maintenance'))
from live_conflict_audit import modules,owner
game=find_game();r=Reader(*game[:3]);loaded=modules(game[0]);checks=[]
try:
    source=(MOD/'src/runtime.cpp').read_text('utf8')
    for rv,wanted in re.findall(r'code\((0x[0-9a-f]+),"([0-9a-f]+)"\)',source):
        raw=r.read(game[1]+int(rv,16),len(wanted)//2)
        checks.append({'rva':rv,'size':len(raw),'live':raw.hex(),'expected':wanted,'matches':raw.hex()==wanted})
    assert all(x['matches'] for x in checks)
finally:r.close()
report={'pid':game[0],'checks':checks,'read_only':True,'loaded_asi':[x for x in loaded if x['name'].lower().endswith('.asi')]}
(MOD/'research/compatibility/CANDIDATE-LIVE.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print('PASS',len(checks),'candidate/helper prefixes unchanged; PID',game[0])
