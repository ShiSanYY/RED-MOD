"""One write to a validated, aligned context pointer; no target calls."""


def context_setup(address):
    if not isinstance(address, int) or not 0x10000 <= address < 0x800000000000 or address % 8:
        raise ValueError('Expected an aligned user-space pointer address')
    location = hex(address)
    return (f'ba0 w 8 {location} "bd *; .echo TRACE_HIT; '
            f'~.; r rip,rcx,rdx,r8,r9,rsp; .echo CONTEXT_VALUE; dq {location} L1; '
            '.echo CONTEXT_CALLERS; kn 8; .echo CONTEXT_STACK; dq @rsp L10; '
            '.echo TRACE_CAPTURE_END; gc"')


def record_id_setup(address):
    if not isinstance(address, int) or not 0x10100 <= address < 0x800000000000 or address % 4:
        raise ValueError('Expected an aligned user-space record ID address')
    return (f'ba0 w 4 {hex(address)} "bd *; .echo TRACE_HIT; '
            '~.; r rip,rax,rcx,rdx,rsi,rdi,r8,r9,rsp; '
            f'.echo RECORD_ID_VALUE; dd {hex(address)} L1; '
            f'.echo RECORD_BYTES; db {hex(address-0x90)} L98; '
            '.echo RECORD_CALLERS; kn 8; .echo RECORD_STACK; dq @rsp L10; '
            '.echo TRACE_CAPTURE_END; gc"')
