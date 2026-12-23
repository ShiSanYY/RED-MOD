"""Package meditation 1.7.8 after both-order vtable compatibility checks."""
from pathlib import Path
import sys,json,shutil,hashlib,subprocess,zipfile,configparser,ast,struct,pefile
M=Path(__file__).resolve().parents[1];R=M.parents[1];B=M/'build/boundary-vtable-1.7.8'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((B/'BUILD.json').read_text('utf8'));asi=B/'MingXiang.asi'
assert r['version']=='1.7.8' and len(r['checks'])==38 and all(c['passed'] for c in r['checks']) and r['host_rejection_passed']
assert sha(asi)==r['asi_sha256']
for n,h in r['source_hashes'].items():assert sha(M/r['source']/n)==h
game=pefile.PE(r'E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe',fast_load=True)
assert struct.unpack('<Q',game.get_data(0x5a49f08,8))[0]==game.OPTIONAL_HEADER.ImageBase+0x2d9b650
assert struct.unpack('<Q',game.get_data(0x5a49f28,8))[0]==game.OPTIONAL_HEADER.ImageBase+0x2d9ad90
base=M/'build/pinyin-release';backup=M/'build/before-boundary-vtable-1.7.8'
previous=M/'dist/冥想-1.7.7-2850-DMM.zip'
assert previous.with_suffix('.zip.sha256').read_text('utf8').split()[0]==sha(previous)
if not backup.exists():shutil.copytree(base,backup)
else:assert '1.7.7' in json.loads((backup/'INPUT.json').read_text('utf8'))['source']
payload=base/'payload';shutil.copyfile(asi,next(payload.glob('*.asi')))
ini=payload/'MingXiang.ini';before=ini.read_text('utf8')
after=before.replace('Crimson Meditation 1.7.7','Crimson Meditation 1.7.8')
assert after!=before
a=configparser.ConfigParser();a.read_string(before);b=configparser.ConfigParser();b.read_string(after);assert a==b
ini.write_text(after,encoding='utf8')
record={'source':str(asi.relative_to(M)),'source_sha256':sha(asi),'evidence':str((B/'BUILD.json').relative_to(M)),
 'entries':{str(p.relative_to(payload)):sha(p) for p in payload.rglob('*') if p.is_file()},
 'previous_baseline':str(backup.relative_to(M)),'gameplay_verified':False}
(base/'INPUT.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
p=R/'tools/maintenance/repackage_pinyin.py';lines=p.read_text('utf8').splitlines(keepends=True);found=0
for i,line in enumerate(lines):
 if not line.strip().startswith("('冥想功能',"):continue
 spec=list(ast.literal_eval(line.strip().rstrip(',')));assert spec[2]=='1.7.7';spec[2]='1.7.8'
 spec[6]='1.7.8 仅调整冥想的动作时钟接入：改用2850原生虚表调用槽，不再修改火枪使用的0x2d9b650函数开头。火枪1.0.6二进制保持不变；两个加载顺序的五参数双回调离线测试通过，未知槽位改写仍安全拒绝。共38组本地检查，游戏内组合效果待验收。F10/F11/F12功能、位置和按键不变。'
 lines[i]=' '+repr(tuple(spec))+',\n';found+=1
assert found==1;p.write_text(''.join(lines),encoding='utf8')
subprocess.run([sys.executable,p,'--mod','冥想功能'],check=True,cwd=R)
package=M/'dist/冥想-1.7.8-2850-DMM.zip'
with zipfile.ZipFile(package) as z:
 assert z.testzip() is None and z.read('MingXiang.asi')==asi.read_bytes() and z.read('MingXiang.ini')==ini.read_bytes()
 assert '剑柄朝前' in z.read('使用说明.txt').decode('utf-8-sig')
assert package.with_suffix('.zip.sha256').read_text('utf8').split()[0]==sha(package)
(B/'SEALED.json').write_text(json.dumps({'asi_sha256':sha(asi),'package_sha256':sha(package),'gameplay_verified':False},indent=2),encoding='utf8')
print('1.7.8 verified; both load orders tested offline; config values preserved; no deployment')
