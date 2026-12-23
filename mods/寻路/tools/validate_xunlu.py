"""Independent machine-code and native-PE checks; never loads an ASI into Windows."""
from emulate_gates import *
import configparser, gc
from build_xunlu import BUILD, SOURCE_HASH, GAME_HASH
REPORT=OUT/'VALIDATION.json'
if '--connector' in sys.argv:
    BUILD=ROOT/'build/reuse-0.1.1'
    OUT=ROOT/'research/dashed-connector'
    REPORT=OUT/'VALIDATION.json'
rows=[]
def check(name,ok,details=None):
    rows.append(dict(name=name,passed=bool(ok),details=details));print(name, bool(ok),flush=True)
    assert ok,name
def result(f,name,rva,args,expected):
    r=f.invoke(rva,*args);check(name,r.get('returned') and r.get('value')==expected,r)
def counts(f):
    for r,v in {0x6243f0:0,0x6243f4:1,0x6243f8:0,0x6243fc:0,0x624400:1,0x624404:1}.items():f.write32(r,v)
def slice_run(f,start,stops,regs={},writes={}):
    hits=[];hooks=[]
    for r in stops:
        def stop(u,a,s,d):hits.append(a-f.base);u.emu_stop()
        hooks.append(f.u.hook_add(unicorn.UC_HOOK_CODE,stop,begin=f.base+r,end=f.base+r))
    for reg,v in regs.items():f.u.reg_write(reg,v)
    for address,data in writes.items():f.u.mem_write(address,data)
    f.u.emu_start(f.base+start,f.stop,timeout=20000000)
    for h in hooks:f.u.hook_del(h)
    assert hits,'slice did not reach expected boundary'
    return hits[-1]

