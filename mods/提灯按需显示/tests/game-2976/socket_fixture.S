.text
.globl socket_frame,socket_store,socket_observe
socket_frame:
    movl %edx,%eax
    cmpl %edx,%edx
socket_store:
    .byte 0x89,0x81,0x58,0x02,0x00,0x00
socket_observe:
    movl 0x258(%rcx),%eax
    testl %eax,%eax
    ret
