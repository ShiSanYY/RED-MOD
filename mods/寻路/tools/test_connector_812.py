"""Regression against compiled production ASI plus original native route code."""
from probe_route_machine_812 import *
import hashlib
checks=[]
def require(name,passed,detail=None):
    checks.append(dict(name=name,passed=bool(passed),detail=detail));assert passed,name
def ok(r):return r['run'].get('returned') and (r['run']['value']&255)==1 and not r['invalid']
def main():
    original=RouteFixture().route((0,0,0),(300,0,0))
    normal=RouteFixture(merged=True).route((0,0,0),(300,0,0),extension=True)
    require('normal native road unchanged',ok(normal) and normal['points']==original['points'])
    missing=RouteFixture().route((25,200,50),(300,0,0))
    require('original off-road failure reproduced',missing['run'].get('returned') and not missing['points'])
    for qualification in (0x40,0x58):
        original=RouteFixture().route((0,0,0),(300,0,0),qualification=qualification)
        retry=RouteFixture(merged=True).route((25,200,50),(300,0,0),extension=True,qualification=qualification)
        require('native additional road qualification '+hex(qualification),ok(original) and ok(retry) and retry['points'][0]==(25.,0.,0.),retry)
    for kind in ('world','mini'):
        for scenario in ('fallback','normal','invalid_player','cleared','native_projection'):
            f=RouteFixture(merged=True)
            start=(0,0,0) if scenario=='normal' else (25,200,50)
            r=f.route(start,(300,0,0),extension=True)
            require(kind+' '+scenario+' valid road suffix',ok(r))
            d=f.draw(kind,start,player_valid=scenario!='invalid_player',clear_route=scenario=='cleared',original_projection=scenario=='native_projection')
            require(kind+' '+scenario+' adapter returns',d['run'].get('returned'),d)
            calls=d['calls'];expected=2 if scenario in ('fallback','native_projection') else 1
            require(kind+' '+scenario+' only expected draw calls',len(calls)==expected,d)
            require(kind+' '+scenario+' main road remains solid',calls[0]['style']==0 and calls[0]['width']==3 and calls[0]['points']==[(p[0],p[2]) for p in r['points']])
            if expected==2:
                line=calls[1]
                # Original config parser 0x54eba assigns enum 2 to literal Dashed;
                # original renderer 0x10eb2c branches on 2 into dash segmentation.
                require(kind+' native dashed enum and thin width',line['style']==2 and line['width']==1.25 and len(line['points'])==2)
                want=(25.,50.) if scenario=='fallback' else ((550.,300.) if kind=='world' else (40.,-80.))
                require(kind+' current position projection',line['points'][0]==want,line)
                require(kind+' connector ends at road start',line['points'][1]==calls[0]['points'][0])
        for start, target, expected_lines in (
            ((0, 0, 0), (300, 0, 25), 2),
            ((25, 200, 50), (300, 0, 25), 3),
        ):
            fixture=RouteFixture(merged=True)
            result=fixture.route(start,target,extension=True)
            require(kind+' off-road destination finds a road endpoint',ok(result),result)
            drawn=fixture.draw(kind,start)
            require(kind+' off-road connector count',
                    drawn['run'].get('returned') and len(drawn['calls'])==expected_lines,drawn)
            require(kind+' terminal connector is thin and dashed',
                    drawn['calls'][-1]['style']==2 and drawn['calls'][-1]['width']==1.25)
            require(kind+' terminal connector reaches destination',
                    drawn['calls'][-1]['points']==[(300.,0.),(300.,25.)],drawn)
            if expected_lines==3:
                require(kind+' first connector remains thin and dashed',
                        drawn['calls'][1]['style']==2 and
                        drawn['calls'][1]['points']==[(25.,50.),(25.,0.)])
    f=RouteFixture(merged=True)
    r=f.route((25,200,50),(300,0,0),extension=True)
    require('fallback setup',ok(r))
    r=f.route((25,0,0),(300,0,0),extension=True)
    d=f.draw('world',(25,0,50))
    require('new normal route clears matching fallback identity',len(d['calls'])==1,d)
    f=RouteFixture(merged=True)
    r=f.route((25,200,50),(300,0,0),extension=True,cancelled=True)
    require('cancelled request never fabricates a route',r['run'].get('returned') and not (r['run']['value']&255) and not r['points'],r)
    f=RouteFixture(merged=True)
    r=f.route((25,200,50),(300,0,0),extension=True,road_edges_enabled=False)
    require('no eligible roads remains failure',r['run'].get('returned') and not (r['run']['value']&255) and not r['points'],r)
    f=RouteFixture(merged=True)
    r=f.route((25,200,50),(300,0,0),extension=True,points=[(0,0,0),(100,0,0),(200,0,0),(300,0,0),(25,200,45),(30,200,45)],edges=[[1],[0,2],[1,3],[2],[5],[4]])
    require('nearest disconnected road skipped for valid suffix',ok(r) and r['points'][0]==(25.,0.,0.),r)
    f=RouteFixture(merged=True);r=f.route((0,0,0),(300,0,0),extension=True)
    begin=struct.unpack('<Q',f.u.mem_read(f.result+8,8))[0]
    f.put(begin+12+4,'f',200.)
    f.put(f.stack+0x1ff008+0x28,'Q',f.base+0x478dc0)
    f.u.reg_write(UC_X86_REG_XMM1,int.from_bytes(struct.pack('<f',300.),'little'))
    bad=f.invoke(0xe51c0,f.result,0,1,0)
    a,b=struct.unpack('<QQ',f.u.mem_read(f.result+8,16))
    require('native internal wall rejection retained',bad.get('returned') and not (bad['value']&255) and a==b and f.u.mem_read(f.result,1)==b'\0',bad)
    f=RouteFixture(merged=True)
    raw=f.p.get_data(0x54eba,4)
    require('dash enum independently bound to original parser',raw==bytes.fromhex('c6454402'),raw.hex())
    manifest=json.loads((ROOT/'build/reuse-8.1.2/patch-manifest.json').read_text())
    p=f.p
    require('merged executable pages not writable',all(not (s.Characteristics&0x20000000 and s.Characteristics&0x80000000) for s in p.sections[-3:]))
    require('extension unwind coverage',len(p.DIRECTORY_ENTRY_EXCEPTION)>6441)
    # Windows maps the actual PE without resolving imports or executing DllMain.
    import ctypes as c
    kernel=c.WinDLL('kernel32',use_last_error=True);nt=c.WinDLL('ntdll')
    kernel.LoadLibraryExW.argtypes=[c.c_wchar_p,c.c_void_p,c.c_ulong];kernel.LoadLibraryExW.restype=c.c_void_p
    kernel.FreeLibrary.argtypes=[c.c_void_p];kernel.FreeLibrary.restype=c.c_int
    nt.RtlLookupFunctionEntry.argtypes=[c.c_ulonglong,c.POINTER(c.c_ulonglong),c.c_void_p];nt.RtlLookupFunctionEntry.restype=c.c_void_p
    module=kernel.LoadLibraryExW(str(ROOT/'build/reuse-8.1.2/XunLu.asi'),None,1)
    require('Windows PE mapping without DllMain',bool(module),c.get_last_error() if not module else None)
    try:
        for name,rva in manifest['exports'].items():
            if name=='xunlu_config':
                require('mapped PIC config uses correct RVA',c.c_ulonglong.from_address(module+rva).value==rva)
                continue
            image_base=c.c_ulonglong()
            entry=nt.RtlLookupFunctionEntry(module+rva,c.byref(image_base),None)
            values=struct.unpack('<III',c.string_at(entry,12)) if entry else ()
            require('Windows unwind lookup '+name,bool(entry) and image_base.value==module and values[0]==rva,values)
    finally:kernel.FreeLibrary(module)
    report=dict(offline_passed=True,asi_sha256=manifest['asi_sha256'],cpp_sha256=manifest['extension_source_sha256'],checks=checks,
                limitations=['Routing executes original machine code with synthetic road graphs, not live map data.',
                'Original projection routines tested; GPU draw submission is captured, not displayed.',
                'PE mapping/unwind checked without DllMain. ASI initialization, whole worker publication and gameplay require user test.'])
    (ROOT/'research/original-8.1.2/CONNECTOR-TESTS.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print('PASS',len(checks),'checks',manifest['asi_sha256'])
if __name__=='__main__':main()
