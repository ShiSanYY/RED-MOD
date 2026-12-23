from pathlib import Path
import sys,json,hashlib
sys.dont_write_bytecode=True
from capstone import *
from capstone.x86_const import *
M=Path('E:/RED MOD/mods/黑龙2');D=M/'research/load-crash-0.3.0';S=M/'src/load-fix-0.3.2'
b=(M/'research/expanded-0.3.0/native/code/17ae080.bin').read_bytes();assert hashlib.sha256(b).hexdigest()=='a720aa277044e2fcddf84cc9628b83ee18d7be554e3e41a1ccde0f12d1d15c0c'
md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True;ins=list(md.disasm(b,0x17ae080));frame=0
for i in ins:
 if i.address>=0x17ae094:break
 if i.mnemonic=='push':frame+=8
 if i.mnemonic=='sub' and i.operands[0].reg==X86_REG_RSP:frame+=i.operands[1].imm
assert frame==120
loads=[]
for i in ins:
 if i.mnemonic=='movzx' and len(i.operands)==2 and i.operands[1].type==X86_OP_MEM and i.operands[1].mem.base==X86_REG_RSP and i.operands[1].size==1:
  displacement=i.operands[1].mem.disp;offset=displacement-frame
  if offset>=0x28:loads.append({'rva':hex(i.address),'displacement':displacement,'entry_stack_offset':offset,'argument':5+(offset-0x28)//8})
assert sorted(x['argument'] for x in loads)==[6,7,8,9,10]
i=next(x for x in ins if x.address==0x17ae1b1);assert i.operands[1].type==X86_OP_MEM and i.operands[1].mem.base==X86_REG_RSP;result_offset=i.operands[1].mem.disp-frame;argument=5+(result_offset-0x28)//8;assert result_offset==0x58 and argument==11
crash=(D/'REAL-CRASH-37744.log').read_text('utf8');assert 'rva=0x17ae1be' in crash and 'operation=1 address=0x0' in crash
report={'native_sha256':hashlib.sha256(b).hexdigest(),'frame_stack_growth':frame,'stack_byte_arguments':loads,'result_pointer_argument':argument,'result_pointer_entry_stack_offset':result_offset,'fault_rva':'0x17ae1be','old_declared_arguments':10,'correct_arguments':11,'root_cause':'Missing fifth stack flag moved output pointer from argument 11 to argument 10','game_fix_verified':False}
(D/'NATIVE-ABI-11.json').write_text(json.dumps(report,indent=2),'utf8')
p=S/'game/damage.cpp';s=p.read_text('utf-8-sig');s=s.replace('unsigned char,unsigned char,unsigned char,unsigned char,std::int64_t*','unsigned char,unsigned char,unsigned char,unsigned char,unsigned char,std::int64_t*').replace('unsigned char c,unsigned char d,std::int64_t*out','unsigned char c,unsigned char d,unsigned char e,std::int64_t*out').replace('source,a,b,c,d,out','source,a,b,c,d,e,out');s=s.replace('using Native=','// 2976 native +0x17ae1b1 reads arg11 at entry RSP+0x58. Preserve all five byte flags.\nusing Native=');p.write_text(s,'utf8')
p=S/'version.h';p.write_text(p.read_text('utf-8-sig').replace('0.3.1-trace-diagnostic','0.3.2-load-fix-test'),'utf8')
p=S/'game/crash_trace.cpp';p.write_text(p.read_text('utf-8-sig').replace('0.3.1 trace-only diagnostic','0.3.2 load-fix test'),'utf8')
p=M/'tools/build_load_fix.py';s=(M/'tools/build_load_trace.py').read_text('utf-8-sig').replace("SRC=MOD/'src/load-trace-0.3.1'","SRC=MOD/'src/load-fix-0.3.2'").replace("OUT=MOD/'build/load-trace-0.3.1-2976'","OUT=MOD/'build/load-fix-0.3.2-2976'");p.write_text(s,'utf8')
print(json.dumps(report))
