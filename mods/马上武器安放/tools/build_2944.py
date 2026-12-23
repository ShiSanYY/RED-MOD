"""Build and regression-check 2944 horseback placement inside the project."""
from pathlib import Path
import sys,json,re,hashlib,shutil
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
sys.path.insert(0,str(ROOT/'tools/patch-coordination'))
from build_updates import run,flags,COMMON

def main():
 src=MOD/'src/game-2944';out=MOD/'build/game-2944';tests=MOD/'tests/game-2944'
 out.mkdir(parents=True,exist_ok=True);tests.mkdir(parents=True,exist_ok=True)
 dep=MOD/'build/0.2.9/dependency';objects=[dep/'hook.obj',dep/'zydis.obj']
 mapping=json.loads((ROOT/'research/update-2944/relocation-evidence.json').read_text('utf8'))
 names=['policy_tests','memory_tests','fade_tests','ease_tests','waist_tests','horse_world_tests','bone_tests','frame_tests','event_tests','reader_host']
 for name in names:
  text=(MOD/'tests'/(name+'.cpp')).read_text('utf8')
  text=re.sub(r'\b0x([0-9a-fA-F]{5,8})(?=[uUlL]*\b)',lambda m:mapping.get(hex(int(m[1],16)),{}).get('new',m[0]),text)
  if name=='bone_tests':text=text.replace('4096,MEM_COMMIT,PAGE_EXECUTE_READWRITE','8192,MEM_COMMIT,PAGE_EXECUTE_READWRITE').replace('int main(){','int main(){ SetErrorMode(SEM_FAILCRITICALERRORS|SEM_NOGPFAULTERRORBOX);')
  if name=='bone_tests':
   begin=text.index(' Snapshot s{};');end=text.index(' // A fake module',begin)
   text=text[:begin]+(MOD/'tests/fixes-2944/bone_reference.inl').read_text('utf8')+text[end:]
  if name=='frame_tests':text=text.replace('c.r15==','c.r13==').replace('{9,9,8,8,6,5,7}','{9,9,8,9,6,8,7}')
  (tests/(name+'.cpp')).write_text(text,encoding='utf8')
  extra=[]
  if name in ['frame_tests','event_tests']:
   fixture=name.replace('_tests','_fixture')+'.S';assembly=(MOD/'tests'/fixture).read_text('utf8')
   if name=='frame_tests':
    assembly=assembly.replace('    pushq %r15\n','    pushq %r15\n    pushq %r13\n    pushq %r14\n    pushq %rbp\n    pushq %r12\n',1)
    assembly=assembly.replace('subq $32,%rsp','subq $256,%rsp\n    leaq 96(%rsp),%rbp\n    movq %r15,127(%rbp)').replace('movq %rcx,%r15','movq %rcx,%r13').replace('(%r15)','(%r13)')
    assembly=assembly.replace('    movq 0x28(%r13),%rdi\n    addq $8,%rdi','    movq 0x60(%r13),%rax\n    vmovss 0x6c(%rax),%xmm2\n    movl (%r13),%eax')
    assembly=assembly.replace('0xb5,0x00','0xb6,0x00').replace('.space 181-','.space 182-')
    assembly=assembly.replace('leaq 0x20(%rsp),%rdx','leaq -57(%rbp),%rdx\n    movq 127(%rbp),%r15')
    assembly=assembly.replace('0x48,0x8d,0x35,0xc3,0xe5,0xbb,0x04','0x4c,0x8d,0x35,0xc7,0x35,0xc5,0x04')
    assembly=assembly.replace('addq $32,%rsp','addq $256,%rsp').replace('    popq %r15\n','    popq %r12\n    popq %rbp\n    popq %r14\n    popq %r13\n    popq %r15\n')
   (tests/fixture).write_text(assembly,encoding='utf8');extra=[tests/fixture,*objects]
  run(flags(dep,src)+['-UNDEBUG',tests/(name+'.cpp'),*extra,'-o',out/(name+'.exe')],out,'compile-'+name)
  if name!='reader_host':print(run([out/(name+'.exe')],out,'run-'+name))
 asi=out/'MaShangWuQiAnFang.asi'
 run(flags(dep,src)+['-shared',src/'runtime.cpp',*objects,'-lbcrypt','-luser32','-o',asi],out,'compile-asi')
 for host in ['load_host.exe','CrimsonDesert.exe']:
  shutil.copyfile(COMMON/'load_host.exe',out/host)
  print(run([out/host,asi,'MaShangWuQiAnFangStatus',2],out,'reject-'+host))
 (out/'BUILD.json').write_text(json.dumps({'version':'0.2.18','game_build':'1.0.0.2944','asi_sha256':hashlib.sha256(asi.read_bytes()).hexdigest(),'gameplay_verified':False,'deployed':False},indent=2),encoding='utf8')

if __name__=='__main__':main()
