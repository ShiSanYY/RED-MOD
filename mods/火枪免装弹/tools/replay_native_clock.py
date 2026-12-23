"""Run the verified leaf clock function in this OWN process using owned buffers.

No game process access, injection, files modified or game event functions called.
Default data are synthetic; --snapshot uses the bounded read-only clock capture.
"""
import argparse,ctypes as c,json,struct
from pathlib import Path
import capstone,pefile
ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--snapshot',type=Path);args=parser.parse_args()
    pe=pefile.PE(str(ROOT/'research/binary_copy/CrimsonDesert.exe'),fast_load=True)
    start=0x1eb7ee0;size=0x20f;code=bytearray(pe.get_data(start,size));md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);md.detail=True
    for ins in md.disasm(bytes(code),start):
        if ins.mnemonic=='call':raise ValueError('Unexpected non-leaf function')
        for op in ins.operands:
            if op.type==capstone.x86.X86_OP_MEM and op.mem.base==capstone.x86.X86_REG_RIP:
                original=ins.address+ins.size+op.mem.disp
                target=len(code);code+=pe.get_data(original,4)
                struct.pack_into('<i',code,ins.address-start+ins.disp_offset,target-(ins.address-start+ins.size))
    k=c.WinDLL('kernel32',use_last_error=True)
    k.VirtualAlloc.argtypes=[c.c_void_p,c.c_size_t,c.c_ulong,c.c_ulong];k.VirtualAlloc.restype=c.c_void_p
    k.VirtualProtect.argtypes=[c.c_void_p,c.c_size_t,c.c_ulong,c.POINTER(c.c_ulong)]
    k.VirtualFree.argtypes=[c.c_void_p,c.c_size_t,c.c_ulong]
    mem=k.VirtualAlloc(None,len(code),0x3000,0x04)
    if not mem:raise c.WinError(c.get_last_error())
    try:
        c.memmove(mem,bytes(code),len(code));old=c.c_ulong()
        if not k.VirtualProtect(mem,len(code),0x20,c.byref(old)):raise c.WinError(c.get_last_error())
        native=c.WINFUNCTYPE(c.c_float,c.c_void_p,c.c_float,c.c_float,c.c_float,c.c_void_p)(mem)
        if args.snapshot:
            path=args.snapshot.resolve()
            if not path.is_relative_to((ROOT/'research/runtime_observations').resolve()):raise ValueError('Not an owned snapshot')
            entries=json.loads(path.read_text())['entries'];source=str(path)
        else:
            config=bytearray(0xa0);struct.pack_into('<f',config,4,2.666667);config[0x6e]=1
            entries=[dict(index='synthetic',config_hex=config.hex(),segment_offset=0,segments_hex=struct.pack('<4f',0,0,1,0).hex(),owner_scale=1)]
            source='SYNTHETIC INPUT: not observed game data'
        results=[]
        for entry in entries:
            owner=c.create_string_buffer(1024);state=c.create_string_buffer(128)
            cfg=c.create_string_buffer(bytes.fromhex(entry['config_hex']))
            raw=b'\0'*entry['segment_offset']+bytes.fromhex(entry['segments_hex']);data=c.create_string_buffer(raw or b'\0')
            def ptr(buf,off,value):c.memmove(c.addressof(buf)+off,struct.pack('<Q',value),8)
            ptr(state,0x10,c.addressof(owner));ptr(state,0x38,c.addressof(cfg));ptr(state,0x48,c.addressof(data))
            c.memmove(c.addressof(owner)+0x27c,struct.pack('<f',entry['owner_scale']),4)
            ref=c.c_void_p(c.addressof(state))
            for speed in [1,1024]:
                remaining=c.c_float(-1)
                result=native(c.byref(ref),.25,.016,speed,c.byref(remaining))
                results.append(dict(index=entry['index'],speed=speed,advance=result,remainder=remaining.value))
        report=dict(source=source,scope='Owned-process leaf arithmetic replay only; no animation/event/transition execution',results=results)
        out=ROOT/'research'/('native_clock_replay_actual.json' if args.snapshot else 'native_clock_replay_synthetic.json')
        out.write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
    finally:k.VirtualFree(mem,0,0x8000)

if __name__=='__main__':main()
