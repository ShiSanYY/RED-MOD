"""Read deployed archive entries without editing game indices or resources."""
from audit_2949 import *
from resources_2949 import parse_pamt,decrypt,lz4_decompress

def main():
    assert sha(NEW.read_bytes())==NEW_HASH
    targets={};game=NEW.parent.parent
    for mod in ['马上武器安放','比吉奥内模型替换','劲法颜色调整']:
        m=ROOT/'mods'/mod;manifest=json.loads((m/'build/game-2949/payload/Resources/manifest.json').read_text('utf8'))
        for r in manifest['files']:targets[(r['package_group'],r['path'])]={'mod':mod,'expected':r['sha256']}
    m=ROOT/'mods/取消宠物自动拾取'
    for kind in ['body','header']:
        targets[('0008','gamedata/binarystaticinfo__/bin/conditioninfo.staticinfo'+kind)]={'mod':m.name,'expected':sha((m/f'research/update-2949/patched-fixture.staticinfo{kind}').read_bytes())}
    found={}
    for group in {g for g,p in targets}|{p.name for p in game.glob('dmm*') if p.is_dir()}:
        for index in sorted((game/group).glob('*.pamt')):
            for e in parse_pamt(index,index.parent):
                matching=[k for k in targets if k[1]==e.path]
                if not matching:continue
                assert len(matching)==1;key=matching[0]
                assert max(e.comp_size,e.orig_size)<64*1024*1024
                with Path(e.paz_file).open('rb') as f:f.seek(e.offset);data=f.read(e.comp_size)
                assert len(data)==e.comp_size
                if e.flags>>20==3:data=decrypt(data,Path(e.path).name)
                else:assert e.flags>>20==0
                if sha(data)==targets[key]['expected']:
                    found.setdefault(key,[]).append({'index':str(index),'archive':str(e.paz_file),'sha256':sha(data),'matches':True,'verification':'stored payload matches exact released bytes before decompression; declared size retained as metadata'})
                    continue
                if e.comp_size!=e.orig_size:
                    if (e.flags>>16)&15!=2:
                        found.setdefault(key,[]).append({'index':str(index),'archive':str(e.paz_file),'flags':hex(e.flags),'compressed':e.comp_size,'original':e.orig_size,'matches':False,'unsupported':'compression; not decoded'})
                        continue
                    data=lz4_decompress(data,e.orig_size)
                assert len(data)==e.orig_size
                found.setdefault(key,[]).append({'index':str(index),'archive':str(e.paz_file),'sha256':sha(data),'matches':sha(data)==targets[key]['expected']})
    rows=[{'group':k[0],'path':k[1],**v,'entries':found.get(k,[]),'pass':any(e['matches'] for e in found.get(k,[]))} for k,v in targets.items()]
    save(OUT/'MOUNTED-2949.json',{'game_sha256':NEW_HASH,'checks':rows,'all_passed':all(r['pass'] for r in rows),'game_files_written':False,'scope':'Exact payload found in native or DMM overlay archive; does not by itself establish overlay selection or rendering'})
    print('Mounted resources:',sum(r['pass'] for r in rows),'/',len(rows))
    for r in rows:
        if not r['pass']:print(r['mod'],r['path'],r['entries'])

if __name__=='__main__':main()
