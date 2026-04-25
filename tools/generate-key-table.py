"""Reproduce the IL2CPP encryption key table from a fixed seed.

The runtime uses .NET BCL System.Random, which is a Knuth subtractive PRNG.
This script ports the algorithm to pure Python so the table can be
regenerated without a .NET runtime. The output matches PowerShell's
[Random]::new(seed).Next() byte for byte.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import List


_MBIG = 0x7FFFFFFF
_MSEED = 161803398
_MZ = 0


class DotNetRandom:
    """Python port of Microsoft .NET BCL System.Random.

    See dotnet/runtime: Random.cs (CompatImpl) for the canonical source.
    """

    def __init__(self, seed: int = 0) -> None:
        self._seed_array: List[int] = [0] * 56
        subtraction = abs(seed) if seed != -2147483648 else _MBIG
        m_j = (_MSEED - subtraction) & 0xFFFFFFFF
        self._seed_array[55] = m_j
        m_k = 1
        for i in range(1, 55):
            ii = (21 * i) % 55
            self._seed_array[ii] = m_k
            m_k = (m_j - m_k) & 0xFFFFFFFF
            if m_k & 0x80000000:
                m_k = (m_k + _MBIG) & 0xFFFFFFFF
            m_j = self._seed_array[ii]
        for _ in range(1, 5):
            for i in range(1, 56):
                v = (self._seed_array[i] - self._seed_array[1 + (i + 30) % 55]) & 0xFFFFFFFF
                if v & 0x80000000:
                    v = (v + _MBIG) & 0xFFFFFFFF
                self._seed_array[i] = v
        self._inext = 0
        self._inextp = 21

    def _internal_sample(self) -> int:
        loc_inext = self._inext + 1
        if loc_inext >= 56:
            loc_inext = 1
        loc_inextp = self._inextp + 1
        if loc_inextp >= 56:
            loc_inextp = 1
        ret = (self._seed_array[loc_inext] - self._seed_array[loc_inextp]) & 0xFFFFFFFF
        if ret == _MBIG:
            ret = ret - 1
        if ret & 0x80000000:
            ret = (ret + _MBIG) & 0xFFFFFFFF
        self._seed_array[loc_inext] = ret
        self._inext = loc_inext
        self._inextp = loc_inextp
        return ret

    def next(self) -> int:
        return self._internal_sample()


def generate(seed: int, count: int) -> List[int]:
    rng = DotNetRandom(seed)
    keys = [0x7FFFFFFF]
    for _ in range(1, count):
        keys.append(rng.next())
    return keys


def main(argv: List[str]) -> int:
    p = argparse.ArgumentParser(
        description="Reproduce the IL2CPP encryption key table for a given seed."
    )
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--count", type=int, default=128)
    p.add_argument(
        "--format",
        choices=["text", "json", "csv", "python"],
        default="text",
    )
    p.add_argument("--out", default=None)
    args = p.parse_args(argv)

    keys = generate(args.seed, args.count)

    lines: List[str] = []
    if args.format == "text":
        lines.append(f"# Key table for seed = {args.seed} (length = {args.count})")
        lines.append("# index | hex          | decimal")
        for i, k in enumerate(keys):
            lines.append(f"{i:5} | 0x{k:08X} | {k:10}")
    elif args.format == "json":
        payload = {
            "seed": args.seed,
            "length": args.count,
            "note": (
                "index 0 is the static-cctor sentinel 0x7FFFFFFF; indices "
                "1..127 are produced by 127 successive Random.Next() calls "
                "on a fresh System.Random(seed) instance."
            ),
            "keys": [
                {"index": i, "hex": f"0x{k:08X}", "decimal": k}
                for i, k in enumerate(keys)
            ],
        }
        lines.append(json.dumps(payload, indent=2))
    elif args.format == "csv":
        lines.append("index,hex,decimal")
        for i, k in enumerate(keys):
            lines.append(f"{i},0x{k:08X},{k}")
    elif args.format == "python":
        lines.append("S_INT_XOR_KEY = [")
        row_size = 5
        for start in range(0, len(keys), row_size):
            row = ", ".join(f"0x{k:08X}" for k in keys[start:start + row_size])
            lines.append(f"    {row},")
        lines.append("]")

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print(f"wrote {len(lines)} lines to {args.out}")
    else:
        for line in lines:
            print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
