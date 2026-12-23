"""Execute selected original machine-code gates only in Unicorn virtual memory.

No native DLL loading, OS hooks, game process access, or filesystem calls from ASI.
Read/executable checks use a deterministic mapped-PE fixture.
"""
from pathlib import Path
import sys, struct, json, time, hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'build/python-deps'),str(ROOT.parents[1]/'mods/存档装备齿轮添加/build/python-deps')]
import pefile, unicorn, capstone
from unicorn.x86_const import *
OUT=ROOT/'research/compat-2949';OUT.mkdir(exist_ok=True)
SOURCE=ROOT/'original/CrimsonRoute.asi'
GAME=Path(r'E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe')
OLD=ROOT.parents[1]/'archive/retired-mods/劲法颜色调整/research/binary/CrimsonDesert.exe'

class Fixture:
    def __init__(self,game=GAME,mod=SOURCE):
        self.p=pefile.PE(str(mod));self.g=pefile.PE(str(game),fast_load=True)
        self.u=unicorn.Uc(unicorn.UC_ARCH_X86,unicorn.UC_MODE_64)
        self.base=self.p.OPTIONAL_HEADER.ImageBase;self.gb=self.g.OPTIONAL_HEADER.ImageBase
        self.stack=0x60000000;self.ctx=0x61000000;self.stop=0x62000000
        for p,base in [(self.p,self.base),(self.g,self.gb)]:
            self.u.mem_map(base,(p.OPTIONAL_HEADER.SizeOfImage+4095)&~4095)
            self.u.mem_write(base,p.__data__[:p.OPTIONAL_HEADER.SizeOfHeaders])
            for s in p.sections:
                if s.SizeOfRawData:self.u.mem_write(base+s.VirtualAddress,s.get_data())
        self.u.mem_map(self.stack,0x200000);self.u.mem_map(self.ctx,0x20000);self.u.mem_map(self.stop,4096)
        self.u.mem_write(self.stop,b'\xcc')
        self.u.mem_write(self.ctx,struct.pack('<QQQ',self.gb,self.gb+self.g.DOS_HEADER.e_lfanew,self.g.OPTIONAL_HEADER.SizeOfImage))
        self.calls=[]
        self.stub(0x6400,self.readable)
        self.stub(0x40d70,self.executable)
    def ret(self,value):
        u=self.u;sp=u.reg_read(UC_X86_REG_RSP);pc=struct.unpack('<Q',u.mem_read(sp,8))[0]
        u.reg_write(UC_X86_REG_RAX,value);u.reg_write(UC_X86_REG_RSP,sp+8);u.reg_write(UC_X86_REG_RIP,pc)
    def stub(self,rva,fn):
        self.u.hook_add(unicorn.UC_HOOK_CODE,lambda u,a,s,d:fn(),begin=self.base+rva,end=self.base+rva)
    def readable(self):
        a=self.u.reg_read(UC_X86_REG_RCX);n=self.u.reg_read(UC_X86_REG_RDX)
        self.ret(int(n>0 and any(lo<=a and a+n<=hi+1 for lo,hi,perm in self.u.mem_regions())))
    def executable(self):
        a=self.u.reg_read(UC_X86_REG_RCX)
        self.ret(int(any(self.gb+s.VirtualAddress<=a<self.gb+s.VirtualAddress+s.Misc_VirtualSize for s in self.g.sections if s.Characteristics&0x20000000)))
    def write32(self,rva,value):self.u.mem_write(self.base+rva,struct.pack('<I',value))
    def patch_immediates(self,start,end,mapping):
        c=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);c.detail=True
        changes=[]
        for ins in c.disasm(self.p.get_data(start,end-start),start):
            if not ins.imm_size:continue
            off=ins.address+ins.imm_offset
            val=int.from_bytes(bytes(ins.bytes)[ins.imm_offset:ins.imm_offset+ins.imm_size],'little')
            if val in mapping:
                after=mapping[val].to_bytes(ins.imm_size,'little')
                self.u.mem_write(self.base+off,after)
                changes.append(dict(instruction=hex(ins.address),rva=hex(off),size=ins.imm_size,old=hex(val),new=hex(mapping[val])))
            # LEA addresses are displacement operands, not immediate operands.
        for ins in c.disasm(self.p.get_data(start,end-start),start):
            if ins.mnemonic!='lea' or ins.disp_size!=4:continue
            if ins.disp in mapping:
                self.u.mem_write(self.base+ins.address+ins.disp_offset,struct.pack('<I',mapping[ins.disp]))
                changes.append(dict(instruction=hex(ins.address),rva=hex(ins.address+ins.disp_offset),size=4,old=hex(ins.disp),new=hex(mapping[ins.disp])))
        self.u.ctl_remove_cache(self.base+start,self.base+end)
        return changes
    def invoke(self,rva,rcx=0,rdx=0,r8=0,r9=0,timeout=20000000,count=0):
        sp=self.stack+0x1ff008
        self.u.mem_write(sp,struct.pack('<Q',self.stop))
        for reg,val in [(UC_X86_REG_RSP,sp),(UC_X86_REG_RCX,rcx),(UC_X86_REG_RDX,rdx),(UC_X86_REG_R8,r8),(UC_X86_REG_R9,r9)]:self.u.reg_write(reg,val)
        started=time.monotonic()
        try:
            pc=self.base+rva
            while True:
                self.u.emu_start(pc,self.stop,timeout=timeout,count=count)
                pc=self.u.reg_read(UC_X86_REG_RIP)
                if pc==self.stop or time.monotonic()-started>240:break
        except unicorn.UcError as ex:return dict(error=str(ex),rip=hex(self.u.reg_read(UC_X86_REG_RIP)-self.base),seconds=time.monotonic()-started)
        return dict(returned=self.u.reg_read(UC_X86_REG_RIP)==self.stop,value=self.u.reg_read(UC_X86_REG_RAX),rip=hex(self.u.reg_read(UC_X86_REG_RIP)-self.base),seconds=time.monotonic()-started)

def main():
    f=Fixture();g=f.g
    # Original signature counts independently measured from current PE tables.
    for rva,val in {0x6243f0:0,0x6243f4:1,0x6243f8:0,0x6243fc:0,0x624400:1,0x624404:1}.items():f.write32(rva,val)
    original=f.invoke(0x8d910,f.ctx,f.gb+0xda8ff0)
    patches=f.patch_immediates(0x8d910,0x8e196,{0x6aabb038:g.FILE_HEADER.TimeDateStamp,0x17fcd000:g.OPTIONAL_HEADER.SizeOfImage,0xda8fe0:0xda8ff0})
    adapted=f.invoke(0x8d910,f.ctx,f.gb+0xda8ff0)
    report=dict(original=original,experimental=adapted,changes=patches,method='Unicorn machine-code gate; only OS readability/executable-address predicates replaced with mapped-PE fixture. Not native DLL initialization or gameplay.')
    (OUT/'map-gate-experiment.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
