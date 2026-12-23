"""Map reference modifications to fully parsed action records, no game writes."""
from pathlib import Path
import sys,struct,json,inspect,hashlib
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(MOD/'tools/dependencies'))
import paac_layout as layout
HEADER_LINE=next(i for i,line in enumerate(Path(layout.__file__).read_text("utf8").splitlines(),1) if "header = reader.take(156)" in line)
class TrackingReader(layout.Reader):
    def __init__(self,data):super().__init__(data);self.headers=[];TrackingReader.last=self
    def take(self,size):
        if size==156 and inspect.currentframe().f_back.f_lineno==HEADER_LINE:self.headers.append(self.pos)
        return super().take(size)
def main():
    layout.Reader=TrackingReader
    path=next((MOD/'research/native-2976/assets').rglob('m0004_ride_dragon_lower.paac'));data=path.read_bytes()
    actions,tables,*_=layout.read_layout(data);starts=TrackingReader.last.headers
    assert len(starts)==len(actions)
    reference=next((MOD/'research/reference-packages/1.5倍飞行速度').rglob('*1.5x*.json'))
    changes=json.loads(reference.read_text('utf8'))['patches'][0]['changes'];mapped=[]
    for i,(action,start) in enumerate(zip(actions,starts)):
        end=starts[i+1] if i+1<len(starts) else len(data)
        matches=[c for c in changes if start<=c['offset']<end]
        clip=tables[1][action.clip_index] if action.clip_index<len(tables[1]) else None
        blend=tables[5][action.blend_index] if action.blend_index<len(tables[5]) else None
        for c in matches:
            assert data[c['offset']:c['offset']+4]==bytes.fromhex(c['original'])
            assert struct.unpack('<f',bytes.fromhex(c['patched']))[0]==1.5*struct.unpack('<f',bytes.fromhex(c['original']))[0]
        mapped.append({'index':i,'start':start,'end':end,'clip_index':action.clip_index,'clip':clip,'blend_index':action.blend_index,'blend':blend,'changes':matches})
    assert sum(len(x['changes']) for x in mapped)==100
    report={'chart_sha256':hashlib.sha256(data).hexdigest(),'reference_sha256':hashlib.sha256(reference.read_bytes()).hexdigest(),'actions':mapped,'tables':tables,'game_source_written':False,'note':'Animation/blend names are evidence for action classification, not yet proof of native speed-field meaning or active character branch.'}
    out=MOD/'research/native-2976/SPEED-CHART-AUDIT.json';out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    for x in mapped:
        if x['changes']:print(x['index'],x['start'],len(x['changes']),x['clip'],x['blend'])
if __name__=='__main__':main()
