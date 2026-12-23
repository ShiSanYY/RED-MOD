.text
.globl mount_frame,mount_pre,mount_post,old_bow_pre,old_bow_post,old_lantern_pre,old_lantern_post,old_skill
mount_frame:
    pushq %r15
    pushq %r13
    pushq %r14
    pushq %rbp
    pushq %r12
    pushq %rsi
    pushq %rdi
    subq $256,%rsp
    leaq 96(%rsp),%rbp
    movq %r15,127(%rbp)
    movq %rcx,%r13
    movq %rdx,%rdi
mount_pre:
    movq 0x18(%r13),%rcx
    vmovss 0x64(%rdx),%xmm1
    .space 24,0x90
old_bow_pre:
    movq 0x60(%r13),%rax
    vmovss 0x64(%rax),%xmm1
    .space 16,0x90
old_lantern_pre:
    movq 0x60(%r13),%rdx
    movq 0x18(%r13),%rax
    movq %rax,%rcx
    call mount_native
old_skill:
    movq 0x60(%r13),%rax
    vmovss 0x6c(%rax),%xmm2
    movl (%r13),%eax
    .space 32,0x90
    cmpl $0,%eax
old_lantern_post:
    .byte 0x0f,0x84,0xb6,0x00,0x00,0x00
branch_body:
    movl $1,%eax
    jmp branch_end
    .space 182-(.-branch_body),0x90
branch_end:
old_bow_post:
    leaq -57(%rbp),%rdx
    movq 127(%rbp),%r15
    .space 24,0x90
mount_post:
    .byte 0x4c,0x8d,0x35,0xc7,0x35,0xc5,0x04
    addq $256,%rsp
    popq %rdi
    popq %rsi
    popq %r12
    popq %rbp
    popq %r14
    popq %r13
    popq %r15
    ret
