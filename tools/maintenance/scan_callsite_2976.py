"""Locate saved 2944 call-site code in the 2976 executable."""
from pathlib import Path
import json
import re
import sys

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

from resolve_hooks_2976 import masked

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT / 'archive/retired-mods/劲法颜色调整/research/binary/CrimsonDesert.exe'
NEW = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')


def main():
    sites = [int(x, 16) for x in sys.argv[1:]]
    old = pefile.PE(str(OLD), fast_load=True)
    current = pefile.PE(str(NEW), fast_load=True)
    sections = [(s.VirtualAddress, s.get_data()) for s in current.sections if s.Characteristics & 0x20000000]
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    result = {}
    for site in sites:
        attempts = []
        for width in (96, 64, 48, 32):
            pattern = masked(md, old.get_data(site, width), site)
            hits = []
            for base, data in sections:
                for match in re.finditer(pattern, data, re.S):
                    hits.append(hex(base + match.start()))
                    if len(hits) >= 30:
                        break
            attempts.append({'width': width, 'hits': hits})
            if len(hits) == 1:
                break
        result[hex(site)] = attempts
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
