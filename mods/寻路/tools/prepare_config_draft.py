"""Prepare a configuration-only research draft, never deploy or execute it."""
from pathlib import Path
import configparser, hashlib, json
ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'original/CrimsonRoute.ini'
raw=source.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='fed9b4f7994c9b3f22a38486f2fd1e47115ca5deb39c9d8106f28ca0f90c9c6b'
changes={
    ('SettingsWindow','ManageLocationsHotkey'):'',
    ('SettingsWindow','ShowNavigationHint'):'0',
    ('WorldRoute','Enabled'):'0',
    ('Controls','ToggleHotkey'):'',
    ('MapMarkers','Enabled'):'0',
    ('WorldLocations','Enabled'):'0',
    ('Routing','ManualRouteModifier'):'',
    ('Routing','CalculateAlternativeRoutes'):'0',
    ('Navigation','Enabled'):'0',
    ('Navigation','RouteCalculationStatus'):'0',
    ('RouteInformation','Enabled'):'0',
    ('AutoMove','Enabled'):'0',
    ('AutoMove','ToggleHotkey'):'',
    ('AutoMove','ModeHotkey'):'',
}
section=''; result=[]; found=set()
for line in raw.decode('utf8').splitlines(keepends=True):
    stripped=line.strip()
    if stripped.startswith('[') and stripped.endswith(']'):section=stripped[1:-1]
    elif '=' in stripped and not stripped.startswith(';'):
        key=stripped.split('=',1)[0].strip()
        if (section,key) in changes:
            line=key+'='+changes[(section,key)]+'\r\n';found.add((section,key))
    result.append(line)
assert found==set(changes)
draft=''.join(result)
def parse(text):
    cfg=configparser.ConfigParser(interpolation=None)
    cfg.optionxform=str;cfg.read_string(text)
    return {(s,k):v for s in cfg.sections() for k,v in cfg[s].items()}
before=parse(raw.decode('utf8'));after=parse(draft)
assert before.keys()==after.keys()
assert {(s,k):v for (s,k),v in after.items() if before[(s,k)]!=v}==changes
for k in [('Minimap','Enabled'),('WorldMap','Enabled'),('Routing','AutomaticRouting')]:assert after[k]=='1'
for (s,k),v in after.items():
    if 'Hotkey' in k or k=='ManualRouteModifier':assert v==''
for k in [('API','Enabled'),('TravelHistory','Enabled'),('World','Enabled')]:assert after[k]=='0'
out=ROOT/'research/config-draft';out.mkdir(exist_ok=True)
(out/'XunLu.ini').write_bytes(draft.encode('utf8'))
(out/'changes.json').write_text(json.dumps(dict(status='research_only_not_runtime_verified_not_installable',changes=[dict(section=s,key=k,old=before[(s,k)],new=v) for (s,k),v in changes.items()],source_sha256=hashlib.sha256(raw).hexdigest(),draft_sha256=hashlib.sha256(draft.encode('utf8')).hexdigest()),ensure_ascii=False,indent=2),encoding='utf8')
print('Draft only: 14 changed settings; all other keys and values retained; all 7 binding fields empty; map/automatic routing retained.')
