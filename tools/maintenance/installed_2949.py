"""Read simple exported diagnostic storage; never invoke plugin functions."""
from audit_2949 import *
import capstone,pefile,struct,time,os
from capstone.x86_const import X86_OP_MEM,X86_REG_RIP
sys.path.insert(0,str(ROOT/'mods/无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader,find_game

def main():
    game=find_game();assert game and sha(NEW.read_bytes())==NEW_HASH
    pid,base,size,path=game
    inv=json.loads((OUT/f'LIVE-{pid}.json').read_text('utf8'))
    delivered=json.loads((OUT/'FINAL-INTEGRITY.json').read_text('utf8'))['packages']
    expected={n:(r,h) for r in delivered for n,h in r['entries'].items() if n.endswith('.asi')}
    reader=Reader(pid,base,size);dis=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);dis.detail=True
    rows=[]
    try:
        for module in inv['modules']:
            name=module['name'];assert name in expected and module['sha256']==expected[name][1]
            dll=Path(module['path']);p=pefile.PE(str(dll));mb=int(module['base'],16);values={};skipped=[]
            for e in p.DIRECTORY_ENTRY_EXPORT.symbols:
                if not e.name:continue
                en=e.name.decode();code=p.get_data(e.address,48);ins=[]
                for i in dis.disasm(code,e.address):
                    ins.append(i)
                    if i.mnemonic=='ret':break
                reads=[(i.address+i.size+i.operands[1].mem.disp,i.operands[1].size) for i in ins if i.mnemonic in ('mov','movzx') and len(i.operands)==2 and i.operands[1].type==X86_OP_MEM and i.operands[1].mem.base==X86_REG_RIP]
                body=ins
                if len(ins)>=5 and [(i.mnemonic,i.op_str) for i in ins[:2]]==[('push','rbp'),('mov','rbp, rsp')] and (ins[-2].mnemonic,ins[-2].op_str)==('pop','rbp'):
                    body=ins[2:-2]+ins[-1:]
                if len(reads)!=1 or ins[-1].mnemonic!='ret' or any(i.mnemonic not in ('mov','movzx','ret','nop') for i in body):skipped.append(en);continue
                rva,n=reads[0];assert n in (1,2,4,8) and 0<rva<p.OPTIONAL_HEADER.SizeOfImage
                length=ins[-1].address+ins[-1].size-e.address
                assert reader.read(mb+e.address,length)==code[:length]
                values[en]=int.from_bytes(reader.read(mb+rva,n),'little')
            rows.append({'module':module,'version':expected[name][0]['version'],'diagnostics':values,'non_simple_exports_not_called':skipped})
            print(name,json.dumps(values),flush=True)
    finally:reader.close()
    report={'pid':pid,'game_sha256':NEW_HASH,'modules':rows,'not_loaded':sorted(set(expected)-{m['name'] for m in inv['modules']}),'game_writes':False,'method':'Read verified simple getter storage only; no exported function calls','gameplay_verified':False}
    save(OUT/f'INSTALLED-{pid}.json',report)
    logs=[ROOT/'mods/技能升级解限和派遣任务要求解除/research/runtime/JiNeng.log',ROOT/'mods/马上武器安放/research/runtime/MaShangWuQiAnFang.jsonl',Path(os.environ['LOCALAPPDATA'])/'CrimsonMeditation/CrimsonMeditation.jsonl']
    folder=OUT/f'installed-{pid}';folder.mkdir(exist_ok=True)
    for p in logs:
        if p.exists():(folder/p.name).write_bytes(p.read_bytes())

if __name__=='__main__':main()
