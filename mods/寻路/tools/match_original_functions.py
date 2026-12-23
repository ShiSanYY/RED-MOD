"""Rank code-shape matches between the archived 8.0.1 and supplied 8.1.2 ASIs.

Research only. This does not patch, load, or execute either binary.
"""

from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

import pefile

MOD = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MOD.parents[1] / "mods/存档装备齿轮添加/build/python-deps"))
from capstone import Cs, CS_ARCH_X86, CS_MODE_64  # noqa: E402

SOURCES = {
    "8.0.1": MOD / "original/CrimsonRoute.asi",
    "8.1.2": MOD / "research/original-8.1.2/CrimsonRoute.asi",
}
OLD_RVAS = (
    0x2F49C0, 0x111710, 0x112360, 0x2FEAC0,
    0x398D30, 0x7D1D0, 0x130F50, 0x123A0, 0x329BF0,
    0x6660, 0x635C0, 0x3136F0,
    0x34D456, 0x34D732, 0x44A919, 0x188BE7, 0x18B276,
    0x54520, 0x6A40, 0x134230, 0x1344B0, 0x16320,
    0x13E690, 0x14FBF0, 0x157D50, 0x6C00,
    0x44E7C0, 0x44E780, 0x6400, 0x40D70, 0x7033A,
)


def functions(path):
    pe = pefile.PE(str(path))
    decoder = Cs(CS_ARCH_X86, CS_MODE_64)
    result = {}
    for entry in pe.DIRECTORY_ENTRY_EXCEPTION:
        start = entry.struct.BeginAddress
        length = entry.struct.EndAddress - start
        if length < 8 or length > 40000:
            continue
        code = pe.get_data(start, length)
        operations = [instruction.mnemonic for instruction in decoder.disasm(code, start)]
        if len(operations) < 6:
            continue
        result[start] = (length, operations)
    return result


def grams(operations, width=6):
    return Counter(tuple(operations[i:i + width])
                   for i in range(len(operations) - width + 1))


def main():
    older = functions(SOURCES["8.0.1"])
    newer = functions(SOURCES["8.1.2"])
    old_targets = {}
    for rva in OLD_RVAS:
        start = next((key for key, (size, _) in older.items()
                      if key <= rva < key + size), None)
        if start is None:
            continue
        old_targets[rva] = (start, older[start])

    by_gram = defaultdict(list)
    newer_grams = {}
    for start, (size, operations) in newer.items():
        signature = grams(operations)
        newer_grams[start] = signature
        for gram in signature:
            by_gram[gram].append(start)

    output = {}
    for requested, (start, (size, operations)) in old_targets.items():
        signature = grams(operations)
        candidates = Counter()
        for gram, count in signature.items():
            for candidate in by_gram[gram]:
                candidates[candidate] += min(count, newer_grams[candidate][gram])
        ranked = []
        for candidate, shared in candidates.items():
            newer_size, newer_ops = newer[candidate]
            if not 0.35 <= newer_size / size <= 2.5:
                continue
            score = shared / max(sum(signature.values()),
                                 sum(newer_grams[candidate].values()))
            ranked.append(dict(rva=hex(candidate), size=newer_size,
                               instructions=len(newer_ops), shared_grams=shared,
                               score=round(score, 5)))
        ranked.sort(key=lambda item: item["score"], reverse=True)
        output[hex(requested)] = dict(old_start=hex(start), old_size=size,
                                      old_instructions=len(operations),
                                      matches=ranked[:12])

    location = MOD / "research/original-8.1.2/FUNCTION-MATCHES.json"
    location.write_text(json.dumps(output, indent=2), encoding="utf-8")
    for old, record in output.items():
        print(old, record["old_start"], record["matches"][:3])


if __name__ == "__main__":
    main()
