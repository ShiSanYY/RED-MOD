"""Deterministic, hash-locked derivative of supplied CrimsonRoute; no deployment."""
from pathlib import Path
import sys, hashlib, json, struct, configparser
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parents[1]/'mods/存档装备齿轮添加/build/python-deps'))
import pefile, capstone
SOURCE_HASH='7f1d2e5ea6de5607b10041855feb6193d7fb78a24cfd1b86182fd1598675c2d7'
GAME_HASH='a9e5ca2076367e7995b81a3a4803f7259ab7dac3415df8ea949043ef635a174a'
BUILD=ROOT/'build/reuse-0.1.0'

def build():
    raw=(ROOT/'original/CrimsonRoute.asi').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==SOURCE_HASH,'Wrong original ASI'
    game=Path(r'E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe').read_bytes()
    assert hashlib.sha256(game).hexdigest()==GAME_HASH,'Unverified game build'
    p=pefile.PE(data=raw);out=bytearray(raw);patches=[];occupied=set()
    def patch(rva,new,reason,expected=None):
        off=p.get_offset_from_rva(rva);old=raw[off:off+len(new)]
        if expected is not None:assert old==expected,(hex(rva),old.hex())
        region=set(range(off,off+len(new)));assert not occupied&region;occupied.update(region)
        out[off:off+len(new)]=new
        patches.append(dict(rva=hex(rva),offset=off,before=old.hex(),after=new.hex(),reason=reason))
    groups=[
        (0x6aabb038,0x6ab0b06d,[0x8d953,0x8df98,0x8e059,0x1bd8a7,0x1bf9e4,0x1bfc2c,0x1c0428,0x1c0bde]),
        (0x17fcd000,0x17479000,[0x8da94,0x8dad0,0x8e067,0x8e0b4,0x8e0ec,0x1bdfb8,0x1c0520,0x1c0558,0x1c0aef,0x1c0c11,0x1c0c56]),
        (0xda8fe0,0xda8ff0,[0x8dabf,0x8e0db,0x1c0565]),
        (0xe13d70,0xe13d80,[0x1c052d]),
        (0xb3bf10,0xb3bf20,[0x1c0c27]),
    ]
    for old,new,sites in groups:
        for rva in sites:patch(rva,struct.pack('<I',new),'2949 map/UI profile; retain native semantic checks',struct.pack('<I',old))
    # Return before each original prologue. No native game function is changed here.
    for rva,reason in {
        0x54520:'Disable mod key-binding evaluator',
        0x6a40:'Disable manual routing modifier evaluator',
        0x134230:'Disable manual route keyboard observer',
        0x1344b0:'Disable manual mouse capture',
        0x16320:'Disable manual input IAT hook installer',
        0x13e690:'Disable world 3D pathtrail initialization',
        0x14fbf0:'Disable world 3D pathtrail runtime',
        0x157d50:'Disable automatic movement/camera update',
        0x6c00:'Disable synthetic movement-key emitter',
    }.items():
        assert any(e.struct.BeginAddress==rva for e in p.DIRECTORY_ENTRY_EXCEPTION)
        patch(rva,b'\x31\xc0\xc3',reason)
    # Mechanical backstop: every statically referenced SendInput call and its thunk.
    refs=json.loads((ROOT/'research/original-8.0.1/code/refs.json').read_text())
    assert [x[0] for x in refs if x[1]==0x628818]==[0x6cdb,0x15c02d,0x2bd768]
    for rva in [0x6cdb,0x15c02d]:patch(rva,b'\xb8\0\0\0\0\x90','SendInput call returns zero; no synthetic input')
    patch(0x2bd768,b'\x31\xc0\xc3\x90\x90\x90','SendInput import thunk disabled')
    # Known original map pointer only: replace generic executable-pointer acceptance.
    patch(0x1bfaea,bytes.fromhex('31c04c39ef0f94c0'),'World map refuses unknown occupied slot')
    patch(0x1bfd3d,bytes.fromhex('31c04939fc0f94c0'),'Minimap refuses unknown occupied slot')
    patch(0x1bfaf6,bytes([0x74,0x1bfb27-(0x1bfaf6+2)]),'Log rejected world map slot')
    patch(0x1bfd49,bytes([0x74,0x1bfd7a-(0x1bfd49+2)]),'Log rejected minimap slot')
    for rva,text in [(0x47a918,b'world_map_vtable_slot_state=unknown_refused; hook_disabled=1'),(0x47a8d0,b'minimap_vtable_slot_state=unknown_refused; hook_disabled=1')]:
        old=p.get_string_at_rva(rva)
        assert len(text)<=len(old)
        patch(rva,text+b'\0'*(len(old)+1-len(text)),'Unknown slot refusal diagnostic')
    draft=(ROOT/'research/config-draft/XunLu.ini').read_text(encoding='utf8')
    body=draft[draft.index('[SettingsWindow]'):]
    body='\n'.join(line for line in body.splitlines() if not line.strip().startswith(';'))+'\n'
    cfg='; XunLu 0.1.0 / 2949\n; Derived from supplied CrimsonRoute 8.0.1. Map route lines only.\n; No hotkeys, world trail or automatic movement. Restart after editing.\n'+body
    parser=configparser.ConfigParser(interpolation=None);parser.read_string(cfg)
    for k in parser['FeatureTour']:parser['FeatureTour'][k]='1'
    # Preserve original key casing in the public/default INI.
    section='';lines=[]
    for line in cfg.splitlines():
        if line.startswith('['):section=line[1:-1]
        if section=='FeatureTour' and '=' in line:line=line.split('=',1)[0]+'=1'
        lines.append(line)
    encoded=('\r\n'.join(lines)+'\r\n').encode('utf8')
    defaults=(ROOT/'original/CrimsonRoute.ini').read_bytes()
    assert len(defaults)==4500 and p.get_data(0x532340,4500)==defaults
    assert len(encoded)+3<=4500
    embedded=encoded+b';'+b' '*(4500-len(encoded)-3)+b'\r\n'
    assert len(embedded)==4500
    patch(0x532340,embedded,'Restricted embedded defaults even without external INI',defaults)
    # Same section layout / imports / relocations / unwind tables as source.
    q=pefile.PE(data=bytes(out));checksum=q.generate_checksum()
    checksum_off=q.OPTIONAL_HEADER.get_field_absolute_offset('CheckSum')
    before=bytes(out[checksum_off:checksum_off+4]);after=struct.pack('<I',checksum)
    out[checksum_off:checksum_off+4]=after
    patches.append(dict(rva=hex(checksum_off),offset=checksum_off,before=before.hex(),after=after.hex(),reason='PE checksum'))
    BUILD.mkdir(parents=True,exist_ok=True)
    (BUILD/'XunLu.asi').write_bytes(out);(BUILD/'XunLu.ini').write_bytes(encoded)
    report=dict(version='0.1.0',game='1.0.0.2949',source_sha256=SOURCE_HASH,game_sha256=GAME_HASH,sha256=hashlib.sha256(out).hexdigest(),ini_sha256=hashlib.sha256(encoded).hexdigest(),patches=patches,status='offline candidate; not deployed; gameplay unverified')
    (BUILD/'patch-manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k!='patches'},indent=2))
if __name__=='__main__':build()
