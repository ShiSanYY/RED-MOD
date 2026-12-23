"""Execute current visibility hook instruction spans in an owned fixture."""
from build_visibility_2944 import ROOT,run,flags
import sys
sys.path.insert(0,str(ROOT/'tools/maintenance'))
from audit_2944 import pefile,NEW,save,sha

def main():
 mod=ROOT/'mods/滑翔弓模型闪现修复';tests=mod/'tests/game-2944';out=mod/'build/game-2944'
 source=(mod/'tests/frame_tests.cpp').read_text('utf8')
 source=source.replace('0x49,0x8b,0x47,0x60','0x49,0x8b,0x45,0x60').replace('post[]={0x48,0x8d,0x54,0x24,0x20}','post[]={0x48,0x8d,0x55,0xc7,0x4c,0x8b,0x7d,0x7f}')
 source=source.replace('fixture_bow_post,post,5','fixture_bow_post,post,8').replace('fixture_bow_post,ba,5','fixture_bow_post,ba,8').replace('exact 9/5-byte sites','2944 exact 9/8-byte bow sites')
 (tests/'frame_tests.cpp').write_text(source,encoding='utf8')
 assembly=(mod/'tests/frame_fixture.S').read_text('utf8')
 assembly=assembly.replace(' pushq %r15\n',' pushq %r15\n pushq %r13\n pushq %rbp\n',1)
 assembly=assembly.replace(' subq $32,%rsp\n movq %rcx,%r15',' subq $256,%rsp\n leaq 96(%rsp),%rbp\n movq %r15,127(%rbp)\n movq %rcx,%r13')
 assembly=assembly.replace('(%r15)','(%r13)').replace('0xb5,0,0,0','0xb6,0,0,0').replace('.space 181-','.space 182-')
 assembly=assembly.replace(' leaq 0x20(%rsp),%rdx\n addq $32,%rsp',' leaq -57(%rbp),%rdx\n movq 127(%rbp),%r15\n addq $256,%rsp')
 assembly=assembly.replace(' popq %r15\n',' popq %rbp\n popq %r13\n popq %r15\n')
 (tests/'frame_fixture.S').write_text(assembly,encoding='utf8')
 dep=mod/'build/patch-coordination-1.0.1/dependency'
 run(flags(dep,mod/'src/game-2944')+[tests/'frame_tests.cpp',tests/'frame_fixture.S',dep/'hook.obj',mod/'build/patch-coordination-1.0.1/zydis.obj','-o',out/'frame_tests.exe'],out,'compile-frame-2944')
 result=run([out/'frame_tests.exe'],out,'frame-regression-2944');print(result)
 # Disassemble frozen game spans independently of the fixture source.
 from capstone import Cs,CS_ARCH_X86,CS_MODE_64
 p=pefile.PE(str(NEW),fast_load=True);md=Cs(CS_ARCH_X86,CS_MODE_64);rows=[]
 for rva,n in [(0xad25f1,9),(0xad2728,8),(0xad2602,8),(0xad265e,6)]:
  raw=p.get_data(rva,n);instructions=list(md.disasm(raw,rva));assert sum(i.size for i in instructions)==n
  rows.append({'rva':hex(rva),'length':n,'bytes':raw.hex(),'instructions':[i.mnemonic+' '+i.op_str for i in instructions]})
 save(mod/'research/update-2944/FRAME-REGRESSION.json',{'result':result.strip(),'sites':rows,'scope':'owned fixture, six bow/lantern/synthetic observer orders; 60000 calls. Not meditation production integration or game execution.','fixture_sha256':sha((tests/'frame_fixture.S').read_bytes())})

if __name__=='__main__':main()
