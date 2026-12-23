"""Summarize recorded read-only samples; no process access."""
from pathlib import Path
import collections
import hashlib
import json
import sys

MOD=Path(__file__).resolve().parents[1]
path=MOD/'research/placement-0.2.2/capture'/sys.argv[1]
rows=[json.loads(line) for line in path.read_text('utf8').splitlines()]
errors=collections.Counter();clips=collections.Counter();timeline=[];previous=None
for row in rows[1:]:
    if row.get('error'):errors[row['error']]+=1
    models={a['name']:a.get('scene',{}) for a in row.get('equipment',{}).get('attachments',[])}
    sword=models.get('CD_TwoHandWeapon_Sword',{})
    for channel in row.get('playback',{}).get('channels',[]):
        if channel['channel']!=0:continue
        for node in channel.get('query_chain',[]):
            request=node.get('embedded_request',{})
            name=request.get('resource_name',{}).get('text','')
            if 'weapon_' not in name:continue
            clips[name]+=1
            state=(name,row.get('limb_ik_count'),tuple(sword.get('sockets',[])))
            if state==previous:continue
            timeline.append({'seconds':row['t'],'clip':name,'limb_ik_count':row.get('limb_ik_count'),
                'sword_sockets':sword.get('sockets'),'sword_inherit':sword.get('inherit'),
                'clock':node.get('query_fields'),'links_stable':row['playback'].get('links_stable'),
                'scabbard':models.get('CD_TwoHandWeapon_Sword_IN',{})})
            previous=state
report={'pid':rows[0]['pid'],'input':str(path.relative_to(MOD)),
    'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'samples':len(rows)-1,'errors':dict(errors),
    'clips':dict(clips),'timeline':timeline,'read_only':True,'new_version_gameplay_verified':False,
    'limits':'Reads span separate instants; 20 Hz does not resolve every rendered frame. No input timestamps or direct arm pose measurements.'}
out=path.with_suffix('.review.json')
out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({k:report[k] for k in ('pid','samples','errors','clips')},ensure_ascii=False))
