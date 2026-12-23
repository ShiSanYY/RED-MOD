"""Rebase the supplied six guarded records by key; refuse any record drift."""
from pathlib import Path
import copy, hashlib, json, struct, zipfile
MOD=Path(__file__).resolve().parents[1]
ROOT=MOD.parents[1]
SOURCE=MOD/'research/original/More Citizen Stories - Max 6.json'
TARGET='gamedata/binarystaticinfo__/bin/questinfo.staticinfobody'
KEYS={1000214,1000184,1000643,1000592,1000341,1000602}
def sha(b): return hashlib.sha256(b).hexdigest()
def save(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def rebase(source,body,header):
    n=struct.unpack_from('<I',header)[0]
    assert len(header)==4+n*8
    rows=[struct.unpack_from('<II',header,4+i*8) for i in range(n)]
    assert len({k for k,o in rows})==n
    assert [o for k,o in rows]==sorted({o for k,o in rows}) and rows[0][1]==0
    records={k:(o,body[o:rows[i+1][1] if i+1<n else len(body)]) for i,(k,o) in enumerate(rows)}
    assert all(len(r)>=8 and struct.unpack_from('<I',r)[0]==k for k,(o,r) in records.items())
    assert len(source['patches'])==1 and source['patches'][0]['game_file']==TARGET
    changes=source['patches'][0]['changes']; assert len(changes)==6
    patch=copy.deepcopy(source); audit=[]; seen=set(); fixture=bytearray(body)
    for c,out in zip(changes,patch['patches'][0]['changes']):
        a=bytes.fromhex(c['original']); b=bytes.fromhex(c['patched'])
        key,ln=struct.unpack_from('<II',a); name=a[8:8+ln].decode('utf8')
        assert key in KEYS and key not in seen and name.endswith('_CitizenStory'); seen.add(key)
        assert name in c['label'] and len(a)==len(b)
        diff=[i for i,(x,y) in enumerate(zip(a,b)) if x!=y]
        assert len(diff)==1; pos=diff[0]
        assert a[pos:pos+4]==struct.pack('<I',2) and b[pos:pos+4]==struct.pack('<I',6)
        offset,current=records[key]
        assert current==a, f'Record drift: {key}; inspect new native layout before updating'
        assert body.find(a)==offset and body.find(a,offset+1)==-1
        out['offset']=offset
        fixture[offset:offset+len(a)]=b
        audit.append({'key':key,'name':name,'old_offset':c['offset'],'current_offset':offset,'record_size':len(a),'field_relative_offset':pos,'old':2,'new':6,'original_sha256':sha(a),'patched_sha256':sha(b)})
    assert seen==KEYS
    assert [i for i,(a,b) in enumerate(zip(body,fixture)) if a!=b]==sorted(r['current_offset']+r['field_relative_offset'] for r in audit)
    return patch,audit,bytes(fixture),n
def main():
    research=MOD/'research/update-2949';out=MOD/'build/game-2949';payload=out/'payload'
    body=(research/'questinfo.staticinfobody').read_bytes();header=(research/'questinfo.staticinfoheader').read_bytes()
    extraction=json.loads((research/'EXTRACTION.json').read_text('utf8'))
    for p in ('questinfo.staticinfobody','questinfo.staticinfoheader'):
        assert sha((research/p).read_bytes())==next(x['sha256'] for x in extraction['assets'] if x['path'].endswith(p))
    assert sha(SOURCE.read_bytes())==extraction['original_sha256']
    source=json.loads(SOURCE.read_text('utf-8-sig'))
    patch,audit,fixture,count=rebase(source,body,header)
    # Meaningful negative checks: corrupted target, incomplete header, duplicate target, unintended extra change.
    failures=[]
    cases=[]
    bad=bytearray(body);bad[audit[0]['current_offset']+10]^=1;cases.append(('record drift',source,bytes(bad),header))
    cases.append(('truncated header',source,body,header[:-1]))
    bad=copy.deepcopy(source);bad['patches'][0]['changes'][1]=bad['patches'][0]['changes'][0];cases.append(('duplicate target',bad,body,header))
    bad=copy.deepcopy(source);c=bad['patches'][0]['changes'][0];a=bytearray.fromhex(c['patched']);a[-1]^=1;c['patched']=a.hex();cases.append(('extra mutation',bad,body,header))
    for label,s,b,h in cases:
        try: rebase(s,b,h)
        except (AssertionError,ValueError,struct.error): failures.append(label)
        else: raise AssertionError('Failed to reject '+label)
    patch.update(name='随机事件',version='1.0.0',author=source.get('author','Unknown'),maintainer='RED MOD project',description='随机事件（SuiJiShiJian）：六个地区居民故事并行上限各由2提升至6；保留各任务前置条件。不包含完成后重复任务功能。游戏2949离线验证通过，DMM挂载及游戏效果待验收。',game_exe_version='1.0.0.2949',baseline_sha256=sha(body))
    save(payload/'SuiJiShiJian.json',patch)
    usage='随机事件（SuiJiShiJian）1.0.0 / EXE 1.0.0.2949\n六个地区居民故事分别2→6，不是无限，不是完成后可重复。\n原文件作者字段：Encounter investigation；真实作者主页及许可未提供，保留原件和署名，本项目负责适配维护。\n用户自行退出游戏，在DMM停用旧版More Citizen Stories或其他修改同六条记录的补丁；导入本ZIP（若不识别，解压后导入SuiJiShiJian.json），启用JSON、重新挂载，再启动游戏。无ASI/INI/Resources组件。\n撤销：DMM停用本JSON，重新挂载后重启。已激活或已完成的任务状态不保证立即回退。\n验证：检查DMM六条补丁均成功，再观察同地区超过两个符合条件的居民故事能否同时出现、正常完成及读档。未完成游戏验收。\n'
    (payload/'使用说明.txt').write_text(usage,encoding='utf-8-sig')
    (research/'patched-fixture.staticinfobody').write_bytes(fixture)
    conflicts=[];scanned=[]
    packages=list((ROOT/'mods').glob('*/dist/*.zip'))+list((ROOT/'mods').glob('*/build/test-delivery/*.zip'))
    for package in packages:
        if package.is_relative_to(MOD): continue
        with zipfile.ZipFile(package) as z:
            assert z.testzip() is None
            hits=[n for n in z.namelist() if 'questinfo' in n.lower() or (n.endswith(('.json','.xml')) and b'questinfo' in z.read(n).lower())]
            scanned.append({'path':str(package.relative_to(ROOT)),'sha256':sha(package.read_bytes())})
            if hits: conflicts.append({'package':str(package),'entries':hits})
    assert not conflicts, 'Review overlapping quest resources before delivery'
    record={'name':'随机事件','version':'1.0.0','build':'2949','kind':'guarded-byte-json','status':'local checks passed; gameplay pending','game_files_written':False,'original_sha256':sha(SOURCE.read_bytes()),'baseline_sha256':sha(body),'header_sha256':sha(header),'patched_sha256':sha(fixture),'record_count':count,'changed_record_count':6,'changed_byte_count':6,'records':audit,'negative_checks':failures,'package_conflicts':conflicts,'packages_scanned':scanned,'third_party_active_conflicts':'not verified','entries':{p.name:sha(p.read_bytes()) for p in payload.iterdir() if p.is_file()}}
    save(out/'BUILD.json',record);save(research/'VALIDATION.json',record)
    print('PASS:',count,'records; six bytes changed; four malformed inputs rejected;',len(scanned),'other packages checked')
if __name__=='__main__': main()
