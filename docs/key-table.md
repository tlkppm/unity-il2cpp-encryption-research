# Key table recovery

This document explains how to reproduce the 128-entry key table that
`KeyFactory` populates from `new System.Random(0)`. The table is shared by
every `EncFloat`, `EncInt`, `EncShort`, `EncLong` and `EncULong` field in
the studied build.

## Algorithm

`KeyFactory` initializes the table in two stages:

1. The static constructor sets `s_IntXorKey[0] = 0x7FFFFFFF` as a sentinel.
2. The lazy initializer `InitIntXorKey()` calls `Random.Next()` 127 times on
   a single `Random(0)` instance, storing the results into indices `1`
   through `127`.

The pseudocode is:

```
seed = 0
rng = new System.Random(seed)
keys = new int[128]
keys[0] = 0x7FFFFFFF
for i = 1 to 127:
    keys[i] = rng.Next()
```

`Random.Next()` (the parameterless overload) returns a non-negative `int32`
in `[0, 0x7FFFFFFF)`. The .NET BCL implementation is a Knuth subtractive
PRNG with a fixed internal state size and is deterministic for any given
seed. Mono and CoreCLR ship the same algorithm and produce the same output.

## One-line reproduction

The full table can be regenerated in a single line of any .NET host. On
Windows, paste the following into PowerShell:

```powershell
$r = [Random]::new(0); 0..127 | ForEach-Object { if ($_ -eq 0) { '0x7FFFFFFF' } else { '0x{0:X8}' -f $r.Next() } }
```

This script does not call `Next()` for index `0`; instead it emits the
sentinel value directly, preserving the order of `Random.Next()` invocations
to match the runtime.

## The 128 candidate keys

The full table is reproduced below. Each row is `index | hex | decimal`.
This table is the same as the JSON at
[`data/int-xor-key-table.json`](../data/int-xor-key-table.json).

| Index | Hex          | Decimal     |
| ----: | ------------ | ----------: |
|     0 | `0x7FFFFFFF` |  2147483647 |
|     1 | `0x5CF58A1A` |  1559595546 |
|     2 | `0x689E1E0C` |  1755192844 |
|     3 | `0x624E9146` |  1649316166 |
|     4 | `0x4771D36F` |  1198642031 |
|     5 | `0x1A5F4B5D` |   442452829 |
|     6 | `0x47898975` |  1200195957 |
|     7 | `0x73F8B1E4` |  1945678308 |
|     8 | `0x389948D8` |   949569752 |
|     9 | `0x7D2059AD` |  2099272109 |
|    10 | `0x2308BF67` |   587775847 |
|    11 | `0x255D2F65` |   626863973 |
|    12 | `0x3BD0F7D5` |  1003550677 |
|    13 | `0x50FAF8F5` |  1358625013 |
|    14 | `0x3C18F719` |  1008269081 |
|    15 | `0x7DB721DB` |  2109153755 |
|    16 | `0x03E310C8` |    65212616 |
|    17 | `0x6E62252B` |  1851925803 |
|    18 | `0x7F67887C` |  2137491580 |
|    19 | `0x56ADDF34` |  1454235444 |
|    20 | `0x28448B3B` |   675580731 |
|    21 | `0x68907037` |  1754296375 |
|    22 | `0x6C8CF5F8` |  1821177336 |
|    23 | `0x7EF6A685` |  2130093701 |
|    24 | `0x042D1000` |    70062080 |
|    25 | `0x5997B2EC` |  1503113964 |
|    26 | `0x435D475E` |  1130186590 |
|    27 | `0x778DEC64` |  2005789796 |
|    28 | `0x5803F100` |  1476653312 |
|    29 | `0x45FE0C53` |  1174277203 |
|    30 | `0x0A61CF93` |   174182291 |
|    31 | `0x17F3B2B3` |   401846963 |
|    32 | `0x3A06A00D` |   973512717 |
|    33 | `0x2609BA4A` |   638171722 |
|    34 | `0x7E889A40` |  2122881600 |
|    35 | `0x5243E929` |  1380182313 |
|    36 | `0x61A8CA75` |  1638451829 |
|    37 | `0x03E3F5CF` |    65271247 |
|    38 | `0x30C4C174` |   818200948 |
|    39 | `0x2BEC126C` |   736891500 |
|    40 | `0x7A8DE40F` |  2056119311 |
|    41 | `0x40A812F4` |  1084756724 |
|    42 | `0x5BA4FCBE` |  1537539262 |
|    43 | `0x0F3A01C2` |   255459778 |
|    44 | `0x2300754D` |   587232589 |
|    45 | `0x741BC91E` |  1947978014 |
|    46 | `0x65BAE104` |  1706746116 |
|    47 | `0x2B2811EB` |   724046315 |
|    48 | `0x3A85D14B` |   981848395 |
|    49 | `0x12CB29B5` |   315304373 |
|    50 | `0x1C540A98` |   475269784 |
|    51 | `0x347D47FE` |   880625662 |
|    52 | `0x5BFF3DA8` |  1543454120 |
|    53 | `0x4F569946` |  1331075398 |
|    54 | `0x3E75BCB5` |  1047903413 |
|    55 | `0x18F2EC6A` |   418573418 |
|    56 | `0x70689421` |  1885901857 |
|    57 | `0x69A77786` |  1772582790 |
|    58 | `0x5E218146` |  1579254086 |
|    59 | `0x6DDA2082` |  1843011714 |
|    60 | `0x570203FE` |  1459749886 |
|    61 | `0x4FFB9D10` |  1341889808 |
|    62 | `0x1BF4C0E4` |   469024996 |
|    63 | `0x729B3C84` |  1922776196 |
|    64 | `0x72BE8A1A` |  1925089818 |
|    65 | `0x0B150CB4` |   185928884 |
|    66 | `0x6B568F57` |  1800834903 |
|    67 | `0x15C73D8B` |   365378955 |
|    68 | `0x52725EB4` |  1383227060 |
|    69 | `0x69D50DEF` |  1775570415 |
|    70 | `0x1C0E5766` |   470701926 |
|    71 | `0x7FFF1AF8` |  2147425016 |
|    72 | `0x3D9D63B7` |  1033724855 |
|    73 | `0x537B7610` |  1400600080 |
|    74 | `0x5C1FFB24` |  1545599780 |
|    75 | `0x679C7846` |  1738307654 |
|    76 | `0x0CEB7379` |   216757113 |
|    77 | `0x5D52F436` |  1565717558 |
|    78 | `0x5BF63138` |  1542861112 |
|    79 | `0x101146E1` |   269567713 |
|    80 | `0x73DCD1E7` |  1943851495 |
|    81 | `0x18353573` |   406140275 |
|    82 | `0x3D081B19` |  1023941401 |
|    83 | `0x4538C74B` |  1161348939 |
|    84 | `0x29AA01BB` |   699007419 |
|    85 | `0x55E48794` |  1441040276 |
|    86 | `0x3BF4750A` |  1005876490 |
|    87 | `0x6AB006C6` |  1789920966 |
|    88 | `0x6793FD94` |  1737751956 |
|    89 | `0x6595ADD6` |  1704308182 |
|    90 | `0x61DB5507` |  1641764103 |
|    91 | `0x780152EE` |  2013352686 |
|    92 | `0x25C27488` |   633500808 |
|    93 | `0x42EAA0F1` |  1122672881 |
|    94 | `0x54EA0E6D` |  1424625261 |
|    95 | `0x2A9246FF` |   714229503 |
|    96 | `0x24B35210` |   615731728 |
|    97 | `0x6909C039` |  1762246713 |
|    98 | `0x1C7B77A7` |   477853607 |
|    99 | `0x17EB6899` |   401303705 |
|   100 | `0x08C539C7` |   147143111 |
|   101 | `0x4FF3A379` |  1341367161 |
|   102 | `0x58B5B336` |  1488302902 |
|   103 | `0x50B0C35B` |  1353761627 |
|   104 | `0x76BCD24E` |  1992086094 |
|   105 | `0x1C54EF9F` |   475328415 |
|   106 | `0x76DFE446` |  1994384454 |
|   107 | `0x0883C798` |   142854040 |
|   108 | `0x73369E21` |  1932959265 |
|   109 | `0x56D9446E` |  1457079406 |
|   110 | `0x0C0778F1` |   201816305 |
|   111 | `0x13159FEB` |   320184299 |
|   112 | `0x0DB1464E` |   229721678 |
|   113 | `0x4E103A65` |  1309686373 |
|   114 | `0x79FD4E9A` |  2046643866 |
|   115 | `0x3ECCCE8B` |  1053609611 |
|   116 | `0x12F381F7` |   317948407 |
|   117 | `0x56BBF998` |  1455159704 |
|   118 | `0x48F13AC9` |  1223768777 |
|   119 | `0x1CDA0286` |   484049542 |
|   120 | `0x4F2097A9` |  1327536041 |
|   121 | `0x00A68891` |    10913937 |
|   122 | `0x2E333FF6` |   775110646 |
|   123 | `0x6CDCB0DD` |  1826402525 |
|   124 | `0x07F9B8E8` |   133806312 |
|   125 | `0x240D0477` |   604832887 |
|   126 | `0x5A3CA670` |  1513924208 |
|   127 | `0x7AB2C2C5` |  2058535621 |

