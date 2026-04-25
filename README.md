# Unity IL2CPP Encryption Research

A reverse engineering study of a 5-byte symmetric XOR encryption scheme used by
some Unity IL2CPP games to obfuscate runtime numerical fields against external
memory-reading tools. This repository documents the full algorithm, recovery of
the static key table, and provides reference decoder implementations in
multiple languages.

[简体中文版](./README.zh-CN.md)

---

## Contents

- [Background](#background)
- [Scope and disclaimer](#scope-and-disclaimer)
- [Quick start](#quick-start)
- [Documentation](#documentation)
- [Reference implementations](#reference-implementations)
- [Repository layout](#repository-layout)
- [Citing this work](#citing-this-work)
- [License](#license)

---

## Background

Modern Unity games shipped through IL2CPP often guard sensitive runtime values
(player health, ammunition, currency, position) with a small in-memory cipher
to defeat trivial scanners such as Cheat Engine value searches. A common design
is the so-called `EncFloat` / `EncInt` / `EncBool` family of structures: each
encrypted field stores a ciphertext together with a single byte index that
selects a key from a globally managed pool.

This research project documents one such scheme observed in a Unity IL2CPP
game. The scheme has the following observable properties:

- A class named `KeyFactory` (in the obfuscated namespace `EncryptionModule.LMNA`)
  owns a `byte[200]` and an `int[128]` lazily populated from
  `new System.Random(0)`.
- The `int[128]` table is shared by every `EncFloat`, `EncInt`, `EncShort`,
  `EncLong` and `EncULong` field across the entire process. Index 0 is a
  sentinel set by the static constructor; indices 1 through 127 are produced by
  127 successive calls to `Random.Next()`.
- `EncBool` is independent and uses a 1-byte rolling key without consulting
  `KeyFactory`.

Because the `Random` seed is fixed (`0`) and the .NET BCL `Random` algorithm is
deterministic and fully specified, the entire 128-entry key table can be
reproduced offline with a one-line .NET expression. Once the key table is
known, every `EncFloat` / `EncInt` value in process memory can be decoded with
a single XOR.

The study is documented in `docs/` and accompanied by reference decoders in
Python, C# and C++.

## Scope and disclaimer

This repository is a research artifact. It exists to document an encryption
pattern that is widely reused across Unity IL2CPP titles, to support academic
study of in-memory anti-tamper schemes, and to provide a reproducible decoder
for security researchers, mod authors and tool builders.

The repository does not:

- Contain or distribute any modified game binary, asset, or any portion of a
  copyrighted game.
- Provide a runnable cheat, an injector, a kernel driver, or any tool whose
  primary purpose is to circumvent online anti-cheat in a live multiplayer
  service.
- Recommend, encourage, or assist in any activity that violates the terms of
  service of any specific game.

The scheme described here is reused by many independent Unity titles, both
single-player and multiplayer. Readers are responsible for ensuring their use
of this material complies with the applicable end-user license agreement,
local law, and platform terms of service. The authors disclaim all liability
for misuse.

## Quick start

The full key table is reproduced offline by `new System.Random(0)`. To obtain
the 128 candidate keys without writing any code, run the following one-liner
in PowerShell on Windows:

```powershell
$r = [Random]::new(0)
$keys = ,0x7FFFFFFF
for ($i = 1; $i -lt 128; $i++) { $keys += $r.Next() }
$keys | ForEach-Object { '0x{0:X8}' -f $_ }
```

To decrypt a single `EncFloat` field captured from a memory dump, given the
five raw bytes:

```python
import struct

S_INT_XOR_KEY = [0x7FFFFFFF, 0x5CF58A1A, 0x689E1E0C, ...]  # 128 entries

def decrypt_enc_float(raw_5_bytes: bytes) -> float:
    raw_value = int.from_bytes(raw_5_bytes[:4], "little")
    key_index = raw_5_bytes[4]
    if raw_value == 0 and key_index == 0:
        return 0.0
    plain = S_INT_XOR_KEY[key_index] ^ raw_value
    return struct.unpack("<f", plain.to_bytes(4, "little"))[0]
```

The complete, runnable decoders live in
[`reference-impl/`](./reference-impl/). The full key table in JSON is in
[`data/int-xor-key-table.json`](./data/int-xor-key-table.json).

## Documentation

| Topic | English | 简体中文 |
| ----- | ------- | ------- |
| Encryption scheme reference | [encryption-scheme.md](./docs/encryption-scheme.md) | [encryption-scheme.zh-CN.md](./docs/encryption-scheme.zh-CN.md) |
| Decryption guide | [decryption-guide.md](./docs/decryption-guide.md) | [decryption-guide.zh-CN.md](./docs/decryption-guide.zh-CN.md) |
| Key table recovery | [key-table.md](./docs/key-table.md) | [key-table.zh-CN.md](./docs/key-table.zh-CN.md) |
| Symbol and RVA reference | [symbols-reference.md](./docs/symbols-reference.md) | [symbols-reference.zh-CN.md](./docs/symbols-reference.zh-CN.md) |

The `encryption-scheme` document is the normative reference. It states the
exact algorithm for `EncFloat`, `EncInt`, `EncBool`, and the lifecycle of the
`KeyFactory` static state in pseudocode and disassembly excerpts.

## Reference implementations

Three reference decoders are provided. They are intended to be small, easy to
audit, and free of external dependencies.

| Language | Path | Status |
| -------- | ---- | ------ |
| Python 3 | [`reference-impl/python/encfloat_decrypt.py`](./reference-impl/python/encfloat_decrypt.py) | complete |
| C# (.NET 6+) | [`reference-impl/csharp/EncFloatDecoder.cs`](./reference-impl/csharp/EncFloatDecoder.cs) | complete |
| C++17 (header-only) | [`reference-impl/cpp/enc_decrypt.hpp`](./reference-impl/cpp/enc_decrypt.hpp) | complete |

Each decoder exposes `decrypt_enc_float`, `decrypt_enc_int` and
`decrypt_enc_bool` functions and matches the byte layouts documented in the
encryption scheme reference.

## Repository layout

```
unity-il2cpp-encryption-research/
  README.md                   This file (English).
  README.zh-CN.md             Simplified Chinese translation.
  LICENSE                     MIT.
  docs/
    encryption-scheme.md      Algorithm reference.
    decryption-guide.md       How to decode a captured field.
    key-table.md              How to reproduce the 128-entry table.
    symbols-reference.md      RVA / offset table for the studied build.
    *.zh-CN.md                Chinese translations of the above.
  reference-impl/
    python/                   Python 3 decoder.
    csharp/                   C# decoder.
    cpp/                      Header-only C++17 decoder.
  tools/
    generate-key-table.ps1    PowerShell key-table generator.
    generate-key-table.py     Python key-table generator.
  data/
    int-xor-key-table.json    The 128 candidate keys in JSON.
```

## Citing this work

If this research informs an academic paper, security advisory, or another
publicly visible artifact, please cite it as:

```
unity-il2cpp-encryption-research, 2026.
GitHub repository, https://github.com/tlkppm/unity-il2cpp-encryption-research
```

## License

Distributed under the MIT License. See [LICENSE](./LICENSE) for the full text.
