"""Extract just the two required action charts into this mod and reuse parser."""
from pathlib import Path
import sys,json,hashlib,dataclasses,contextlib,io
ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
MED=ROOT.parent/'冥想功能'
sys.path[:0]=[str(MED/'tools'),str(MED/'research/third_party/crimson-desert-unpacker/python'),str(MED/'research/third_party/CDGuardCancel/tools')]
from pamt_readonly import parse_pamt
from paz_crypto import decrypt,lz4_decompress
from paac_parser import PaacParser
GAME=Path('E:/Steam/steamapps/common/Crimson Desert')
wanted={'actionchart/bin__/upperaction/1_pc/1_phm/'+n+'.paac' for n in ['basic_upper','basic_upper_lantern']}
entries={}
for p in sorted((GAME/'0010').glob('*.pamt')):
    entries.update({e.path:e for e in parse_pamt(p,str(p.parent)) if e.path in wanted})
if set(entries)!=wanted:raise SystemExit('Missing chart')
result=[]
for name,e in entries.items():
    if max(e.orig_size,e.comp_size)>4*1024*1024:raise ValueError('Size bound')
    with open(e.paz_file,'rb') as f:f.seek(e.offset);raw=f.read(e.comp_size)
    if len(raw)!=e.comp_size:raise ValueError('Short archive')
    saved=ROOT/'research/assets'/Path(name).name;saved.parent.mkdir(exist_ok=True,parents=True)
    slice_path=saved.with_suffix('.stored');slice_path.write_bytes(raw)
    data=slice_path.read_bytes()
    if e.flags>>20==3:data=decrypt(data,Path(name).name)
    elif e.flags>>20:raise ValueError('Unknown cipher')
    if e.comp_size!=e.orig_size:
        if (e.flags>>16)&15!=2:raise ValueError('Unknown compression')
        data=lz4_decompress(data,e.orig_size)
    if len(data)!=e.orig_size:raise ValueError('Wrong decoded size')
    saved.write_bytes(data)
    with contextlib.redirect_stdout(io.StringIO()):chart=PaacParser(str(saved)).parse()
    row={'path':name,'sha256':hashlib.sha256(data).hexdigest(),'source':dataclasses.asdict(e),
      'states':[dataclasses.asdict(s) for s in chart.states[:12]],
      'animations':[dataclasses.asdict(a) for a in chart.anim_paths[:16]]}
    result.append(row)
(ROOT/'research/action-assets.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
for row in result:print(json.dumps({'path':row['path'],'animations':row['animations'],'states':[(s['index'],s['label_name']) for s in row['states']]},ensure_ascii=False))