## Verification

To confirm that the candidate table matches a live build, dump
`KeyFactory.s_IntXorKey` from a running process and compare. The standard
locator path is:

```
GameAssembly.dll + 0x05DAF37C            ; pointer to Il2CppClass*
[+0]                                       ; Il2CppClass* g_KeyFactory_class
[+0x5C]                                    ; static_fields_data
[+0x0C]                                    ; s_IntXorKey object pointer
[+0x0C]                                    ; managed array length (expect 128)
[+0x10]                                    ; managed array data
```

If the values stored at index `1` through `127` match the table above, the
candidate table is correct.

If the live values differ, the build under analysis has either changed the
seed or replaced the PRNG. Regenerate the table with the observed seed by
running the PowerShell or Python script and re-verify.

## Tools

The following helpers reproduce or export the table:

- [`tools/generate-key-table.ps1`](../tools/generate-key-table.ps1)
  PowerShell.
- [`tools/generate-key-table.py`](../tools/generate-key-table.py)
  Python (uses an in-tree port of the .NET `Random` algorithm).
- [`data/int-xor-key-table.json`](../data/int-xor-key-table.json)
  The 128 keys serialized as JSON.

## Notes on the .NET Random algorithm

The .NET BCL `System.Random` is documented in the public reference source.
Key facts relevant to this study:

- The algorithm is Knuth's subtractive PRNG with a `SeedArray` of 56 entries
  and two cursors `inext` and `inextp`.
- The constructor with a single `int` seed normalizes the seed and
  initializes the entire `SeedArray`. Seed `0` is a well-defined starting
  state.
- `Next()` returns `InternalSample()`, which produces a non-negative
  `int32` strictly less than `int.MaxValue`.
- The Mono BCL implementation is a line-by-line port of the Microsoft code
  with identical numerical behaviour. CoreCLR uses the same algorithm by
  default.

If the runtime ever switches to `System.Random.Shared` or to the new
`xoshiro256**` algorithm introduced in .NET 6 for the parameterless
constructor, the candidate table must be regenerated using whichever
algorithm the build links against.
