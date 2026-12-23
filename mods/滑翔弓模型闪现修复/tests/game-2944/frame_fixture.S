.text
.globl fixture_frame,fixture_bow_pre,fixture_bow_post,fixture_lantern_pre,fixture_lantern_post,fixture_return
fixture_frame:
 pushq %r15
 pushq %r13
 pushq %rbp
 pushq %rdi
 pushq %r12
 subq $256,%rsp
 leaq 96(%rsp),%rbp
 movq %r15,127(%rbp)
 movq %rcx,%r13
fixture_bow_pre:
 movq 0x60(%r13),%rax
 vmovss 0x64(%rax),%xmm1
fixture_lantern_pre:
 movq 0x60(%r13),%rdx
 movq 0x18(%r13),%rax
 movq %rax,%r8
 call fixture_native
fixture_return:
 movq 0x28(%r13),%rdi
 addq $8,%rdi
 cmpq $0,0x70(%r13)
 .space 32-(.-fixture_return),0x90
fixture_lantern_post:
 .byte 0x0f,0x84,0xb6,0,0,0
fixture_branch:
 movl $1,%eax
 jmp fixture_bow_post
 .space 182-(.-fixture_branch),0x90
fixture_zero:
 xorl %eax,%eax
fixture_bow_post:
 leaq -57(%rbp),%rdx
 movq 127(%rbp),%r15
 addq $256,%rsp
 popq %r12
 popq %rdi
 popq %rbp
 popq %r13
 popq %r15
 ret
