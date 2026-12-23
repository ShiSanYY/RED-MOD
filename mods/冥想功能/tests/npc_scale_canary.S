.text
.globl npc_test_capture
npc_test_capture:
    pushq %rbx
    pushq %rsi
    pushq %rdi
    subq $0xc0, %rsp
    movq %rcx, %rbx
    movq %rdx, %rdi
    movq %r8, %rsi
    vmovups %xmm6, 32(%rsp)
    vmovups %xmm7, 48(%rsp)
    vmovups %xmm8, 64(%rsp)
    vmovups %xmm9, 80(%rsp)
    vmovups %xmm10, 96(%rsp)
    vmovups %xmm11, 112(%rsp)
    vmovups %xmm12, 128(%rsp)
    vmovups %xmm13, 144(%rsp)
    vmovups %xmm14, 160(%rsp)
    vmovups %xmm15, 176(%rsp)
    vmovups npc_canary_pattern(%rip), %ymm0
    vmovups npc_canary_pattern(%rip), %ymm1
    vmovups npc_canary_pattern(%rip), %ymm2
    vmovups npc_canary_pattern(%rip), %ymm3
    vmovups npc_canary_pattern(%rip), %ymm4
    vmovups npc_canary_pattern(%rip), %ymm5
    vmovups npc_canary_pattern(%rip), %ymm6
    vmovups npc_canary_pattern(%rip), %ymm7
    vmovups npc_canary_pattern(%rip), %ymm8
    vmovups npc_canary_pattern(%rip), %ymm9
    vmovups npc_canary_pattern(%rip), %ymm10
    vmovups npc_canary_pattern(%rip), %ymm11
    vmovups npc_canary_pattern(%rip), %ymm12
    vmovups npc_canary_pattern(%rip), %ymm13
    vmovups npc_canary_pattern(%rip), %ymm14
    vmovups npc_canary_pattern(%rip), %ymm15
    movq %rdi, %rcx
    movabsq $0x1020304050607080, %r10
    movabsq $0x8070605040302010, %r11
    callq *%rbx
    movq %rax, 0(%rsi)
    movq %rcx, 8(%rsi)
    movq %rdx, 16(%rsi)
    movq %r8, 24(%rsi)
    movq %r9, 32(%rsi)
    movq %r10, 40(%rsi)
    movq %r11, 48(%rsi)
    pushfq
    popq 56(%rsi)
    vmovups %ymm0, 64(%rsi)
    vmovups %ymm1, 96(%rsi)
    vmovups %ymm2, 128(%rsi)
    vmovups %ymm3, 160(%rsi)
    vmovups %ymm4, 192(%rsi)
    vmovups %ymm5, 224(%rsi)
    vmovups %ymm6, 256(%rsi)
    vmovups %ymm7, 288(%rsi)
    vmovups %ymm8, 320(%rsi)
    vmovups %ymm9, 352(%rsi)
    vmovups %ymm10, 384(%rsi)
    vmovups %ymm11, 416(%rsi)
    vmovups %ymm12, 448(%rsi)
    vmovups %ymm13, 480(%rsi)
    vmovups %ymm14, 512(%rsi)
    vmovups %ymm15, 544(%rsi)
    vmovups 32(%rsp), %xmm6
    vmovups 48(%rsp), %xmm7
    vmovups 64(%rsp), %xmm8
    vmovups 80(%rsp), %xmm9
    vmovups 96(%rsp), %xmm10
    vmovups 112(%rsp), %xmm11
    vmovups 128(%rsp), %xmm12
    vmovups 144(%rsp), %xmm13
    vmovups 160(%rsp), %xmm14
    vmovups 176(%rsp), %xmm15
    vzeroupper
    leaq 0xc0(%rsp), %rsp
    popq %rdi
    popq %rsi
    popq %rbx
    retq
.globl npc_test_native
npc_test_native:
    incl npc_test_native_calls(%rip)
    xorl %eax, %eax
    movabsq $0x0102030405060708, %rax
    movq $1001, %rcx
    movq $1002, %rdx
    movq $1008, %r8
    movq $1009, %r9
    vmovss npc_canary_one(%rip), %xmm0
    stc
    retq
.globl npc_test_clobber
npc_test_clobber:
    vzeroupper
    movq $0, %r10
    movq $0, %r11
    vxorps %xmm1, %xmm1, %xmm1
    vxorps %xmm2, %xmm2, %xmm2
    vxorps %xmm3, %xmm3, %xmm3
    vxorps %xmm4, %xmm4, %xmm4
    vxorps %xmm5, %xmm5, %xmm5
    retq
.section .rdata,"dr"
.p2align 5
npc_canary_pattern:
    .quad 0x1122334455667788, 0x8877665544332211, 0xabcdef0123456789, 0x9876543210fedcba
npc_canary_one:
    .float 1.0
