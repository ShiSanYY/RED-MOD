.text
.globl fixture_frame,fixture_bow_pre,fixture_bow_post,fixture_lantern_pre,fixture_lantern_post,fixture_return
fixture_frame:
 pushq %r15
 pushq %rdi
 pushq %r12
 subq $32,%rsp
 movq %rcx,%r15
fixture_bow_pre:
 movq 0x60(%r15),%rax
 vmovss 0x64(%rax),%xmm1
fixture_lantern_pre:
 movq 0x60(%r15),%rdx
 movq 0x18(%r15),%rax
 movq %rax,%r8
 call fixture_native
fixture_return:
 movq 0x28(%r15),%rdi
 addq $8,%rdi
 cmpq $0,0x70(%r15)
 .space 32-(.-fixture_return),0x90
fixture_lantern_post:
 .byte 0x0f,0x84,0xb5,0,0,0
fixture_branch:
 movl $1,%eax
 jmp fixture_bow_post
 .space 181-(.-fixture_branch),0x90
fixture_zero:
 xorl %eax,%eax
fixture_bow_post:
 leaq 0x20(%rsp),%rdx
 addq $32,%rsp
 popq %r12
 popq %rdi
 popq %r15
 ret
