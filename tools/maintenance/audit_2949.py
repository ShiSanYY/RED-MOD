"""Read-only 2949 inventory and relocation; never deploy or change game files."""
from pathlib import Path
import sys,json,hashlib,zipfile,shutil
import audit_2944 as prior
ROOT=prior.ROOT
OUT=ROOT/'research/update-2949'
OLD=ROOT/'mods/劲法颜色调整/research/binary/CrimsonDesert.exe'
NEW=prior.NEW
OLD_HASH='6d348be9d52f81bd35cf7c55e73a5dbfc96cc8268438387c91f7f62c82381fa7'
NEW_HASH='a9e5ca2076367e7995b81a3a4803f7259ab7dac3415df8ea949043ef635a174a'
SPECS={n:('game-2944',v[1]) for n,v in prior.SPECS.items()}
SPECS['无限生存与风雨项链零冷却']=('horse-stamina-1.0.8',SPECS['无限生存与风雨项链零冷却'][1])
SPECS['劲法颜色调整']=('', ['phantom_runtime.cpp'])
sha=prior.sha
save=prior.save

def configure():
    for k,v in dict(OUT=OUT,OLD=OLD,NEW=NEW,SPECS=SPECS).items():setattr(prior,k,v)

def freeze():
    assert sha(OLD.read_bytes())==OLD_HASH and sha(NEW.read_bytes())==NEW_HASH
    rows=[]
    for mod in sorted((ROOT/'mods').iterdir()):
        packages=list((mod/'dist').glob('*.zip'))
        if mod.name=='劲法颜色调整':packages+=list((mod/'build/test-delivery').glob('*.zip'))
        for p in packages:
            digest=sha(p.read_bytes())
            assert p.with_suffix('.zip.sha256').read_text('utf-8-sig').split()[0]==digest
            with zipfile.ZipFile(p) as z:
                assert z.testzip() is None
                entries={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
            baseline=mod/'build/before-update-2949'
            if not baseline.exists():
                for n,b in entries.items():
                    q=baseline/'payload'/n
                    assert q.resolve().is_relative_to(baseline.resolve())
                    q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b)
                if mod.name in SPECS:
                    src=mod/'src'/SPECS[mod.name][0]
                    # For flat source roots copy only the files actually used.
                    files=prior.sources(mod.name,*SPECS[mod.name])
                    for q in files:
                        rel=q.relative_to(src) if q.is_relative_to(src) else Path('external')/q.name
                        dst=baseline/'source'/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(q,dst)
            row={'mod':mod.name,'package':str(p.relative_to(ROOT)),'sha256':digest,'entries':{n:sha(b) for n,b in entries.items()}}
            save(mod/'research/update-2949/BASELINE.json',row);rows.append(row)
    installed=[]
    for p in NEW.parent.glob('*.asi'):installed.append({'name':p.name,'sha256':sha(p.read_bytes()),'size':p.stat().st_size})
    save(OUT/'BASELINE.json',{'old_sha256':OLD_HASH,'new_sha256':NEW_HASH,'packages':rows,'installed_asi':installed,'gameplay_verified':False})
    print('Frozen',len(rows),'packages;',len(installed),'installed ASIs',flush=True)

if __name__=='__main__':
    configure()
    if '--freeze' in sys.argv:freeze()
    else:prior.main()
