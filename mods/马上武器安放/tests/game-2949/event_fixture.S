.text
.globl event_frame,event_pre_site,event_post_site
event_frame:
    pushq %rbp
    pushq %rbx
    pushq %r12
    pushq %r13
    pushq %rsi
    subq $256,%rsp
    leaq 112(%rsp),%rbp
    movq %rcx,%rbx
    movq %rcx,-0x29(%rbp)
    movq %rdx,0x67(%rbp)
event_pre_site:
    .byte 0x4d,0x8b,0x68,0x08,0x41,0xbc,0xff,0xff,0xff,0xff
    .space 24,0x90
    movq %r13,%rdx
    movl $1,%r8d
    vmovss 8(%r13),%xmm3
    call event_native
    movl %eax,%esi
    movq $0,%rbx
event_post_site:
    .byte 0x48,0x8b,0x45,0x67,0x89,0x30
    .space 24,0x90
    movl (%rax),%eax
    addq $256,%rsp
    popq %rsi
    popq %r13
    popq %r12
    popq %rbx
    popq %rbp
    ret
