from pathlib import Path
import re, json, struct, sys
import pefile
ROOT=Path(__file__).resolve().parents[1]
pe=pefile.PE(str(ROOT/'research/binary/CrimsonDesert.exe'),fast_load=True)
raw=pe.__data__
rows=[]
for m in re.finditer(rb'[\x20-\x7e]{6,}',raw):
    s=m.group().decode()
    if re.search(r'(skill.*(learn|point|tree|require|unlock)|learn.*skill|faction.*(node|skill)|dispatch|comrade.*skill)',s,re.I):
        rows.append({'rva':hex(pe.get_rva_from_offset(m.start())),'text':s})
(ROOT/'research/strings.json').write_text(json.dumps(rows,indent=2))
print('strings',len(rows));print('\n'.join(str(x) for x in rows if len(x['text'])<150)[:20000])
for n in ['skilltreeinfo','skill','factionnode']:
    p=ROOT/'research/assets/gamedata/binarystaticinfo__/bin'
    h=(p/(n+'.staticinfoheader')).read_bytes();b=(p/(n+'.staticinfobody')).read_bytes()
    count=struct.unpack_from('<H',h)[0];width=(len(h)-2)//count;keysize=width-4
    entries=[(int.from_bytes(h[2+i*width:2+i*width+keysize],'little'),struct.unpack_from('<I',h,2+i*width+keysize)[0]) for i in range(count)]
    print(n,count,'keysize',keysize,'first entries',entries[:6],'prefix',b[:200].hex())
    (ROOT/('research/'+n+'-records.json')).write_text(json.dumps(entries))
    ss=[{'offset':m.start(),'text':m.group().decode()} for m in re.finditer(rb'[\x20-\x7e]{5,}',b)]
    (ROOT/('research/'+n+'-strings.json')).write_text(json.dumps(ss,indent=2))
