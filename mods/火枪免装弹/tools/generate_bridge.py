"""Generate audited x64 save/restore bridge and owned-process test callers."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    regs=['rax','rcx','rdx','rbx','rbp','rsi','rdi','r8','r9','r10','r11','r12','r13','r14','r15']
    s=['.intel_syntax noprefix','.text','.globl firearm_bridge_entry','.p2align 4','.seh_proc firearm_bridge_entry','firearm_bridge_entry:',
       'pushfq','.seh_stackalloc 8']
    for r in regs:
        s += ['push '+r, '.seh_pushreg '+r if r in ['rbx','rbp','rsi','rdi','r12','r13','r14','r15'] else '.seh_stackalloc 8']
    s += ['sub rsp,0x448','.seh_stackalloc 0x448','fxsave64 [rsp+0x20]']
    s += [f'.seh_savexmm xmm{i},{0xc0+i*16:#x}' for i in range(6,16)]
    s += [f'vmovdqu [rsp+{0x220+i*32:#x}],ymm{i}' for i in range(16)]
    s += ['.seh_endprologue','mov eax,dword ptr gs:[0x68]','mov [rsp+0x420],eax','mov rcx,rsp','call firearm_before_step',
          'fxrstor64 [rsp+0x20]']
    s += [f'vmovdqu ymm{i},[rsp+{0x220+i*32:#x}]' for i in range(16)]
    s += ['mov eax,[rsp+0x420]','mov dword ptr gs:[0x68],eax','add rsp,0x448']
    s += ['pop '+r for r in reversed(regs)]+['popfq','jmp qword ptr [rip+firearm_original_entry]','.seh_endproc']
    # Unwind metadata describes the saved Windows nonvolatile registers.
    # Callbacks are noexcept; native continuation receives the original stack.
    (ROOT/'src/native_bridge.S').write_text('\n'.join(s)+'\n',encoding='ascii')
    s=['.intel_syntax noprefix','.text','.globl fixture_native','.p2align 4','fixture_native:',
       'inc dword ptr [rcx+8]','mov r10,[rsp+0x28]','vmulss xmm0,xmm2,xmm3','vaddss xmm0,xmm0,xmm1',
       'vmovss dword ptr [r10],xmm2','ret',
       '.globl fixture_probe','.p2align 4','fixture_probe:',
       'push rbx','push rbp','push rsi','push rdi','push r12','push r13','push r14','push r15',
       'sub rsp,0x248','mov [rsp+0x28],rcx','mov [rsp+0x30],rdx','fxsave64 [rsp+0x40]',
       'lea rax,[rip+fixture_vectors]']
    s += [f'vmovdqu ymm{i},[rax+{i*32}]' for i in range(16)]
    s += ['mov rcx,[rsp+0x30]','lea r9,[rcx+4]','mov [rsp+0x20],r9',
          'mov rax,0x1234567812345678','mov rdx,0x1122334455667788',
          'mov r8,0x2233445566778899','mov r11,0x33445566778899aa',
          'mov dword ptr gs:[0x68],0x1234','push 0x202','popfq','call qword ptr [rsp+0x28]',
          '.globl fixture_return','fixture_return:',
          'mov rcx,[rsp+0x30]','vmovss dword ptr [rcx],xmm0','mov [rcx+0x10],r9','mov [rcx+0x18],rdx',
          'mov [rcx+0x20],r8','mov [rcx+0x28],r11','mov [rcx+0x30],rax',
          'pushfq','pop rax','mov [rcx+0x38],rax',
          'mov eax,dword ptr gs:[0x68]','mov [rcx+0x40],eax','stmxcsr [rcx+0x44]']
    s += [f'vmovdqu [rcx+{0x80+i*32:#x}],ymm{i}' for i in range(16)]
    s += ['fxsave64 [rcx+0x280]','fxrstor64 [rsp+0x40]','add rsp,0x248','pop r15','pop r14','pop r13','pop r12','pop rdi','pop rsi','pop rbp','pop rbx','ret',
          '.globl fixture_hostile','.p2align 4','fixture_hostile:',
          'vzeroall','fld1','sub rsp,8','mov dword ptr [rsp],0x3f80','ldmxcsr [rsp]','add rsp,8',
          'mov dword ptr gs:[0x68],0xbad','xor eax,eax','xor ecx,ecx','xor edx,edx',
          'xor r8d,r8d','xor r9d,r9d','xor r10d,r10d','xor r11d,r11d','ret']
    (ROOT/'tests/bridge_fixture.S').write_text('\n'.join(s)+'\n',encoding='ascii')

if __name__=='__main__':main()
