"""Read-only archive scan for direct cinematic helmet references; save hits only."""
import json,hashlib,collections,concurrent.futures
from pathlib import Path
from assets import ROOT,decrypt,lz4_decompress

def main():
    rows=json.loads((ROOT/'research/asset-index.json').read_text('utf-8'))
    selected=[e for e in rows if e['path'].startswith(('sequencer/','actionchart/'))]
    grouped=collections.defaultdict(list)
    for e in selected:grouped[e['paz_file']].append(e)
    def scan(item):
        archive,entries=item;hits=[]
        with Path(archive).open('rb') as f:
            for e in sorted(entries,key=lambda e:e['offset']):
                assert max(e['orig_size'],e['comp_size'])<64*1024*1024
                f.seek(e['offset']);b=f.read(e['comp_size']);assert len(b)==e['comp_size']
                if e['flags']>>20==3:b=decrypt(b,Path(e['path']).name)
                else:assert e['flags']>>20==0
                if e['comp_size']!=e['orig_size']:
                    assert (e['flags']>>16)&15==2;b=lz4_decompress(b,e['orig_size'])
                assert len(b)==e['orig_size']
                if b'0354' in b.lower() or b'visione' in b.lower() or b'visionpro' in b.lower():
                    direct=b'cd_ani_cd_phm_00_hel_00_0354_01_c' in b.lower()
                    if direct:
                        dest=(ROOT/'research/assets'/e['path']).resolve()
                        assert dest.is_relative_to((ROOT/'research/assets').resolve())
                        dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
                    hits.append(dict(path=e['path'],direct=direct,sha256=hashlib.sha256(b).hexdigest()))
        return hits
    hits=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for result in pool.map(scan,grouped.items()):hits.extend(result)
    report=dict(read_only=True,scanned=len(selected),hits=hits)
    (ROOT/'research/player-only/SEQUENCE-REFERENCES.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('scanned',len(selected),'hits',len(hits),'direct',[h['path'] for h in hits if h['direct']])

if __name__=='__main__':main()
