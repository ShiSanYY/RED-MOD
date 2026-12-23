"""Package an already validated ASI for DMM. Never deploy to the game."""
import hashlib
import json
from pathlib import Path
import zipfile
import pefile

ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'build/release-1.0.0'
DIST=ROOT/'dist'
NAME='CrimsonFirearmReload.asi'
data=(BUILD/NAME).read_bytes()
check=json.loads((BUILD/'VALIDATION.json').read_text(encoding='utf-8'))
assert check['status']=='PASS' and check['asi_sha256']==hashlib.sha256(data).hexdigest()
pe=pefile.PE(data=data,fast_load=True)
assert pe.FILE_HEADER.Machine==0x8664 and pe.FILE_HEADER.Characteristics&0x2000
assert pe.OPTIONAL_HEADER.Magic==0x20b
assert b'Permission is hereby granted' in data # binary contains complete third-party notices
DIST.mkdir(exist_ok=True)
target=DIST/'CrimsonFirearmReload-1.0.0-DMM.zip'
with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
    info=zipfile.ZipInfo(NAME,(2026,9,8,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
    z.writestr(info,data)
with zipfile.ZipFile(target) as z:
    assert z.namelist()==[NAME] and z.testzip() is None and z.read(NAME)==data
digest=hashlib.sha256(target.read_bytes()).hexdigest()
target.with_suffix('.zip.sha256').write_text(digest+'  '+target.name+'\n',encoding='ascii')
(DIST/'THIRD_PARTY_NOTICES.txt').write_bytes((ROOT/'docs/THIRD_PARTY_NOTICES.txt').read_bytes())
print(json.dumps({'zip':str(target),'size':target.stat().st_size,'sha256':digest,'entries':[NAME]},indent=2))
