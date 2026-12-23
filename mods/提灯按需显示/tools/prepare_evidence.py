"""Cross-check live definitions against extracted resource bytes before generating guards."""
from pathlib import Path
import json,hashlib,struct
ROOT=Path(__file__).resolve().parents[1]
live=json.loads((ROOT/'research/action-definitions.json').read_text())
asset=ROOT/'research/assets/basic_upper.paac';data=asset.read_bytes()
rows=[]
for index in [3,4,5,6,7]:
    row=live['rows'][index];raw=bytes.fromhex(row['config_prefix'])
    matches=[];start=0
    while (pos:=data.find(raw,start))>=0:matches.append(pos);start=pos+1
    # Every runtime config points into one contiguous decoded chart allocation.
    # First serialized config starts at byte 4; require the same relative offset.
    expected=int(row['config'],16)-int(live['rows'][0]['config'],16)+4
    if expected not in matches:raise ValueError(f'Asset mapping mismatch {index}: {matches}')
    if struct.unpack_from('<HH',raw,0x90)!=(0,0) and index==3:raise ValueError('Idle mismatch')
    rows.append({'index':index,'offset':expected,'bytes':raw.hex()})
report={'game_sha256':live['game_sha256'],'asset_sha256':hashlib.sha256(data).hexdigest(),'definitions':rows}
(ROOT/'research/action-guards.json').write_text(json.dumps(report,indent=2),encoding='utf8')
lines=['#pragma once','#include <cstdint>','namespace lantern {','struct ActionGuard {unsigned index; std::uint8_t bytes[152];};','inline constexpr ActionGuard action_guards[]={']
for r in rows:
    lines.append('{'+str(r['index'])+', {'+','.join(hex(x) for x in bytes.fromhex(r['bytes']))+'}},')
lines+=['};','}']
(ROOT/'src/action_guards.hpp').write_text('\n'.join(lines)+'\n',encoding='utf8')
print(json.dumps({**report,'definitions':[{'index':r['index'],'offset':r['offset']} for r in rows]},indent=2))
