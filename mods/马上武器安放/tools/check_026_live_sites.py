"""VM_READ only; compare proposed new sites against the loaded 2850 executable."""
from pathlib import Path
import ctypes as c,json,sys
from datetime import datetime,timezone
M=Path(__file__).resolve().parents[1];sys.path.insert(0,str(M.parents[1]/'tools/maintenance'))
import live_conflict_audit as a
pid=a.process_id();modules=a.modules(pid);base=next(x['base'] for x in modules if x['name'].lower()=='crimsondesert.exe')
h=a.K.OpenProcess(0x1010,False,pid)
if not h:raise c.WinError(c.get_last_error())
try:
    rows=[]
    for rva,hex_bytes in [(0x650b68,'4d8b680841bcffffffff41387517'),(0x6513e6,'488b45678930488b9c24e0000000')]:
        data=a.read(h,base+rva,len(bytes.fromhex(hex_bytes)));assert data.hex()==hex_bytes
        rows.append({'rva':hex(rva),'bytes':data.hex(),'unmodified':True})
finally:a.K.CloseHandle(h)
out={'pid':pid,'observed_at_utc':datetime.now(timezone.utc).isoformat(),'new_sites':rows,'process_write':False}
(M/'research/refinement-0.2.6/LIVE-SITES.json').write_text(json.dumps(out,indent=2),encoding='utf8');print(json.dumps(out))
