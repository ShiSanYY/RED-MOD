.text
.globl death_fixture
.globl death_branch
death_fixture:
    cmpq $0, %rdx
death_branch:
    je allowed_path
    movl $42, %eax
    ret
allowed_path:
    movl $7, %eax
    ret
.globl output_fixture
output_fixture:
    movq %rbx, 0x10(%rsp)
    movq %r8, (%rdx)
    movw $19, (%r9)
    movq %rdx, %rax
    ret
