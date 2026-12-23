"""Summarize saved V8 observations only; no process access."""
from collections import Counter
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
capture=ROOT/'research/runtime_observations/equipment_tableau_20260908T171553256883Z.jsonl'
rows=[json.loads(line) for line in capture.read_text().splitlines()]
samples=[r for r in rows if 'models' in r]
hidden=(1,3,4);ground=(0,2,5,6)
groups=[];group=None
for row in samples:
    models=row['models']
    frozen=len(models)==7 and all(models[i].get('inherit_flags')=='000000' for i in ground)
    if not frozen:
        group=None
        continue
    poses=[models[i].get('local_transform') for i in ground]
    if group is None:
        group={'first_t':row['t'],'samples':0,'pose_changes_after_first_sample':0,'hidden_samples':0,'first_pose':poses}
        groups.append(group)
    group['samples']+=1
    group['last_t']=row['t']
    group['pose_changes_after_first_sample']+=poses!=group['first_pose']
    group['hidden_samples']+=all(models[i].get('component_enabled')==0 for i in hidden)
for group in groups:group.pop('first_pose')
log=ROOT/'build/sequence-equipment-v8/SequenceFullTrial.jsonl'
events=[json.loads(line) for line in log.read_text().splitlines()]
counts=Counter(r.get('event') for r in events)
selected={k:v for k,v in counts.items() if k in {'equipment_placed','equipment_restored','equipment_begin_failure_detail','lantern_owned_light_created','lantern_owned_light_stopped','cycle_finished_ready_again','native_state_seated_both_channels_observed'}}
report={'pid':31884,'samples':len(samples),'capture':str(capture.relative_to(ROOT)),'events':selected,'frozen_groups':groups,
    'last_sample_enabled':[m.get('component_enabled') for m in samples[-1]['models']],
    'last_sample_original_pose':[m.get('original_pose') for m in samples[-1]['models']],
    'user_verdict':'一切正常，可以保存为DMM可以安装的格式了，同时保留实现方式和源码，以便于后续游戏更新时我们更新mod',
    'scope':'User accepted V8; this does not claim actual DMM deployment or release ASI gameplay acceptance.'}
(ROOT/'research/release_v8_acceptance_114.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=True,indent=2))
