"""Replay original non-looping native update in OWN process; external callbacks are counting stubs.
Never opens the game. Validates clock and completion arithmetic, not ammunition or frame events.
"""
import ctypes as c
import json
import struct
from pathlib import Path
import capstone
import pefile

ROOT = Path(__file__).resolve().parents[1]
pe = pefile.PE(str(Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')), fast_load=True)
start, size = 0x2d99a10, 0x2e6
code = bytearray(pe.get_data(start, size))
engine = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
engine.detail = True
for ins in engine.disasm(bytes(code), start):
    if ins.mnemonic == 'call':
        dest = ins.operands[0].imm
        at = len(code)
        # Unexpected sync/loop calls must crash this isolated test instead of silently passing.
        if dest == 0x2d9caa0:
            code += b'\xff\x05' + struct.pack('<i', 4096-at-6) + b'\xc3'
        else:
            code += b'\x0f\x0b'
        struct.pack_into('<i', code, ins.address-start+ins.imm_offset, at-(ins.address-start+ins.size))
    for op in ins.operands:
        if op.type == capstone.CS_OP_MEM and op.mem.base == capstone.x86_const.X86_REG_RIP:
            at = len(code)
            code += pe.get_data(ins.address+ins.size+op.mem.disp, 16)
            struct.pack_into('<i', code, ins.address-start+ins.disp_offset, at-(ins.address-start+ins.size))
assert len(code) < 4096
k = c.WinDLL('kernel32', use_last_error=True)
k.VirtualAlloc.argtypes=[c.c_void_p,c.c_size_t,c.c_ulong,c.c_ulong];k.VirtualAlloc.restype=c.c_void_p
k.VirtualProtect.argtypes=[c.c_void_p,c.c_size_t,c.c_ulong,c.POINTER(c.c_ulong)]
k.VirtualFree.argtypes=[c.c_void_p,c.c_size_t,c.c_ulong]
mem=k.VirtualAlloc(None,8192,0x3000,4)
if not mem: raise c.WinError(c.get_last_error())
try:
    c.memmove(mem,bytes(code),len(code));old=c.c_ulong()
    if not k.VirtualProtect(mem,4096,0x20,c.byref(old)):raise c.WinError(c.get_last_error())
    native=c.WINFUNCTYPE(None,c.c_void_p,c.c_float,c.c_float,c.c_ubyte,c.c_void_p)(mem)
    result=[]
    for rate in (0.5,1,1.5,2,4):
        for current in (0.0,0.1082334,1.0,2.60):
            end=c.c_float(2.666666746).value
            state=c.create_string_buffer(0x180)
            def put(off,fmt,v): c.memmove(c.addressof(state)+off,struct.pack(fmt,v),struct.calcsize(fmt))
            def get(off):return struct.unpack('<f',state.raw[off:off+4])[0]
            put(0xf0,'<f',end);put(0xf4,'<f',end);put(0x100,'<f',current);put(0x104,'<f',current);put(0x108,'<f',rate)
            count=c.c_uint32.from_address(mem+4096);count.value=0
            step=c.c_float((end-c.c_float(current).value+0.0001)/rate).value
            native(state,step,.016,1,None)
            assert get(0x100)>=end and count.value==1
            first=get(0x100)
            assert abs(get(0xfc)-current)<0.00001
            native(state,.016,.016,1,None)
            assert count.value==1 and get(0x100)==first
            result.append(dict(rate=rate,current=current,delta=step,final=first,callbacks=count.value))
    report={'status':'PASS','scope':__doc__,'cases':result}
    (ROOT/'build/update-2850/native_completion_replay.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('PASS: 20 original-native update cases reach end with one completion callback; next update does not repeat callback.')
finally:
    k.VirtualFree(mem,0,0x8000)
