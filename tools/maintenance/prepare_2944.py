"""Create isolated adaptation sources; this does not package or deploy them."""
from audit_2944 import *
import shutil
def main():
 old=pefile.PE(str(OLD),fast_load=True);new=pefile.PE(str(NEW),fast_load=True)
 mapping=json.loads((OUT/'relocation-evidence.json').read_text('utf8'))
 mapping={int(k,16):int(v['new'],16) for k,v in mapping.items() if k not in ('0x10000','0x10110','0x150b14d0','0xf68b9')}
 oldhash=sha(OLD.read_bytes());newhash=sha(NEW.read_bytes());records=[]
 for name in sys.argv[1:]:
  folder,entries=SPECS[name];origin=ROOT/'mods'/name/'src'/folder;dest=ROOT/'mods'/name/'src/game-2944'
  if dest.exists():raise ValueError('Source already exists; do not overwrite edits: '+str(dest))
  files=sources(name,folder,entries);dest.mkdir(parents=True)
  for p,s in files.items():
   rel=p.relative_to(origin) if p.is_relative_to(origin) else Path(p.name)
   target=dest/rel;target.parent.mkdir(parents=True,exist_ok=True)
   s=s.replace('../skill-diagnostic/observer_host.hpp','observer_host.hpp')
   updates=[]
   def signature(match):
    rva=int(match[1],16);raw=bytes.fromhex(match[2])
    if rva not in mapping:return match[0]
    assert old.get_data(rva,len(raw))==raw,(name,p,rva,'signature differs from frozen EXE')
    updated=new.get_data(mapping[rva],len(raw));updates.append({'old_rva':hex(rva),'new_rva':hex(mapping[rva]),'old':raw.hex(),'new':updated.hex()})
    return match[0].replace(match[2],updated.hex())
   s=re.sub(r'code\(\s*0x([0-9a-fA-F]+)\s*,\s*"([0-9a-fA-F]+)"',signature,s)
   s=re.sub(r'\b0x([0-9a-fA-F]{5,8})\b',lambda m:hex(mapping[int(m[1],16)]) if int(m[1],16) in mapping else m[0],s)
   # Exact hash gate is updated only in isolated development sources.
   s=s.replace(oldhash,newhash)
   oldarray=','.join('0x'+oldhash[i:i+2] for i in range(0,64,2));newarray=','.join('0x'+newhash[i:i+2] for i in range(0,64,2))
   s=s.replace(oldarray,newarray)
   target.write_text(s,encoding='utf8')
   records.append({'mod':name,'source':str(p.relative_to(ROOT)),'destination':str(target.relative_to(ROOT)),'signatures':updates})
  save(ROOT/'mods'/name/'research/update-2944/PREPARED-SOURCE.json',{'status':'development only; ABI/readers/regressions pending','files':[r for r in records if r['mod']==name]})
 print('Prepared isolated source folders:',sys.argv[1:])
if __name__=='__main__':main()
