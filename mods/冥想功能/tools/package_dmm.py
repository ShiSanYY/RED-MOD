"""Package the portable production ASI for DMM. Never installs anything.

Game acceptance and DMM deployment acceptance are recorded separately.
"""
import argparse
import configparser
import hashlib
import json
from pathlib import Path
import re
import zipfile
import pefile

ROOT=Path(__file__).resolve().parents[1]
PLUGIN_NAME='CrimsonMeditation.asi'
CONFIG_NAME='CrimsonMeditation.ini'


def inside(path):
    path=Path(path).resolve()
    if not path.is_relative_to(ROOT):raise ValueError('Artifact paths must stay in this mod directory')
    return path


def validate_plugin(data):
    try:pe=pefile.PE(data=data,fast_load=True)
    except pefile.PEFormatError as exc:raise ValueError('Not a PE plugin') from exc
    if pe.FILE_HEADER.Machine!=0x8664 or pe.OPTIONAL_HEADER.Magic!=0x20b:
        raise ValueError('Expected Windows x64 PE32+ plugin')
    if not pe.FILE_HEADER.Characteristics & 0x2000:
        raise ValueError('Expected a DLL/ASI, not an EXE test program')
    if not pe.sections or not any(s.Characteristics & 0x20000000 for s in pe.sections):
        raise ValueError('Plugin has no executable section')
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
    if not hasattr(pe,'DIRECTORY_ENTRY_EXPORT') or b'CrimsonMeditationInitializationResult' not in [s.name for s in pe.DIRECTORY_ENTRY_EXPORT.symbols]:
        raise ValueError('Expected the portable release, not a renamed research DLL')


def validate_config(data):
    if len(data)>16384:raise ValueError('Configuration too large')
    parser=configparser.ConfigParser(interpolation=None,inline_comment_prefixes=(';','#'))
    parser.read_string(data.decode('utf-8-sig'))
    if parser.sections() not in (['Meditation'],['Meditation','Keys']):raise ValueError('Expected Meditation section')
    options=parser['Meditation']
    expected={'enabled','enableequipment','enablelantern','enablespeed','enableweather','enablenpcspeed','enableenvironmentspeed','allowbackground'}
    if set(options)!=expected: raise ValueError('Expected the production settings')
    if any(v.strip() not in {'0','1'} for v in options.values()):raise ValueError('Settings must be 0 or 1')

    if 'Keys' in parser:
        keys=parser['Keys']
        if set(keys)!={'entermeditation','accelerate'}:raise ValueError('Expected numeric key settings')
        values=[]
        for value in keys.values():
            if not re.fullmatch(r'(?:0[xX][0-9a-fA-F]+|[0-9]+)',value.strip()):raise ValueError('Numeric keyboard codes required')
            number=int(value,16 if value.lower().startswith('0x') else 10)
            if not 8<=number<=254:raise ValueError('Invalid keyboard code')
            values.append(number)
        if values[0]==values[1]:raise ValueError('Distinct key bindings required')


def build(asi,config,version,destination):
    if not re.fullmatch(r'\d+\.\d+\.\d+(?:-[a-zA-Z0-9.-]+)?',version):raise ValueError('Invalid version')
    asi,config,destination=inside(asi),inside(config),inside(destination)
    if asi.suffix.lower()!='.asi':raise ValueError('Provide the built .asi plugin')
    binary=asi.read_bytes();settings=config.read_bytes()
    notices=(ROOT/'THIRD_PARTY_NOTICES.txt').read_bytes()
    manifest=json.loads((asi.parent/'BUILD.json').read_text(encoding='utf-8-sig'))
    if manifest.get('version')!=version or manifest.get('asi_sha256')!=hashlib.sha256(binary).hexdigest() or manifest.get('portable_load_tests')!='passed':
        raise ValueError('Release version/binary must match the verified build manifest')
    validate_plugin(binary);validate_config(settings)
    destination.mkdir(parents=True,exist_ok=True)
    target=inside(destination/f'CrimsonMeditation-{version}-DMM.zip')
    if target.exists():raise FileExistsError('Versioned package already exists; use a new version or review the old artifact')
    # Plugin, namespaced INI and required license notices: no loader, game assets,
    # research EXE, or ambiguous JSON files for a manager to misclassify.
    with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as archive:
        for name,data in [(PLUGIN_NAME,binary),(CONFIG_NAME,settings),('THIRD_PARTY_NOTICES.txt',notices)]:
            info=zipfile.ZipInfo(name,(2026,9,7,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(info,data)
    with zipfile.ZipFile(target) as archive:
        if archive.namelist()!=[PLUGIN_NAME,CONFIG_NAME,'THIRD_PARTY_NOTICES.txt'] or archive.testzip() is not None:
            raise ValueError('ZIP integrity check failed')
        if archive.read(PLUGIN_NAME)!=binary or archive.read(CONFIG_NAME)!=settings or archive.read('THIRD_PARTY_NOTICES.txt')!=notices:
            raise ValueError('Package content mismatch')
    digest=hashlib.sha256(target.read_bytes()).hexdigest()
    target.with_suffix('.zip.sha256').write_text(f'{digest}  {target.name}\n',encoding='ascii')
    return target


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--asi',type=Path,required=True)
    parser.add_argument('--version',required=True)
    args=parser.parse_args()
    print(build(args.asi,ROOT/'CrimsonMeditation.ini',args.version,ROOT/'dist'))


if __name__=='__main__':main()
