.text
.globl resource_fixture
resource_fixture:
    movw %r9w, 0x20(%rsp)
    movq %rdx, 0x10(%rsp)
    leaq (%rcx,%rdx), %rax
    addq %r8, %rax
    addq %r9, %rax
    ret
