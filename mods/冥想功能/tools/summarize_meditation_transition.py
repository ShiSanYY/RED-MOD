"""Summarize paired observations; never interpret clip boundaries as completion."""
import argparse
import json
from pathlib import Path
from probe_running_game import ROOT


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture',type=Path)
    path=parser.parse_args().capture.resolve()
    path.relative_to((ROOT/'research/runtime_observations').resolve())
    count=stable=errors=0;segments=[];previous={}
    for line in path.read_text().splitlines():
        row=json.loads(line)
        if 't' not in row:continue
        count+=1
        if 'error' in row:errors+=1
        if not row.get('association_stable'):
            previous.clear();continue
        stable+=1
        for channel in row['resources']['channels']:
            index=channel['channel']
            clock_channel=next(c for c in row['clock_after']['channels'] if c['channel']==index)
            chain=clock_channel.get('query_chain',[])
            if not chain or 'embedded_request' not in chain[-1]:
                previous.pop(index,None);continue
            clock=chain[-1];entry=clock['embedded_request'];fields=clock['query_fields']
            paths=sorted({p['path'] for e in channel['entries'] for p in e.get('path_index_candidates',[]) if 'path' in p})
            signature=(row['clock_after']['actor'],row['clock_after']['player'],index,
                       channel['validated_table_index'],tuple(paths),clock['address'],
                       entry['resource'],entry['record_id'],fields['0xf0'])
            old=previous.get(index)
            if old is None or old['signature']!=signature:
                old={'signature':signature,'channel':index,'context_paths':paths,
                     'native_resource':entry['resource'],'native_id':entry['record_id'],
                     'first':row['t'],'last':row['t'],'samples':0,
                     'clip_end':fields['0xf0'],'first_time':fields['0x100'],
                     'last_time':fields['0x100'],'maximum_time':fields['0x100']}
                previous[index]=old;segments.append(old)
            old['last']=row['t'];old['samples']+=1;old['last_time']=fields['0x100']
            old['maximum_time']=max(old['maximum_time'],fields['0x100'])
    report={'capture':str(path),'samples':count,'stable':stable,'errors':errors,
            'scope':__doc__,'segments':segments}
    output=path.with_suffix('.summary.json')
    output.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'output':str(output),'samples':count,'stable':stable,'errors':errors,
                      'upper_segments':[{k:v for k,v in s.items() if k!='signature'}
                                        for s in segments if s['channel']==0]},indent=2))


if __name__=='__main__':main()
