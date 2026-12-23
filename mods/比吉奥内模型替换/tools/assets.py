"""Read-only PAMT inventory and bounded extraction into this Mod only."""
from pathlib import Path
import sys, json, dataclasses, hashlib, re, argparse
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1];MED=ROOT.parent/'冥想功能'
GAME=Path('E:/Steam/steamapps/common/Crimson Desert')
sys.path[:0]=[str(MED/'tools'),str(MED/'research/third_party/crimson-desert-unpacker/python')]
from pamt_readonly import parse_pamt
from paz_crypto import decrypt,lz4_decompress

def main():
    ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['index','extract','search']);ap.add_argument('pattern',nargs='?',default='');args=ap.parse_args()
    dest=ROOT/'research/assets';dest.mkdir(parents=True,exist_ok=True)
    index=ROOT/'research/asset-index.json'
    if args.mode=='index':
        rows=[];sources=[]
        for p in sorted(GAME.glob('[0-9][0-9][0-9][0-9]/*.pamt')):
            sources.append(dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
            rows.extend(dataclasses.asdict(e) for e in parse_pamt(p,p.parent))
        index.write_text(json.dumps(rows,ensure_ascii=False),encoding='utf-8')
        (ROOT/'research/index-sources.json').write_text(json.dumps(sources,indent=2),encoding='utf-8')
        print('Indexed',len(rows));return
    rows=json.loads(index.read_text(encoding='utf-8'));matches=[e for e in rows if re.search(args.pattern,e['path'],re.I)]
    print('Matches',len(matches))
    if args.mode=='search':
        for e in matches[:100]:print(e['path'],e['orig_size'])
        return
    if len(matches)>100:raise ValueError('Narrow extraction pattern (max 100)')
    reports=[]
    for e in matches:
        if max(e['orig_size'],e['comp_size'])>64*1024*1024:raise ValueError('Oversized asset')
        with Path(e['paz_file']).open('rb') as f:f.seek(e['offset']);data=f.read(e['comp_size'])
        assert len(data)==e['comp_size']
        if e['flags']>>20==3:data=decrypt(data,Path(e['path']).name)
        else:assert e['flags']>>20==0
        opaque_par=(e['flags']>>16)&15==1 and data.startswith(b'PAR ')
        if e['comp_size']!=e['orig_size'] and not opaque_par:
            assert (e['flags']>>16)&15==2
            data=lz4_decompress(data,e['orig_size'])
        assert len(data)==(e['comp_size'] if opaque_par else e['orig_size'])
        out=(dest/e['path']).resolve();assert out.is_relative_to(dest.resolve())
        out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(data)
        reports.append(e|dict(sha256=hashlib.sha256(data).hexdigest(),opaque_par=opaque_par,decoded_size=len(data)))
        print(e['path'],len(data))
    manifest=ROOT/'research/extractions.json'
    old=json.loads(manifest.read_text(encoding='utf-8')) if manifest.exists() else []
    manifest.write_text(json.dumps(list({x['path']:x for x in old+reports}.values()),indent=2),encoding='utf-8')

if __name__=='__main__':main()
