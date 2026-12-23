"""One raw hit only: disable before any observation; no target calls/writes."""
import re

def one_shot_setup(address):
    if isinstance(address, int):
        if not 0x10000 <= address < 0x800000000000:
            raise ValueError('Invalid instruction address')
        location = hex(address)
    elif re.fullmatch(r'[a-zA-Z0-9_]+![a-zA-Z0-9_]+', address):
        location = address  # Owned-fixture symbols only in tests.
    else:
        raise ValueError('Invalid breakpoint location')
    return ('ba e 1 ' + location + ' "bd *; .echo TRACE_HIT; '
            '~.; r rip,rcx,rdx,r8,r9,rsp,rbp; .echo TRACE_CAPTURE_END; gc"')

def binding_capture_body():
    # Both branches have RAX=the source clip resource, RDX=&resource.name.
    # Disable BOTH breakpoints before reading; no caller filter or repeated hit.
    return ('bd *; .echo TRACE_HIT; ~.; r rip,rax,rcx,rdx,r8,r9,rsp; '
            '.echo BIND_STACK; dq @rsp L9; .echo SOURCE_RESOURCE; db @rax La0; '
            '.echo SOURCE_NAME; da poi(poi(@rdx)) Lf0; .echo TRACE_CAPTURE_END; gc')

def binding_setup(base):
    if not isinstance(base, int) or not 0x10000 <= base < 0x800000000000 - 0x9fe335:
        raise ValueError('Invalid module base')
    body = binding_capture_body()
    return '; '.join('ba' + str(i) + ' e 1 ' + hex(base + rva) + ' "' + body + '"'
                     for i, rva in enumerate((0x9fdf85, 0x9fe335)))


def assignment_capture_body():
    return ('bd *; .echo TRACE_HIT; ~.; r rip,rax,rcx,rdx,r8,r9,rsp; '
            '.echo ASSIGN_STACK; dq @rsp L10; '
            '.echo ASSIGN_VTABLE; dq @rax L14; '
            '.echo ASSIGN_REQUEST; db @rdx L98; '
            '.echo TRACE_CAPTURE_END; gc')


def assignment_setup(base):
    if not isinstance(base, int) or not 0x10000 <= base < 0x800000000000 - 0x2db2908:
        raise ValueError('Invalid module base')
    body = assignment_capture_body()
    return '; '.join(f'ba{i} e 1 {hex(base+rva)} "{body}"'
                     for i, rva in enumerate((0x2db246f, 0x2db2908)))


def end_capture_body(clock_register):
    if clock_register not in ('rbx', 'rsi'):
        raise ValueError('Unsupported clock register')
    clock = '@' + clock_register
    return ('bd *; .echo TRACE_HIT; ~.; r rip,rcx,rdx,r8,r9,rbx,rsi,rsp; '
            '.echo END_CLOCK; db ' + clock + ' L130; '
            '.echo END_OWNER; dq poi(' + clock + '+18) Lc; '
            '.echo END_RESOURCE; db poi(' + clock + '+68) La0; '
            '.echo END_NAME; da poi(poi(poi(' + clock + '+68)+18)) Lf0; '
            '.echo END_STACK; kn 8; dq @rsp L10; '
            '.echo TRACE_CAPTURE_END; gc')


def end_setup(base):
    if not isinstance(base, int) or not 0x10000 <= base < 0x800000000000 - 0x2d99803:
        raise ValueError('Invalid module base')
    return '; '.join(f'ba{i} e 1 {hex(base+rva)} "{end_capture_body(reg)}"'
                     for i, (rva, reg) in enumerate(((0x2d97b8e, 'rbx'), (0x2d99803, 'rsi'))))
