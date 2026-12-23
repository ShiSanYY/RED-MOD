"""Strictly read-only game extraction; outputs only under this Mod."""
from pathlib import Path
import sys,json,hashlib,dataclasses
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1]
GAME=Path('E:/Steam/steamapps/common/Crimson Desert')
OUT=MOD/'research/native-2976/assets'
sys.path.insert(0,str(MOD/'tools/dependencies'))
from pamt_readonly import parse_pamt
from paz_crypto import decrypt,lz4_decompress
EXPECTED='57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    assert sha((GAME/'bin64/CrimsonDesert.exe').read_bytes())==EXPECTED,'Unsupported game'
    OUT.mkdir(parents=True,exist_ok=True);assets=[];candidates=[]
    for group in ('0008','0009','0010'):
        index=GAME/group/'0.pamt'
        for e in parse_pamt(index,index.parent):
            name=Path(e.path).name
            wanted=name in {table+'.staticinfo'+part for table in ('characterinfo','skill','vehicleinfo','knowledgeinfo','mercenaryinfo','statusinfo','buffinfo') for part in ('body','header')}
            wanted|=name=='m0004_ride_dragon_lower.paac'
            wanted|=name=='cd_m0004_00_dragon.pac_xml'
            if 'm0004' in name and name.endswith('.paac'):candidates.append(e.path)
            if not wanted:continue
            assert max(e.comp_size,e.orig_size)<64*1024*1024
            with Path(e.paz_file).open('rb') as f:f.seek(e.offset);b=f.read(e.comp_size)
            assert len(b)==e.comp_size
            if e.flags>>20==3:b=decrypt(b,name)
            else:assert e.flags>>20==0
            if e.comp_size!=e.orig_size:
                assert (e.flags>>16)&15==2
                b=lz4_decompress(b,e.orig_size)
            assert len(b)==e.orig_size
            q=OUT/e.path;assert q.resolve().is_relative_to(OUT.resolve());q.parent.mkdir(parents=True,exist_ok=True)
            if q.exists():assert q.read_bytes()==b,'Repeated path differs'
            q.write_bytes(b)
            assets.append({**dataclasses.asdict(e),'group':group,'sha256':sha(b)})
    report={'game_sha256':EXPECTED,'assets':assets,'dragon_charts':candidates,'game_source_written':False}
    (OUT.parent/'ASSETS.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({'extracted':len(assets),'assets':[{'path':a['path'],'size':a['orig_size']} for a in assets],'dragon_charts':candidates},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
