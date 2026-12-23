"""Summarize contiguous observed clock states; never infer natural completion."""
import argparse
import json
from pathlib import Path
from probe_running_game import ROOT


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture',type=Path)
    args=parser.parse_args()
    path=args.capture.resolve()
    path.relative_to((ROOT/'research/runtime_observations').resolve())
    groups={}; segments=[]; samples=stable=errors=0; actors=set(); clocks={}
    for line in path.read_text(encoding='utf-8').splitlines():
        row=json.loads(line)
        if 't' not in row:continue
        samples+=1
        if 'error' in row:errors+=1
        if not row.get('links_stable'):
            for key in list(groups):
                if key[0]==row.get('ui_candidate'):groups.pop(key)
            continue
        stable+=1; actors.add(row['actor'])
        for channel in row['channels']:
            key=(row['ui_candidate'],channel['channel'])
            chain=channel.get('query_chain',[])
            if not chain:
                groups.pop(key,None);continue
            leaf=chain[-1]; fields=leaf.get('query_fields',{})
            if not fields:
                groups.pop(key,None);continue
            source=leaf.get('source',{})
            embedded=leaf.get('embedded_request',{})
            signature=(row['actor'],row['player'],leaf['address'],source.get('address'),
                       source.get('resource'),fields.get('0xf0'),leaf.get('wrap_mode_91'),
                       embedded.get('record_id'),embedded.get('resource'))
            clocks.setdefault(leaf['address'],set()).add(fields.get('0xf0'))
            previous=groups.get(key)
            if previous is None or previous['signature']!=signature:
                previous={'signature':signature,'ui_candidate':key[0],'channel':key[1],
                          'first':row['t'],'last':row['t'],'samples':0,
                          'first_time':fields.get('0x100'),'last_time':fields.get('0x100'),
                          'wrap_flag_samples':0,'record_ids':set()}
                groups[key]=previous;segments.append(previous)
            previous['last']=row['t'];previous['samples']+=1
            previous['last_time']=fields.get('0x100')
            previous['wrap_flag_samples']+=bool(leaf.get('flag_111'))
            previous['record_ids'].add(channel['record_id_90'])
    for segment in segments:segment['record_ids']=sorted(segment['record_ids'])
    reuse={}
    for segment in segments:
        actor,player,clock,source,source_resource,end,wrap,record_id,resource=segment['signature']
        if record_id is None or record_id==0xffffffff or not resource or resource=='0x0':continue
        key=(segment['ui_candidate'],segment['channel'],actor,player,clock,resource,end,wrap)
        reuse.setdefault(key,[]).append({'record_id':record_id,'first':segment['first'],
                                        'last':segment['last']})
    repeated=[{'ui_candidate':k[0],'channel':k[1],'actor':k[2],'player':k[3],
               'clock':k[4],'embedded_resource':k[5],'end':k[6],'wrap_mode':k[7],
               'observations':v} for k,v in reuse.items()
              if len({x['record_id'] for x in v})>1]
    report={'source':str(path),'samples':samples,'stable':stable,'errors':errors,
            'observed_actors':sorted(actors),'segments':segments,
            'clocks_with_multiple_end_values':{k:sorted(v) for k,v in clocks.items() if len(v)>1},
            'same_clock_resource_with_different_ids':repeated,
            'limitations':'Internal IDs distinguish some reconfigurations, not proven globally unique or tied to Mod submissions. Non-atomic samples and gaps may miss boundaries. No completion inference.'}
    output=path.with_suffix('.summary.json')
    output.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'output':str(output),**{k:v for k,v in report.items() if k!='segments'}},indent=2))


if __name__=='__main__': main()
