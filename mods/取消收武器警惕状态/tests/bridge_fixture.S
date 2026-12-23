.intel_syntax noprefix
.text
.globl fixture_native
.p2align 4
fixture_native:
sub rsp,8
inc dword ptr [rcx+8]
mov r10,[rsp+0x30]
vmulss xmm0,xmm2,xmm3
vaddss xmm0,xmm0,xmm1
vmovss dword ptr [r10],xmm2
.globl fixture_mid
fixture_mid:
add rsp,8
ret
nop
nop
nop
nop
nop
nop
nop
nop
.globl fixture_probe
.p2align 4
fixture_probe:
push rbx
push rbp
push rsi
push rdi
push r12
push r13
push r14
push r15
sub rsp,0x248
mov [rsp+0x28],rcx
mov [rsp+0x30],rdx
fxsave64 [rsp+0x40]
lea rax,[rip+fixture_vectors]
vmovdqu ymm0,[rax+0]
vmovdqu ymm1,[rax+32]
vmovdqu ymm2,[rax+64]
vmovdqu ymm3,[rax+96]
vmovdqu ymm4,[rax+128]
vmovdqu ymm5,[rax+160]
vmovdqu ymm6,[rax+192]
vmovdqu ymm7,[rax+224]
vmovdqu ymm8,[rax+256]
vmovdqu ymm9,[rax+288]
vmovdqu ymm10,[rax+320]
vmovdqu ymm11,[rax+352]
vmovdqu ymm12,[rax+384]
vmovdqu ymm13,[rax+416]
vmovdqu ymm14,[rax+448]
vmovdqu ymm15,[rax+480]
mov rcx,[rsp+0x30]
lea r9,[rcx+4]
mov [rsp+0x20],r9
mov rax,0x1234567812345678
mov rdx,0x1122334455667788
mov r8,0x2233445566778899
mov r11,0x33445566778899aa
mov dword ptr gs:[0x68],0x1234
push 0x202
popfq
call qword ptr [rsp+0x28]
.globl fixture_return
fixture_return:
mov rcx,[rsp+0x30]
vmovss dword ptr [rcx],xmm0
mov [rcx+0x10],r9
mov [rcx+0x18],rdx
mov [rcx+0x20],r8
mov [rcx+0x28],r11
mov [rcx+0x30],rax
pushfq
pop rax
mov [rcx+0x38],rax
mov eax,dword ptr gs:[0x68]
mov [rcx+0x40],eax
stmxcsr [rcx+0x44]
vmovdqu [rcx+0x80],ymm0
vmovdqu [rcx+0xa0],ymm1
vmovdqu [rcx+0xc0],ymm2
vmovdqu [rcx+0xe0],ymm3
vmovdqu [rcx+0x100],ymm4
vmovdqu [rcx+0x120],ymm5
vmovdqu [rcx+0x140],ymm6
vmovdqu [rcx+0x160],ymm7
vmovdqu [rcx+0x180],ymm8
vmovdqu [rcx+0x1a0],ymm9
vmovdqu [rcx+0x1c0],ymm10
vmovdqu [rcx+0x1e0],ymm11
vmovdqu [rcx+0x200],ymm12
vmovdqu [rcx+0x220],ymm13
vmovdqu [rcx+0x240],ymm14
vmovdqu [rcx+0x260],ymm15
fxsave64 [rcx+0x280]
fxrstor64 [rsp+0x40]
add rsp,0x248
pop r15
pop r14
pop r13
pop r12
pop rdi
pop rsi
pop rbp
pop rbx
ret
.globl fixture_hostile
.p2align 4
fixture_hostile:
vzeroall
fld1
sub rsp,8
mov dword ptr [rsp],0x3f80
ldmxcsr [rsp]
add rsp,8
mov dword ptr gs:[0x68],0xbad
xor eax,eax
xor ecx,ecx
xor edx,edx
xor r8d,r8d
xor r9d,r9d
xor r10d,r10d
xor r11d,r11d
ret
