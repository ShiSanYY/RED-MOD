"""Read game image; analyze a regular private copy. Never execute the image."""
from pathlib import Path
import hashlib
import json
import re
import pefile
import capstone

ROOT = Path(__file__).resolve().parents[1]
GAME = Path(r'E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe')
PRIOR = ROOT.parent / '冥想功能'
EXPECTED = '4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454'

def main():
    out = ROOT / 'research'
    out.mkdir(exist_ok=True)
    data = GAME.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED:
        raise RuntimeError('Game version hash changed; new evidence required')
    copy = out / 'binary_copy' / 'CrimsonDesert.exe'
    copy.parent.mkdir(exist_ok=True)
    if not copy.exists():
        copy.write_bytes(data)
    if hashlib.sha256(copy.read_bytes()).hexdigest() != digest:
        raise RuntimeError('Private copy mismatch; refusing overwrite')
    pe = pefile.PE(data=data, fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXCEPTION']])
    scanner = (PRIOR / 'research/third_party/player-status-modifier/fix309/src/scanner.cpp').read_text(encoding='utf-8')
    patterns = re.findall(r'\{\s*"([^"]+)"\s*,\s*"([0-9A-Fa-f? ]+)"\s*,\s*(\d+)\s*,?\s*\}', scanner)
    result = {'sha256':digest,'source':str(GAME),'copy':str(copy),'runtime_verified':False,'patterns':[],'strings':[]}
    cs = capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
    listings = []
    sections = [(s.VirtualAddress,s.get_data()) for s in pe.sections if s.Characteristics & 0x20000000]
    for name, pattern, shift in patterns:
        rx = re.compile(b''.join(b'.' if '?' in t else re.escape(bytes.fromhex(t)) for t in pattern.split()),re.S)
        hits=[]
        for start, section in sections:
            for match in rx.finditer(section):
                rva=start+match.start()+int(shift)
                hits.append(hex(rva))
                if len(hits)<=4:
                    listings.append(f'\n{name} target={rva:#x} signature={pattern}\n')
                    for ins in cs.disasm(pe.get_data(max(0,rva-32),160),max(0,rva-32)):
                        listings.append(f'{ins.address:08x} {ins.mnemonic} {ins.op_str}\n')
        result['patterns'].append({'name':name,'pattern':pattern,'offset':int(shift),'hits':hits})
    terms = re.compile(rb'invinc|immortal|godmode|drown|instantdeath|falldamage|killactor|death|cooltime|cooldown|weatherrain|weather_change_rain',re.I)
    for m in re.finditer(rb'[\x20-\x7e]{5,256}',data):
        if terms.search(m.group()):
            try:rva=pe.get_rva_from_offset(m.start())
            except Exception:continue
            result['strings'].append({'rva':hex(rva),'text':m.group().decode('ascii')})
    (out/'static_survey.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'reference_sites.txt').write_text(''.join(listings),encoding='utf-8')
    print(json.dumps({'sha256':digest,'patterns':len(patterns),'unique':sum(len(x['hits'])==1 for x in result['patterns']),'strings':len(result['strings'])}))

if __name__=='__main__':main()
