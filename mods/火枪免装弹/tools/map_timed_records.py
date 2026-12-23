"""Locate candidate timed records; numeric references are NOT identified handlers."""
from pathlib import Path
import json,struct,math
ROOT=Path(__file__).resolve().parents[1]
def main():
    layout=json.loads((ROOT/'research/runtime_observations/chart_layout_20260908T114636143306Z.json').read_text())
    data=next((ROOT/'research/extracted').rglob('sub_pistol_upper.paac')).read_bytes()
    boundaries=sorted({int(o,16) for e in layout['entries'] for o in e.get('exact_file_matches',[])})
    report=[]
    for entry in layout['entries']:
        if entry['index'] not in [607,613,*range(615,623)]:continue
        for marker in entry.get('exact_file_matches',[]):
            start=int(marker,16);end=next((b for b in boundaries if b>start),min(start+1024,len(data)))
            duration=struct.unpack_from('<f',data,start+4)[0];groups=[]
            for pos in range(start+0xa0,end-20):
                count=data[pos-1]
                if not 1<=count<=32 or pos+20*count>end:continue
                rows=[]
                for i in range(count):
                    time,until,reference,ordinal,sentinel=struct.unpack_from('<ffIII',data,pos+i*20)
                    if not(math.isfinite(time) and 0<=time<=max(duration,0)+.01 and until==-1 and ordinal==i and sentinel==0xffffffff and reference<65536):break
                    if rows and time<rows[-1]['time']:break
                    rows.append(dict(time=time,reference=reference,ordinal=ordinal))
                if len(rows)==count:groups.append(dict(offset=hex(pos),records=rows))
            report.append(dict(runtime_index=entry['index'],config_offset=marker,duration=duration,candidates=groups))
    result=dict(warning='Timing/ordinal pattern only. References may be graph indexes; no event semantics or patch targets certified.',states=report)
    (ROOT/'research/timed_record_candidates.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
