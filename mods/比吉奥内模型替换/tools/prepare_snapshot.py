"""Seal the authorized appearance from existing evidence; never recapture or deploy.

Dye row layout reference: CDMW-Full (MIT), pinned sources under research/third_party.
This creates maintenance inputs, not an installable or verified replacement Mod.
"""
import hashlib,json,struct
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
R=ROOT/'research'
CAPTURE=R/'current-helmet/capture-20260913T160005206153Z.json'
EXPECTED_EXE='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'

def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def seal(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        if path.read_bytes()!=data:raise ValueError(f'Frozen baseline differs: {path}')
    else:path.write_bytes(data)

class Cursor:
    def __init__(self,data):self.data,self.pos=data,0
    def take(self,n):
        if n<0 or self.pos+n>len(self.data):raise ValueError('Truncated dye row')
        b=self.data[self.pos:self.pos+n];self.pos+=n;return b
    def u32(self):return struct.unpack('<I',self.take(4))[0]
    def count(self):
        n=self.u32()
        if n>4096:raise ValueError('Dye count exceeds bound')
        return n
    def text(self):return self.take(self.count()).decode('utf-8')
    def binding(self):
        tags=[self.text() for _ in range(3)];flags=list(self.take(12));index=struct.unpack('<b',self.take(1))[0]
        if any(x not in (0,1) for x in flags) or index < -1:raise ValueError('Unknown binding layout')
        return dict(tags=tags,grime_flags=flags,property_index=index)

def dye_rows():
    base=R/'assets/gamedata/binarystaticinfo__/bin/partprefabdyeslotinfo'
    h=base.with_suffix('.staticinfoheader').read_bytes();b=base.with_suffix('.staticinfobody').read_bytes()
    n=struct.unpack_from('<H',h)[0]
    if len(h)!=2+n*8:raise ValueError('Unknown header layout')
    directory=list(struct.iter_unpack('<II',h[2:]));rows=[]
    for i,(key,start) in enumerate(directory):
        end=directory[i+1][1] if i+1<n else len(b)
        if not 0<=start<end<=len(b):raise ValueError('Bad row bounds')
        raw=b[start:end];c=Cursor(raw)
        if c.u32()!=key:raise ValueError('Row identity mismatch')
        name=c.text();blocked=c.take(1)[0]
        if blocked not in (0,1):raise ValueError('Unknown blocked flag')
        parts=[]
        for _ in range(c.count()):
            part=c.text();slots=[x if x!=255 else -1 for x in c.take(3)]
            if any(x>11 for x in slots):raise ValueError('Unknown slot')
            binding=c.binding();overrides=[c.binding() for _ in range(c.count())]
            if binding['property_index']!=-1 or any(o['property_index']<0 for o in overrides):raise ValueError('Unknown property binding')
            parts.append(dict(name=part,slots=slots,binding=binding,overrides=overrides))
        path=c.text()
        if c.pos!=len(raw) or not path.endswith('.pac'):raise ValueError('Unproven row boundary')
        if 'skullknight_hel_0003' in path:
            rows.append(dict(key=hex(key),name=name,path=path,blocked=bool(blocked),parts=parts,sha256=sha(raw)))
    if len(rows)!=2:raise ValueError('Expected helmet and accessory dye mappings')
    return n,rows

def main():
    capture=load(CAPTURE)
    if not capture['read_only'] or capture['sha256']!=EXPECTED_EXE:raise ValueError('Unrecognized capture')
    layouts=[x for x in capture['layouts'] if x['container_offset']=='0x90' and x['stride']=='0xd0']
    if len(layouts)!=1:raise ValueError('Ambiguous layout')
    entries=[e for e in layouts[0]['entries'] if e['tag']==3]
    if len(entries)!=1 or entries[0]['item_id']!=5592:raise ValueError('Unexpected source helmet')
    ds=[x for x in entries[0]['dye_candidates'] if x['offset']=='0x78']
    if len(ds)!=1 or ds[0]['count']!=9:raise ValueError('Unexpected dye vector')
    raw=bytes.fromhex(ds[0]['raw']);records=[]
    if len(raw)!=144:raise ValueError('Incorrect dye bytes')
    for i in range(9):
        rec=raw[i*16:(i+1)*16];group,material,channel=struct.unpack_from('<IHB',rec)
        if channel!=i or material!=1:raise ValueError('Unexpected fixed dye record')
        records.append(dict(channel=channel,group_hash=hex(group),material_id=material,rgb=list(rec[7:10]),raw=rec.hex()))
    parsed_count,mappings=dye_rows()
    catalog=load(R/'live-catalog.json');source=next(x for x in catalog['items'] if x['id']==5592)
    targets=[]
    for item in catalog['items']:
        if item['id']==5592:continue
        variants=next(x for x in item['variant_candidates'] if x['offset']=='0x418')
        targets.append(dict(id=item['id'],name=item['name'],icon=item['icon']['name'],prefabs=sorted(set(e['name'] for e in variants['entries'])),scope='candidate; scene coverage not proven'))
    extracts=load(R/'extractions.json');assets=[]
    out=ROOT/'build/frozen-input'
    for e in extracts:
        if 'skullknight_hel_0003' not in e['path']:continue
        data=(R/'assets'/e['path']).read_bytes()
        if sha(data)!=e['sha256']:raise ValueError('Extracted source hash changed')
        seal(out/'assets'/e['path'],data)
        assets.append(dict(path=e['path'],sha256=sha(data),size=len(data),opaque_par=e.get('opaque_par',False)))
    if len(assets)!=6:raise ValueError(f'Unexpected source asset count {len(assets)}')
    seal(out/'dye-records.bin',raw)
    result=dict(schema_version=1,status='inputs_only_not_installable',game_build='1.0.0.2850',exe_sha256=EXPECTED_EXE,
        capture=str(CAPTURE.relative_to(ROOT)).replace('\\','/'),capture_sha256=sha(CAPTURE.read_bytes()),capture_utc=capture['timestamp'],
        source_item=dict(id=5592,name=source['name']),dye_records=records,dye_mappings=mappings,assets=assets,target_candidates=targets,
        validation=dict(parsed_dye_table_rows=parsed_count,source_asset_hashes=True),
        blockers=['Exact runtime dye material-to-static-shader conversion not verified','All target scenes and characters not verified','Resource packaging and installation not verified'])
    seal(out/'snapshot.json',(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps(dict(status=result['status'],assets=len(assets),dye_records=len(records),dye_table_rows=parsed_count,target_candidates=len(targets))))

if __name__=='__main__':main()
