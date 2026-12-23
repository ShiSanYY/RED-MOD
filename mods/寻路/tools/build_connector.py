"""Compile and append a PIC extension; retain original hooks and loader entry."""
from pathlib import Path
import hashlib,json,os,struct,subprocess
import pefile
ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'build/reuse-0.1.1'
def sha(data):return hashlib.sha256(data).hexdigest()
def align(x,a):return (x+a-1)//a*a
def main():
    BUILD.mkdir(exist_ok=True)
    env=os.environ|{'ZIG_GLOBAL_CACHE_DIR':str(ROOT/'build/zig-global'),'ZIG_LOCAL_CACHE_DIR':str(ROOT/'build/zig-local')}
    zig=ROOT.parents[1]/'mods/冥想功能/.venv/Lib/site-packages/ziglang/zig.exe'
    helper=ROOT/'build/connector.dll'
    subprocess.run([str(zig),'c++',str(ROOT/'src/connector.cpp'),'-o',str(helper),'-target','x86_64-windows-gnu','-shared','-nostdlib','-ffreestanding','-fno-exceptions','-fno-rtti','-fno-stack-protector','-fno-builtin','-fno-math-errno','-fms-extensions','-O2','-Wl,--entry,xunlu_entry'],env=env,check=True)
    raw=(ROOT/'build/reuse-0.1.0/XunLu.asi').read_bytes()
    assert sha(raw)=='4a110c14f0385ee03d7e8e03c44619455ef9ec7c92af4ea6ccd3e886db4e44b6'
    p=pefile.PE(data=raw);h=pefile.PE(str(helper))
    assert not hasattr(h,'DIRECTORY_ENTRY_IMPORT') and not hasattr(h,'DIRECTORY_ENTRY_BASERELOC')
    assert not h.OPTIONAL_HEADER.DATA_DIRECTORY[9].VirtualAddress
    delta=align(p.OPTIONAL_HEADER.SizeOfImage,4096)
    exports={s.name.decode():delta+s.address for s in h.DIRECTORY_ENTRY_EXPORT.symbols}
    data_section=next(s for s in h.sections if s.Name.rstrip(b'\0')==b'.data')
    pdata_section=next(s for s in h.sections if s.Name.rstrip(b'\0')==b'.pdata')
    data_rva=data_section.VirtualAddress;table_rva=pdata_section.VirtualAddress
    assert data_rva<table_rva and align(data_section.Misc_VirtualSize,4096)<=table_rva-data_rva
    image=bytearray(h.get_memory_mapped_image());image.extend(b'\0'*max(0,table_rva-len(image)))
    struct.pack_into('<Q',image,exports['xunlu_config']-delta,exports['xunlu_config'])
    unwind=[(e.struct.BeginAddress,e.struct.EndAddress,e.struct.UnwindData) for e in p.DIRECTORY_ENTRY_EXCEPTION]
    for e in h.DIRECTORY_ENTRY_EXCEPTION:
        x=e.struct;assert h.get_data(x.UnwindData,1)[0]>>3==0,'unsupported unwind handler or chain'
        unwind.append((delta+x.BeginAddress,delta+x.EndAddress,delta+x.UnwindData))
    unwind.sort();assert all(a[1]<=b[0] for a,b in zip(unwind,unwind[1:]))
    table=b''.join(struct.pack('<III',*x) for x in unwind)
    sections=[(b'.xlcode',0,data_rva,bytes(image[:data_rva]),0x60000020),
              (b'.xldata',data_rva,table_rva-data_rva,bytes(image[data_rva:table_rva]),0xc0000040),
              (b'.xltable',table_rva,len(table),table,0x40000040)]
    out=bytearray(raw);header=p.sections[-1].get_file_offset()+40
    assert header+len(sections)*40<=p.OPTIONAL_HEADER.SizeOfHeaders
    for i,(name,rva,virtual_size,content,flags) in enumerate(sections):
        offset=align(len(out),p.OPTIONAL_HEADER.FileAlignment);out.extend(b'\0'*(offset-len(out)))
        size=align(len(content),p.OPTIONAL_HEADER.FileAlignment)
        out.extend(content+b'\0'*(size-len(content)))
        struct.pack_into('<8sIIIIIIHHI',out,header+i*40,name,virtual_size,delta+rva,size,offset,0,0,0,0,flags)
    def setfield(obj,name,value,fmt='I'):struct.pack_into('<'+fmt,out,obj.get_field_absolute_offset(name),value)
    setfield(p.FILE_HEADER,'NumberOfSections',p.FILE_HEADER.NumberOfSections+3,'H')
    setfield(p.OPTIONAL_HEADER,'SizeOfImage',align(delta+table_rva+len(table),4096))
    setfield(p.OPTIONAL_HEADER,'SizeOfCode',p.OPTIONAL_HEADER.SizeOfCode+data_rva)
    setfield(p.OPTIONAL_HEADER,'SizeOfInitializedData',p.OPTIONAL_HEADER.SizeOfInitializedData+table_rva-data_rva+align(len(table),512))
    setfield(p.OPTIONAL_HEADER.DATA_DIRECTORY[3],'VirtualAddress',delta+table_rva)
    setfield(p.OPTIONAL_HEADER.DATA_DIRECTORY[3],'Size',len(table))
    callsites={0x34d456:(0x2f49c0,'xunlu_route'),0x34d732:(0x2f49c0,'xunlu_route'),
               0x44a919:(0x2f49c0,'xunlu_route'),0x188be7:(0x111710,'xunlu_world'),0x18b276:(0x112360,'xunlu_mini')}
    for site,(original,name) in callsites.items():
        off=p.get_offset_from_rva(site)
        assert raw[off:off+5]==b'\xe8'+struct.pack('<i',original-site-5)
        out[off:off+5]=b'\xe8'+struct.pack('<i',exports[name]-site-5)
    ini=(ROOT/'build/reuse-0.1.0/XunLu.ini').read_bytes().replace(b'XunLu 0.1.0',b'XunLu 0.1.1')
    off=p.get_offset_from_rva(0x532340)
    out[off:off+4500]=raw[off:off+4500].replace(b'XunLu 0.1.0',b'XunLu 0.1.1')
    q=pefile.PE(data=bytes(out));setfield(q.OPTIONAL_HEADER,'CheckSum',q.generate_checksum())
    src=(ROOT/'original/CrimsonRoute.asi').read_bytes();patches=[];i=0
    while i<len(src):
        if out[i]==src[i]:i+=1;continue
        a=i
        while i<len(src) and out[i]!=src[i]:i+=1
        patches.append(dict(offset=a,before=src[a:i].hex(),after=out[a:i].hex()))
    manifest=dict(version='0.1.1',extension=True,sha256=sha(out),ini_sha256=sha(ini),source_sha256=sha(src),baseline_sha256=sha(raw),helper_sha256=sha(helper.read_bytes()),cpp_sha256=sha((ROOT/'src/connector.cpp').read_bytes()),delta=delta,exports=exports,callsites={hex(k):v for k,v in callsites.items()},patches=patches,appended_sha256=sha(out[len(src):]),original_size=len(src),status='offline development; no game acceptance')
    (BUILD/'XunLu.asi').write_bytes(out);(BUILD/'XunLu.ini').write_bytes(ini)
    (BUILD/'patch-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
    print(json.dumps({k:manifest[k] for k in ('version','sha256','delta','exports')},indent=2))
if __name__=='__main__':main()
