"""List direct calls to selected current-game RVAs, without modifying the EXE."""
from pathlib import Path
import json
import struct
import sys

import pefile

GAME = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')


def main():
    targets = {int(arg, 16) for arg in sys.argv[1:]}
    pe = pefile.PE(str(GAME), fast_load=True)
    result = {hex(target): [] for target in targets}
    for section in pe.sections:
        if not section.Characteristics & 0x20000000:
            continue
        data = section.get_data()
        cursor = 0
        while True:
            at = data.find(b'\xe8', cursor)
            if at < 0 or at + 5 > len(data):
                break
            cursor = at + 1
            caller = section.VirtualAddress + at
            target = caller + 5 + struct.unpack_from('<i', data, at + 1)[0]
            if target in targets:
                result[hex(target)].append(hex(caller))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
