"""Read-only EXE comparison. Candidate matches are NOT compatibility approval."""
from pathlib import Path
import hashlib, json, re
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64, CS_GRP_JUMP, CS_GRP_CALL
from capstone.x86 import X86_OP_MEM, X86_REG_RIP

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT / 'mods/冥想功能/research/binary_copy/CrimsonDesert.exe'
NEW = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
ENTRIES = {'火枪免装弹':['firearm_release.cpp'], '冥想功能':['release_runtime.cpp'],
 '取消收武器警惕状态':['release/sheathed_alert.cpp'],
 '无限生存与风雨项链零冷却':['dmm_bootstrap.cpp','dmm_resources.cpp','dmm_protection.cpp']}

def closure(mod, entries):
    todo=[mod/'src'/e for e in entries]; found={}
    while todo:
        p=todo.pop().resolve()
        if p in found or not p.is_file(): continue
        s=p.read_text(encoding='utf-8-sig'); found[p]=s
        for inc in re.findall(r'^\s*#include\s+"([^"]+)"',s,re.M):
            for q in [p.parent/inc,mod/'src'/inc,ROOT/'mods/冥想功能/src'/inc]:
                if q.is_file(): todo.append(q); break
    return found

def masked(md, data, rva):
    buf=bytearray(); masks=[]
    for i in md.disasm(data, rva):
        start=len(buf); buf.extend(i.bytes)
        if any(op.type==X86_OP_MEM and op.mem.base==X86_REG_RIP for op in i.operands):
            masks.extend(range(start+i.disp_offset,start+i.disp_offset+i.disp_size))
        if i.group(CS_GRP_JUMP) or i.group(CS_GRP_CALL):
            masks.extend(range(start+i.imm_offset,start+i.imm_offset+i.imm_size))
        if len(buf)>=128: break
    pattern=b''.join(b'.' if i in masks else re.escape(bytes([v])) for i,v in enumerate(buf))
    return pattern,len(buf)

def main():
    old=pefile.PE(str(OLD),fast_load=True); new=pefile.PE(str(NEW),fast_load=True)
    md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True
    code=new.sections[0].get_data(); code_rva=new.sections[0].VirtualAddress
    files={n:closure(ROOT/'mods'/n,e) for n,e in ENTRIES.items()}
    allsites=sorted({int(v,16) for f in files.values() for s in f.values()
        for v in re.findall(r'\b0x([0-9a-fA-F]{5,8})\b',s) if 0x100000<=int(v,16)<0x50db000})
    results={}
    for rva in allsites:
        data=old.get_data(rva,160); pattern,size=masked(md,data,rva)
        matches=[]
        if size>=64:
            for m in re.finditer(pattern,code,re.S):
                matches.append(hex(code_rva+m.start()))
                if len(matches)>4: break
        results[hex(rva)]={'same_at_old_rva':data[:32]==new.get_data(rva,32),'candidate_rvas':matches,'compared_bytes':size}
    fingerprint={'old_sha256':hashlib.sha256(OLD.read_bytes()).hexdigest(),
        'new_sha256':hashlib.sha256(NEW.read_bytes()).hexdigest(), 'new_version':'1.0.0.2850',
        'method':'128-byte instruction pattern; relative branches and RIP displacements masked; candidates require semantic/structure/resource validation',
        'game_files_written':False}
    for name,found in files.items():
        used={hex(int(v,16)) for s in found.values() for v in re.findall(r'\b0x([0-9a-fA-F]{5,8})\b',s)}
        sites={k:v for k,v in results.items() if k in used}
        out=ROOT/'mods'/name/'research/update-2850';out.mkdir(parents=True,exist_ok=True)
        report={**fingerprint,'sources':[str(p.relative_to(ROOT)) for p in found],'code_candidates':sites,
            'status':'old builds reject new hash; relocation candidates are not release-ready'}
        (out/'static-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(name,len(found),'sources',len(sites),'sites',sum(len(v['candidate_rvas'])==1 for v in sites.values()),'unique candidates',flush=True)

if __name__=='__main__':main()
