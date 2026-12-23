"""Current native consumers and protected ABI evidence, read-only EXE."""
from audit_2944 import *
def main():
 md=Cs(CS_ARCH_X86,CS_MODE_64);p=pefile.PE(str(NEW),fast_load=True)
 out=OUT/'feedback-2';out.mkdir(exist_ok=True)
 code=[(s.VirtualAddress,s.get_data()) for s in p.sections if s.Characteristics&0x20000000]
 targets=[0x56faff8,0x56faeb8,0x560c5a0,0x5b9c1a0,0x5b96800,0x5b2cd80,0x5d206a0]
 refs={hex(t):[] for t in targets}
 for r,b in code:
  for m in re.finditer(rb'\xe8....|[\x48\x4c][\x8b\x8d][\x05\x0d\x15\x1d\x25\x2d\x35\x3d]....',b,re.S):
   ins=m.group();target=r+m.end()+struct.unpack('<i',ins[-4:])[0]
   if target in targets:refs[hex(target)].append(r+m.start())
 save(out/'native-refs.json',refs)
 for t,rs in refs.items():
  blocks=[]
  for a in rs[:45]:
   blocks.append('\n'.join(f'{i.address:x} {i.mnemonic} {i.op_str}' for i in md.disasm(p.get_data(a,140),a)))
  (out/f'refs-{t}.asm').write_text('\n\n'.join(blocks))
 print({k:[hex(a) for a in v] for k,v in refs.items()})
if __name__=='__main__':main()
