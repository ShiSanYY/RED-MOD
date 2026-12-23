from export_models import *
path='character/model/4_riding/cd_r0002_00_fourfeet/cd_r0002_00_horse/cd_r0002_00_horse.pab'
e=next(e for e in parse_pamt(GAME/'0009/0.pamt',GAME/'0009') if e.path==path)
with Path(e.paz_file).open('rb') as f:f.seek(e.offset);raw=f.read(e.comp_size)
out=ROOT/'mods/马上武器安放/research/placement-studio/source';out.mkdir(parents=True,exist_ok=True)
(out/Path(path).name).write_bytes(raw)
data=raw if raw.startswith(b'PAR ') else decompress(raw,e.orig_size);(out/'horse-skeleton-decoded.bin').write_bytes(data)
print(len(data),data[:160].hex());at=data.find(b'Bip01 Spine3');print('Spine3',at,data[at-12:at+340].hex())
