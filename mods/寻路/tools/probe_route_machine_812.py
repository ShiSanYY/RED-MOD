"""Run original routing in a synthetic graph, in Unicorn only (no game access)."""
import json, struct, math
from emulate_gates import Fixture, ROOT, unicorn, pefile
from unicorn.x86_const import *

class RouteFixture(Fixture):
    def __init__(self,merged=False,game=None,mod=None):
        options={'mod':ROOT/'build/reuse-8.1.2/XunLu.asi' if merged else ROOT/'research/original-8.1.2/CrimsonRoute.asi'}
        if game is not None:options['game']=game
        if mod is not None:options['mod']=mod
        super().__init__(**options)
        self.merged=merged
        self.heap=0x70000000
        self.next=self.heap
        self.u.mem_map(self.heap,0x1000000)
        self.stub(0x5920,self.readable)
        self.stub(0x32c00,self.executable)
        self.stub(0x385040,self.allocate)
        self.stub(0x385000,lambda:self.ret(0))
        self.stub(0x26a970,lambda:self.ret(0)) # diagnostic logger only
        handlers={b'memset':self.memset,b'memcpy':self.memcpy,b'memmove':self.memcpy,b'_hypot':self.hypot,b'strlen':self.strlen}
        for dll in self.p.DIRECTORY_ENTRY_IMPORT:
            for imp in dll.imports:
                if imp.name in handlers:
                    target=self.stop+0x100+len(handlers)*16
                    handlers_name=handlers.pop(imp.name)
                    self.put(imp.address,'Q',target)
                    self.u.hook_add(unicorn.UC_HOOK_CODE,lambda u,a,s,d,fn=handlers_name:fn(),begin=target,end=target)
        self.last=[]
        self.u.hook_add(unicorn.UC_HOOK_MEM_INVALID,self.invalid)
    def invalid(self,u,access,address,size,value,data):
        self.last.append(dict(access=access,address=hex(address),size=size,rip=hex(u.reg_read(UC_X86_REG_RIP)-self.base)))
        return False
    def alloc(self,n):
        a=self.next;self.next+=(n+15)&~15
        assert self.next<self.heap+0x1000000
        return a
    def allocate(self):self.ret(self.alloc(self.u.reg_read(UC_X86_REG_RCX)))
    def strlen(self):
        a=self.u.reg_read(UC_X86_REG_RCX);n=0
        while self.u.mem_read(a+n,1)!=b'\0':n+=1
        self.ret(n)
    def hypot(self):
        values=[struct.unpack('<d',(self.u.reg_read(r)&((1<<64)-1)).to_bytes(8,'little'))[0] for r in (UC_X86_REG_XMM0,UC_X86_REG_XMM1)]
        self.u.reg_write(UC_X86_REG_XMM0,int.from_bytes(struct.pack('<d',math.hypot(*values)),'little'));self.ret(0)
    def memset(self):
        a=self.u.reg_read(UC_X86_REG_RCX);v=self.u.reg_read(UC_X86_REG_RDX)&255;n=self.u.reg_read(UC_X86_REG_R8)
        self.u.mem_write(a,bytes([v])*n);self.ret(a)
    def memcpy(self):
        a=self.u.reg_read(UC_X86_REG_RCX);b=self.u.reg_read(UC_X86_REG_RDX);n=self.u.reg_read(UC_X86_REG_R8)
        self.u.mem_write(a,bytes(self.u.mem_read(b,n)));self.ret(a)
    def put(self,a,fmt,*v):self.u.mem_write(a,struct.pack('<'+fmt,*v))
    def graph(self,points,edges,road_edges_enabled=True,qualification=0x28):
        g=self.alloc(0x100);nodes=self.alloc(len(points)*0xe8)
        self.put(g,'QQQ',nodes,nodes+len(points)*0xe8,nodes+len(points)*0xe8)
        for i,p in enumerate(points):
            a=nodes+i*0xe8;self.put(a,'fff',*p)
            ns=edges[i];adj=self.alloc(max(16,len(ns)*4))
            if ns:self.put(adj,'I'*len(ns),*ns)
            self.put(a+0x10,'QQQ',adj,adj+len(ns)*4,adj+len(ns)*4)
            flags=self.alloc(16)
            self.u.mem_write(flags,bytes([int(road_edges_enabled and qualification==0x28)])*len(ns))
            self.put(a+0x28,'QQQ',flags,flags+len(ns),flags+len(ns))
            if road_edges_enabled and qualification!=0x28:
                self.put(a+qualification,'QQQ',adj,adj+len(ns)*4,adj+len(ns)*4)
        return g
    def extension(self):
        if hasattr(self,'exports'):return self.exports['xunlu_route']
        if self.merged:
            self.exports=json.loads((ROOT/'build/reuse-8.1.2/patch-manifest.json').read_text())['exports']
            return self.exports['xunlu_route']
        p=pefile.PE(str(ROOT/'build/reuse-8.1.2/connector_812.dll'))
        assert not hasattr(p,'DIRECTORY_ENTRY_IMPORT')
        delta=0x800000
        self.u.mem_map(self.base+delta,(p.OPTIONAL_HEADER.SizeOfImage+4095)&~4095)
        for s in p.sections:
            if s.SizeOfRawData:self.u.mem_write(self.base+delta+s.VirtualAddress,s.get_data())
        exports={s.name.decode():s.address+delta for s in p.DIRECTORY_ENTRY_EXPORT.symbols}
        self.exports=exports
        self.put(self.base+exports['xunlu_config'],'Q',exports['xunlu_config'])
        return exports['xunlu_route']
    def route(self,start,target,extension=False,points=None,edges=None,start_height=1,cancelled=False,road_edges_enabled=True,qualification=0x28):
        g=self.graph(points or [(0,0,0),(100,0,0),(200,0,0),(300,0,0)],edges or [[1],[0,2],[1,3],[2]],road_edges_enabled,qualification)
        a=self.alloc(16);b=self.alloc(16);out=self.alloc(0x100);cancel=self.alloc(32)
        self.put(a,'fff',*start);self.put(b,'fff',*target)
        if cancelled:
            self.put(cancel+0x10,'Q',1)
            self.stub(0x2d6d40,lambda:self.ret(1))
        self.put(out+0xe0,'QQ',out+0xf0,0)
        sp=self.stack+0x1ff008
        # Native caller's stack arguments: cancellation, connector limits, flags.
        self.put(sp+0x28,'Q',cancel)
        for off,v in [(0x30,1000.),(0x38,5.),(0x40,1000.),(0x68,4.)]:self.put(sp+off,'f',v)
        for off,v in [(0x48,start_height),(0x50,0),(0x58,0),(0x60,1),(0x70,0)]:self.put(sp+off,'Q',v)
        run=self.invoke(self.extension() if extension else 0x234980,g,a,b,out)
        begin,end=struct.unpack('<QQ',self.u.mem_read(out+8,16))
        pts=[]
        if begin and begin<=end<=begin+12000:pts=list(struct.iter_unpack('<fff',self.u.mem_read(begin,end-begin)))
        s,n=struct.unpack('<QQ',self.u.mem_read(out+0xe0,16))
        msg=bytes(self.u.mem_read(s,min(n,200))).decode(errors='replace') if s else ''
        self.result=out
        return dict(run=run,points=pts,message=msg,invalid=self.last,result_hex=bytes(self.u.mem_read(out,0x100)).hex())
    def draw(self,kind,player,player_valid=True,clear_route=False,original_projection=False):
        self.extension()
        sp=self.stack+0x1ff008;frame=sp+8
        self.put(frame+0x30c,'fff',*player)
        self.put(frame+0x1b8,'Q',1)
        self.put(frame+0x1b0,'Q',self.ctx)
        self.u.mem_write(self.base+0x39aa28,bytes(self.u.mem_read(self.result+8,24)))
        if clear_route:
            begin=struct.unpack('<Q',self.u.mem_read(self.base+0x39aa28,8))[0]
            self.put(self.base+0x39aa30,'Q',begin)
        route=list(struct.iter_unpack('<fff',self.u.mem_read(*self.vector_bytes(self.result+8))))
        pixels=self.alloc(len(route)*8)
        for i,(x,y,z) in enumerate(route):self.put(pixels+i*8,'ff',x,z)
        original=struct.pack('<QQQ',pixels,pixels+len(route)*8,pixels+len(route)*8)
        self.u.mem_write(self.base+0x39ab20,original)
        calls=[]
        def project():
            regs=(UC_X86_REG_XMM2,UC_X86_REG_XMM3) if kind=='world' else (UC_X86_REG_XMM1,UC_X86_REG_XMM2)
            words=[self.u.reg_read(r)&0xffffffff for r in regs]
            self.ret(words[0]|(words[1]<<32))
        def draw():
            stack=self.u.reg_read(UC_X86_REG_RSP)
            style_off=0x28 if kind=='world' else 0x30
            mode=struct.unpack('<Q',self.u.mem_read(stack+style_off,8))[0]
            width_reg=UC_X86_REG_XMM1 if kind=='world' else UC_X86_REG_XMM2
            width=struct.unpack('<f',(self.u.reg_read(width_reg)&0xffffffff).to_bytes(4,'little'))[0]
            p,n=self.vector_bytes(self.base+0x39ab20)
            calls.append(dict(style=mode,width=width,points=list(struct.iter_unpack('<ff',self.u.mem_read(p,n)))))
            self.ret(0)
        def position():
            for reg,val in zip((UC_X86_REG_RCX,UC_X86_REG_RDX,UC_X86_REG_R8),player):self.put(self.u.reg_read(reg),'f',val)
            self.ret(int(player_valid))
        self.stub(0x5c00,position)
        if not original_projection:self.stub(0x4c4b0 if kind=='world' else 0x253d30,project)
        else:
            # Native formulas, independently decoded from the original projection functions.
            if kind=='world':
                self.put(frame+0x3e0,'ffffff',10.,20.,1000.,800.,2.,3.)
                self.put(frame+0x408,'B',1)
                self.put(self.ctx+8,'fff',5.,10.,1.)
            else:
                self.put(frame+0x464,'f'*13,5.,10.,2.,0.,0.,1.,0.,1.,1.,1.,1.,1.,1.)
                self.put(frame+0x494,'B',1)
        self.stub(0xcbad0 if kind=='world' else 0xcc720,draw)
        for reg in (UC_X86_REG_XMM1,UC_X86_REG_XMM2):self.u.reg_write(reg,int.from_bytes(struct.pack('<f',3.),'little'))
        # All remaining original style arguments are finite and the road style is solid.
        for off in range(0x28,0x70,8):self.put(sp+off,'Q',0)
        run=self.invoke(self.exports['xunlu_'+kind],self.ctx if kind=='world' else 0,0,self.ctx,self.ctx)
        assert bytes(self.u.mem_read(self.base+0x39ab20,24))==original,'scratch vector not restored'
        return dict(run=run,calls=calls)
    def vector_bytes(self,address):
        a,b=struct.unpack('<QQ',self.u.mem_read(address,16));return a,b-a

if __name__=='__main__':
    result={}
    for name,start,ext in [('original_on_road',(0,0,0),False),('original_high',(0,200,0),False),('extension_on_road',(0,0,0),True),('extension_high',(0,200,0),True)]:
        result[name]=RouteFixture().route(start,(300,0,0),extension=ext)
    for kind in ('world','mini'):
        f=RouteFixture();r=f.route((25,200,50),(300,0,0),extension=True)
        result[kind]={'route':r,'draw':f.draw(kind,(25,200,50))}
    print(json.dumps(result,indent=2))
    (ROOT/'research/dashed-connector/native-route-probe.json').write_text(json.dumps(result,indent=2),encoding='utf8')
