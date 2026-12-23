// The native leaf has private register-liveness assumptions (R10/R11 and SIMD).
// Call it once, then preserve its complete register result except the float return.
.text
.globl meditation_npc_scale_thunk
.seh_proc meditation_npc_scale_thunk
meditation_npc_scale_thunk:
    subq $0x288, %rsp
    .seh_stackalloc 0x288
    .seh_endprologue
    movq %rcx, 0x70(%rsp)
    callq *meditation_npc_original(%rip)
    movq %rax, 0x30(%rsp)
    movq %rcx, 0x38(%rsp)
    movq %rdx, 0x40(%rsp)
    movq %r8,  0x48(%rsp)
    movq %r9,  0x50(%rsp)
    movq %r10, 0x58(%rsp)
    movq %r11, 0x60(%rsp)
    pushfq
    popq 0x68(%rsp)
    stmxcsr 0x78(%rsp)
    vmovups %ymm0, 0x80(%rsp)
    vmovups %ymm1, 0xa0(%rsp)
    vmovups %ymm2, 0xc0(%rsp)
    vmovups %ymm3, 0xe0(%rsp)
    vmovups %ymm4, 0x100(%rsp)
    vmovups %ymm5, 0x120(%rsp)
    vmovups %ymm6, 0x140(%rsp)
    vmovups %ymm7, 0x160(%rsp)
    vmovups %ymm8, 0x180(%rsp)
    vmovups %ymm9, 0x1a0(%rsp)
    vmovups %ymm10, 0x1c0(%rsp)
    vmovups %ymm11, 0x1e0(%rsp)
    vmovups %ymm12, 0x200(%rsp)
    vmovups %ymm13, 0x220(%rsp)
    vmovups %ymm14, 0x240(%rsp)
    vmovups %ymm15, 0x260(%rsp)
    vmovaps %xmm0, %xmm1
    movq 0x70(%rsp), %rcx
    callq meditation_npc_adjust
    vmovss %xmm0, 0x80(%rsp)
    ldmxcsr 0x78(%rsp)
    vmovups 0x80(%rsp), %ymm0
    vmovups 0xa0(%rsp), %ymm1
    vmovups 0xc0(%rsp), %ymm2
    vmovups 0xe0(%rsp), %ymm3
    vmovups 0x100(%rsp), %ymm4
    vmovups 0x120(%rsp), %ymm5
    vmovups 0x140(%rsp), %ymm6
    vmovups 0x160(%rsp), %ymm7
    vmovups 0x180(%rsp), %ymm8
    vmovups 0x1a0(%rsp), %ymm9
    vmovups 0x1c0(%rsp), %ymm10
    vmovups 0x1e0(%rsp), %ymm11
    vmovups 0x200(%rsp), %ymm12
    vmovups 0x220(%rsp), %ymm13
    vmovups 0x240(%rsp), %ymm14
    vmovups 0x260(%rsp), %ymm15
    movq 0x30(%rsp), %rax
    movq 0x38(%rsp), %rcx
    movq 0x40(%rsp), %rdx
    movq 0x48(%rsp), %r8
    movq 0x50(%rsp), %r9
    movq 0x58(%rsp), %r10
    movq 0x60(%rsp), %r11
    pushq 0x68(%rsp)
    popfq
    leaq 0x288(%rsp), %rsp
    retq
.seh_endproc
