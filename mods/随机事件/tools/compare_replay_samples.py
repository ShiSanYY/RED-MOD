"""Compare saved read-only observations; produces evidence, never a memory patch."""
from pathlib import Path
import hashlib,json
MOD=Path(__file__).resolve().parents[1];OUT=MOD/'research/replay'
def main():
    oldpath=OUT/'LIVE-CANDIDATE-COMPLETED-BASELINE.json'
    newpath=OUT/'LIVE-CANDIDATE-STATE.json'
    old=json.loads(oldpath.read_text());new=json.loads(newpath.read_text())
    assert old['writes'] is False and new['writes'] is False
    enums={e['value']:e['name'] for e in new['enum_sample']['entries']}
    assert enums=={0:'None',1:'Branch',2:'Execute',3:'Hold',4:'Close',5:'Complete'}
    comparisons=[]
    for key in (1000227,1001636):
        a=next(r for r in old['rows'] if r['map_offset']=='0x68' and r['key']==key)
        b=next(r for r in new['rows'] if r['map_offset']=='0x68' and r['key']==key)
        assert a['found'] and b['found']
        assert a['value_rtti']['type']==b['value_rtti']['type']=='.?AVMissionStateData@pa@@'
        comparisons.append({'mission':key,'completed_baseline_state':enums[a['state_raw']],'current_state':enums[b['state_raw']],'completed_baseline_count':a['complete_count'],'current_count':b['complete_count']})
    stamp=new['observed_utc'];frozen=OUT/'live-history'/(stamp+'.json')
    assert frozen.read_bytes()==newpath.read_bytes()
    result={'status':'comparison only; no replay implemented','completed_baseline_pid':old['pid'],'current_pid':new['pid'],'comparisons':comparisons,'enum_evidence':'CODE-19f02d0.txt + runtime arrays','sources':{str(p.relative_to(MOD)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (oldpath,frozen)},'unverified':['native reset entry and calling context','server/client synchronization','complete stage and NPC/world dependency graph','replay rewards and save reload']}
    (OUT/'REPLAY-STATE-COMPARISON.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(result))
if __name__=='__main__':main()
