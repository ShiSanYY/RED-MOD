"""Audit literal protections and cross-Mod hook ranges against pinned native PE."""
from audit_2949 import *
import re,pefile,struct

def main():
    configure();mapping=json.loads((OUT/'relocation-evidence.json').read_text('utf8'))
    original=(ROOT/'tools/maintenance/validate_guards_2944.py').read_text('utf8')
    body=original[:original.index(' hooks=json.loads')]
    body=body.replace('src/game-2944','src/game-2949').replace('build/game-2944/entity_guards.hpp','src/game-2949/entity_guards.hpp')
    body=re.sub(r'\b0x([0-9a-fA-F]{5,8})(?=[uUlL]*\b)',lambda m:mapping.get(hex(int(m[1],16)),{}).get('new',m[0]),body)
    body+='\n save(OUT/"GUARD-CHECKS.json",{"checks":checks,"errors":errors})\n print("Guards",len(checks),"errors",errors)\n assert not errors\n'
    ns={'__name__':'guard_audit','__file__':__file__};exec(compile(body,__file__,'exec'),ns);ns['main']()
    pe=pefile.PE(str(NEW),fast_load=True)
    prior_hooks=json.loads((ROOT/'research/update-2944/HOOK-RANGES.json').read_text('utf8'))['hooks'];rows=[]
    for h in prior_hooks:
        old=h['rva'];rva=int(mapping.get(old,{}).get('new',old),16)
        rows.append({**h,'rva':hex(rva),'prior_rva':old,'native_bytes':pe.get_data(rva,16).hex(),'build':'1.0.0.2949'})
    for r in (0x4c44b6,0x6d7c8c):rows.append({'mod':'劲法颜色调整','rva':hex(r),'covered_bytes':8,'audit_bytes':16,'native_bytes':pe.get_data(r,16).hex(),'type':'MidHook exact 8 bytes','build':'1.0.0.2949'})
    overlaps=[]
    for i,a in enumerate(rows):
        for b in rows[:i]:
            if a['mod']!=b['mod'] and abs(int(a['rva'],16)-int(b['rva'],16))<16:overlaps.append([a,b])
    slot=0x5b62658;value=struct.unpack('<Q',pe.get_data(slot,8))[0]-pe.OPTIONAL_HEADER.ImageBase
    assert value==int(mapping['0x2e6da20']['new'],16)
    save(OUT/'HOOK-RANGES.json',{'hooks':rows,'overlaps':overlaps,'clock_slot':hex(slot),'clock_target':hex(value),'load_order':'not deterministic; shared process mutex and meditation/firearm chained vtable fixture required','third_party':'No ASIs loaded at PID29508 inventory; no third-party internals certified'})
    assert not overlaps
    print('Hooks',len(rows),'overlaps',len(overlaps))

if __name__=='__main__':main()
