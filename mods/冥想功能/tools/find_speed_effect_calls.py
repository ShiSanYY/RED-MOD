"""Hash-pinned direct-call evidence; outputs only under this Mod."""
from pathlib import Path
import hashlib, struct, json, sys
import pefile
root=Path(__file__).resolve().parents[1]
data=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
assert hashlib.sha256(data).hexdigest()=='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
pe=pefile.PE(data=data,fast_load=True)
targets={int(x,0) for x in sys.argv[1:]}; result={hex(x):[] for x in targets}
for s in pe.sections:
    if not s.Characteristics&0x20000000:continue
    buf=s.get_data(); pos=-1
    while True:
        pos=buf.find(b'\xe8',pos+1)
        if pos<0 or pos+5>len(buf):break
        rva=s.VirtualAddress+pos; dest=rva+5+struct.unpack_from('<i',buf,pos+1)[0]
        if dest in targets:result[hex(dest)].append(hex(rva))
(root/'research/speed-effects-2850/direct-calls.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps(result))