def main():
    manifest=json.loads((BUILD/'patch-manifest.json').read_text())
    raw=(BUILD/'XunLu.asi').read_bytes();src=SOURCE.read_bytes()
    check('input and candidate hashes',hashlib.sha256(src).hexdigest()==SOURCE_HASH and hashlib.sha256(raw).hexdigest()==manifest['sha256'] and hashlib.sha256(GAME.read_bytes()).hexdigest()==GAME_HASH)
    allowed=set();reverse=bytearray(raw)
    for x in manifest['patches']:
        a=x['offset'];b=bytes.fromhex(x['before']);n=bytes.fromhex(x['after'])
        assert src[a:a+len(b)]==b and raw[a:a+len(n)]==n
        assert not allowed&set(range(a,a+len(n)));allowed.update(range(a,a+len(n)));reverse[a:a+len(b)]=b
    if manifest.get('extension'):
        check('complete patch accounting; original bytes reversible and appended image bound',bytes(reverse[:len(src)])==src and hashlib.sha256(raw[len(src):]).hexdigest()==manifest['appended_sha256'])
    else:check('complete patch accounting; all other bytes unchanged',bytes(reverse)==src and len(raw)==len(src))
    p=pefile.PE(data=raw);original=pefile.PE(data=src)
    check('PE checksum and original section structure',p.verify_checksum() and [(s.Name,s.VirtualAddress,s.SizeOfRawData) for s in p.sections[:len(original.sections)]]==[(s.Name,s.VirtualAddress,s.SizeOfRawData) for s in original.sections] and len(p.sections)==len(original.sections)+(3 if manifest.get('extension') else 0))
    def config(b):
        c=configparser.ConfigParser(interpolation=None);c.read_string(b.decode('utf8'));return c
    external=config((BUILD/'XunLu.ini').read_bytes());embedded=config(p.get_data(0x532340,4500))
    check('missing INI has same restricted embedded defaults',dict(external)==dict(embedded))
    for c in [external,embedded]:
        assert all(not v for sec in c.values() for k,v in sec.items() if 'hotkey' in k or k=='manualroutemodifier')
        assert all(c[s]['Enabled']=='0' for s in ['WorldRoute','AutoMove','MapMarkers','WorldLocations','World','Navigation','RouteInformation','TravelHistory','API'])
        assert all(c[s]['Enabled']=='1' for s in ['WorldMap','Minimap']) and c['Routing']['AutomaticRouting']=='1'
    check('retained maps and automatic target routing; removed feature defaults',True)
    refs=json.loads((ROOT/'research/original-8.0.1/code/refs.json').read_text())
    check('all known SendInput machine-code references disabled',all(p.get_data(x[0],2) not in [b'\xff\x15',b'\xff\x25'] for x in refs if x[1]==0x628818))
    f=Fixture();counts(f)
    result(f,'original rejects current world map',0x8d910,[f.ctx,f.gb+0xda8ff0],0)
    del f;gc.collect()
    f=Fixture(mod=BUILD/'XunLu.asi');counts(f)
    result(f,'adapted world map full native contract',0x8d910,[f.ctx,f.gb+0xda8ff0],5)
    result(f,'minimap full native contract',0x41770,[f.ctx,f.gb+0xe13d80],1)
    result(f,'main menu native contract',0x41fe0,[f.gb,f.g.OPTIONAL_HEADER.SizeOfImage,f.gb+0xb3bf20],1)
    for delta,expected in [(0x4f,0x9b3370),(0x7d,0x8b4510),(0xbf,0x4f8220),(0x12a,0x9b22a0)]:
        rva=0xb3bf20+delta;b=f.g.get_data(rva,5)
        check('main menu native call '+hex(delta),b[0]==0xe8 and rva+5+struct.unpack('<i',b[1:])[0]==expected)
    # Failure mutations affect independent host fixture, never guard implementation.
    for name,address,bad in [('wrong PE timestamp',f.gb+f.g.DOS_HEADER.e_lfanew+8,b'\0'*4),('wrong image size',f.ctx+16,struct.pack('<Q',0x12345000)),('changed world map state field',f.gb+0xda8ff0+0x65+3,b'\0'),('changed world map pointer field',f.gb+0xda8ff0+0x728+3,b'\0')]:
        before=bytes(f.u.mem_read(address,len(bad)));assert before!=bad;f.u.mem_write(address,bad)
        result(f,'reject '+name,0x8d910,[f.ctx,f.gb+0xda8ff0],0)
        f.u.mem_write(address,before)
    f.write32(0x624404,2)
    result(f,'reject ambiguous world signature',0x8d910,[f.ctx,f.gb+0xda8ff0],0);f.write32(0x624404,1)
    result(f,'reject wrong world entry',0x8d910,[f.ctx,f.gb+0xda8ff0+16],0)
    for name,rva,target,args in [('minimap',0x41770,f.gb+0xe13d80,[f.ctx,f.gb+0xe13d80]),('menu',0x41fe0,f.gb+0xb3bf20,[f.gb,f.g.OPTIONAL_HEADER.SizeOfImage,f.gb+0xb3bf20])]:
        before=bytes(f.u.mem_read(target,1));f.u.mem_write(target,b'\xcc')
        result(f,'reject changed '+name+' entry',rva,args,0);f.u.mem_write(target,before)
    for rva in [0x54520,0x6a40,0x134230,0x1344b0,0x16320,0x13e690,0x14fbf0,0x157d50,0x6c00,0x2bd768]:
        result(f,'disabled entry '+hex(rva),rva,[0xdeadbeef,0xdeadbeef,0xdeadbeef,0xdeadbeef],0)
    # Simulate actual map initialization blocks with original game pointer and occupied pointer.
    # Only atomic slot installation and logger are substituted; callbacks are not game-run tests.
    installations=[];logs=[]
    def install():
        address=f.u.reg_read(UC_X86_REG_RCX);old=f.u.reg_read(UC_X86_REG_RDX);new=f.u.reg_read(UC_X86_REG_R8)
        actual=struct.unpack('<Q',f.u.mem_read(address,8))[0]
        assert actual==old
        f.u.mem_write(address,struct.pack('<Q',new));installations.append((address,old,new));f.ret(1)
    def logger():
        address=f.u.reg_read(UC_X86_REG_RDX);text=bytes(f.u.mem_read(address,100)).split(b'\0')[0].decode('ascii');logs.append(text);f.ret(0)
    f.stub(0x7150,install);f.stub(0x329bf0,logger)
    for name,start,stop,slot,target,callback,flag,regs in [
        ('world',0x1bfac5,0x1bdccc,0x566ff90,0xda8ff0,0x151d50,0x62443f,{UC_X86_REG_R13:f.gb+0xda8ff0,UC_X86_REG_RBX:f.gb+0x566ff90}),
        ('minimap',0x1bfd18,0x1bfa90,0x5674520,0xe13d80,0x152780,0x62443e,{UC_X86_REG_RDI:f.gb+0xe13d80,UC_X86_REG_RSI:f.gb+0x5674520})]:
        for occupied in [False,True]:
            installations.clear();logs.clear();actual=f.gb+target if not occupied else f.gb+target+16
            slice_run(f,start,[stop],dict(regs,**{})|{UC_X86_REG_RSP:f.stack+0x1fe000}, {f.gb+slot:struct.pack('<Q',actual)})
            enabled=bytes(f.u.mem_read(f.base+flag,1))[0]
            if occupied:check(name+' refuses occupied slot with diagnostic',not installations and enabled==0 and any('unknown_refused' in x for x in logs),logs[:])
            else:check(name+' installs once with original callback chain',installations==[(f.gb+slot,f.gb+target,f.base+callback)] and enabled==1)
            f.u.mem_write(f.gb+slot,struct.pack('<Q',f.gb+target))
    # Live inventory and current delivered binary hash comparison.
    live=json.loads((ROOT/'research/compat-2949/live-before.json').read_text(encoding='utf8'))
    check('both live map slots unmodified; no recorded hook overlap',all(s['original'] and not s['overlap'] and bytes.fromhex(s['entry_bytes'])==f.g.get_data(int(s['expected'],16)-f.gb,68) for s in live['slots']))
    (OUT/'VALIDATION.json').write_text(json.dumps(dict(asi_sha256=manifest['sha256'],ini_sha256=manifest['ini_sha256'],game_sha256=GAME_HASH,checks=rows,offline_passed=True,actual_load=False,gameplay_accepted=False,limitations=['Unicorn OS predicates use mapped-PE fixture','No complete Windows loader/renderer initialization test','No in-game target cancellation, route drawing or mod combination acceptance']),ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
    try:main()
    except Exception as ex:
        REPORT.write_text(json.dumps(dict(offline_passed=False,error=repr(ex),checks=rows),ensure_ascii=False,indent=2),encoding='utf8');raise
