"""Read-only source survey; write only inside this mod. No game calls."""
from pathlib import Path
import sys, json, hashlib, dataclasses, re
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
MED = ROOT.parent/'冥想功能'
GAME = Path('E:/Steam/steamapps/common/Crimson Desert')
sys.path[:0] = [str(MED/'tools'), str(MED/'research/third_party/crimson-desert-unpacker/python')]
from pamt_readonly import parse_pamt
from paz_crypto import decrypt, lz4_decompress
def save(rel, data):
    p=(ROOT/rel).resolve()
    assert p.is_relative_to(ROOT) and not p.is_relative_to(GAME)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
def main():
    import pefile
    exe=GAME/'bin64/CrimsonDesert.exe'; raw=exe.read_bytes()
    pe=pefile.PE(data=raw)
    versions=[]
    for item in pe.FileInfo:
        for info in item:
            for table in getattr(info,'StringTable',[]):
                versions.append({k.decode():v.decode() for k,v in table.entries.items()})
    save('research/host.json',json.dumps({'sha256':hashlib.sha256(raw).hexdigest(),'size':len(raw),'versions':versions},indent=2).encode())
    save('research/binary/CrimsonDesert.exe',raw)
    selected=[]; catalog=[]
    for idx in sorted((GAME/'0008').glob('*.pamt')):
        for e in parse_pamt(idx,idx.parent):
            if re.search(r'(skill|factionnode|knowledge)', e.path,re.I): catalog.append(dataclasses.asdict(e))
            if (re.search(r'(skill|factionnode)',e.path,re.I) and e.path.endswith(('.pabgb','.staticinfoheader','.staticinfobody'))):
                assert max(e.orig_size,e.comp_size)<64*1024*1024
                with open(e.paz_file,'rb') as f: f.seek(e.offset); data=f.read(e.comp_size)
                assert len(data)==e.comp_size
                if e.flags>>20==3:data=decrypt(data,Path(e.path).name)
                else:assert e.flags>>20==0
                if e.comp_size!=e.orig_size:
                    assert (e.flags>>16)&15==2
                    data=lz4_decompress(data,e.orig_size)
                assert len(data)==e.orig_size
                save('research/assets/'+e.path,data)
                selected.append({**dataclasses.asdict(e),'sha256':hashlib.sha256(data).hexdigest()})
    for name,rows in [('catalog',catalog),('extracted',selected)]:save('research/'+name+'.json',json.dumps(rows,indent=2).encode())
    print('host',versions[0]['FileVersion'],'assets',[(x['path'],x['orig_size']) for x in selected])
if __name__=='__main__':main()
