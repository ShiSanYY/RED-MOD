.text
.globl mount_frame,mount_pre,mount_post,old_bow_pre,old_bow_post,old_lantern_pre,old_lantern_post,old_skill
mount_frame:
    pushq %r15
    pushq %rsi
    pushq %rdi
    subq $32,%rsp
    movq %rcx,%r15
    movq %rdx,%rdi
mount_pre:
    movq 0x18(%r15),%rcx
    vmovss 0x64(%rdx),%xmm1
    .space 24,0x90
old_bow_pre:
    movq 0x60(%r15),%rax
    vmovss 0x64(%rax),%xmm1
    .space 16,0x90
old_lantern_pre:
    movq 0x60(%r15),%rdx
    movq 0x18(%r15),%rax
    movq %rax,%rcx
    call mount_native
old_skill:
    movq 0x28(%r15),%rdi
    addq $8,%rdi
    .space 32,0x90
    cmpl $0,%eax
old_lantern_post:
    .byte 0x0f,0x84,0xb5,0x00,0x00,0x00
branch_body:
    movl $1,%eax
    jmp branch_end
    .space 181-(.-branch_body),0x90
branch_end:
old_bow_post:
    leaq 0x20(%rsp),%rdx
    .space 24,0x90
mount_post:
    .byte 0x48,0x8d,0x35,0xc3,0xe5,0xbb,0x04
    addq $32,%rsp
    popq %rdi
    popq %rsi
    popq %r15
    ret
