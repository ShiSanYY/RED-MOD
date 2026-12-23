"""Package 1.7.1 through the canonical release entry after verification."""
from pathlib import Path
import sys,json,shutil,hashlib,subprocess,zipfile,configparser,ast
M=Path(__file__).resolve().parents[1];R=M.parents[1];B=M/'build/f10-right-1.7.1'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((B/'BUILD.json').read_text('utf8'));asi=B/'MingXiang.asi'
assert r['version']=='1.7.1' and len(r['checks'])==36 and all(c['passed'] for c in r['checks']) and r['host_rejection_passed']
assert sha(asi)==r['asi_sha256']
for n,h in r['source_hashes'].items():assert sha(M/r['source']/n)==h
base=M/'build/pinyin-release';backup=M/'build/before-f10-right-1.7.1';assert not backup.exists();shutil.copytree(base,backup)
payload=base/'payload';shutil.copyfile(asi,next(payload.glob('*.asi')))
ini=payload/'MingXiang.ini';before=ini.read_text('utf8')
after=before.replace('Crimson Meditation 1.7.0','Crimson Meditation 1.7.1').replace(
 'F10: sheathed swords on the right, 1m, CCW 15deg from above; no campfire; hold Accelerate while seated.',
 'F10: hide one-hand sword/scabbard; place sheathed two-hand sword on reference right side, 0.75m, hilt forward; no campfire.')
a=configparser.ConfigParser();a.read_string(before);b=configparser.ConfigParser();b.read_string(after);assert a==b
ini.write_text(after,encoding='utf8')
record={'source':str(asi.relative_to(M)),'source_sha256':sha(asi),'evidence':str((B/'BUILD.json').relative_to(M)),
 'entries':{str(p.relative_to(payload)):sha(p) for p in payload.rglob('*') if p.is_file()},
 'previous_baseline':str(backup.relative_to(M)),'gameplay_verified':False}
(base/'INPUT.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
p=R/'tools/maintenance/repackage_pinyin.py';lines=p.read_text('utf8').splitlines(keepends=True);found=0
for i,line in enumerate(lines):
 if "('冥想功能','MingXiang','1.7.0'" not in line:continue
 spec=list(ast.literal_eval(line.strip().rstrip(',')));assert spec[2]=='1.7.0';spec[2]='1.7.1'
 old='将剑及剑鞘按入鞘形态直接放到人物右侧约1米处，俯视相对人物朝向逆时针15度；两组剑并排放置'
 assert old in spec[5]
 spec[5]=spec[5].replace(old,'仅隐藏单手剑及其剑鞘；入鞘双手剑按用户红线摆在人物右侧约0.75米处，剑柄朝前，直接到最终位置，无二次旋转')
 spec[5]=spec[5].replace('篝火位于前方约1.2米','篝火位于前方约0.85米（按用户箭头移近）')
 spec[6]=spec[6].replace('1.7.0','1.7.1');lines[i]=' '+repr(tuple(spec))+',\n';found+=1
assert found==1;p.write_text(''.join(lines),encoding='utf8')
subprocess.run([sys.executable,p,'--mod','冥想功能'],check=True,cwd=R)
package=M/'dist/冥想-1.7.1-2850-DMM.zip'
with zipfile.ZipFile(package) as z:
 assert z.testzip() is None and z.read('MingXiang.asi')==asi.read_bytes() and z.read('MingXiang.ini')==ini.read_bytes()
 assert '剑柄朝前' in z.read('使用说明.txt').decode('utf-8-sig')
assert package.with_suffix('.zip.sha256').read_text('utf8').split()[0]==sha(package)
(B/'SEALED.json').write_text(json.dumps({'asi_sha256':sha(asi),'package_sha256':sha(package),'gameplay_verified':False},indent=2),encoding='utf8')
print('1.7.1 verified; config values preserved; no deployment')
