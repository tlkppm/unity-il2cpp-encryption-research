# Decryption guide

This guide walks through decoding a captured `EncFloat`, `EncInt`, or
`EncBool` value end to end. It assumes you have already obtained the raw
bytes of the encrypted field and that the studied build matches the layout
documented in [encryption-scheme.md](./encryption-scheme.md).

## Prerequisites

- The five raw bytes of the `EncFloat` (or `EncInt`) field, or the two raw
  bytes of the `EncBool` field. Endianness is little-endian.
- The 128-entry key table. The table is reproduced from `new Random(0)`. See
  [key-table.md](./key-table.md) or
  [`data/int-xor-key-table.json`](../data/int-xor-key-table.json).
- A runtime that matches one of the reference implementations:
  - Python 3.8 or later, or
  - .NET 6.0 or later, or
  - A C++17 compiler.

## Step 1. Confirm the byte layout

`EncFloat` and `EncInt` use the layout:

```
offset 0   1   2   3   4
       +---+---+---+---+---+
       | m_RawValue (LE)   | m_KeyIndex |
       +---+---+---+---+---+
```

`EncBool` uses:

```
offset 0   1
       +---+---+
       | m_RawValue | m_EncKey |
       +---+---+
```

When dumping memory with a debugger, an external tool, or an in-process
hook, ensure you are reading the struct from the start of the `EncFloat`
instance. Mistakenly offsetting by one byte will produce garbage that
appears to decrypt successfully because XOR is symmetric.

## Step 2. Decrypt the field

### Python

```python
from reference_impl.python.encfloat_decrypt import (
    decrypt_enc_float,
    decrypt_enc_int,
    decrypt_enc_bool,
)

raw = bytes.fromhex("5d 4b 5f 1a 05".replace(" ", ""))  # 5 bytes
plain = decrypt_enc_float(raw)
print(plain)   # 100.0
```

### C\#

```csharp
using UnityIl2cppEncryption;

byte[] raw = new byte[] { 0x5D, 0x4B, 0x5F, 0x1A, 0x05 };
float plain = EncFloatDecoder.Decrypt(raw);
Console.WriteLine(plain);   // 100
```

### C++

```cpp
#include "enc_decrypt.hpp"

using namespace dmmdzz;

const std::uint8_t raw[5] = {0x5D, 0x4B, 0x5F, 0x1A, 0x05};
const float plain = DecryptEncFloatBytes(raw);
// plain == 100.0f
```

## Step 3. Validate the result

Sanity checks for `EncFloat`:

- A typical health value is a small positive `float` such as `100.0`,
  `33.3`, `12.5`. If the decoder returns `NaN` or `1.4e-45`, the input bytes
  are most likely misaligned.
- `EncFloat.Zero` decodes to exactly `0.0` regardless of the key table state
  because of the zero short-circuit. A captured field with all zero bytes is
  not informative; capture again after the value has been written at least
  once.

Sanity checks for `EncInt`:

- The decoder returns the plaintext `i32`. For visible UI counters such as
  ammunition or currency, expect values in a sensible range.
- The high bit of the plaintext can be set; do not zero-extend it. Use a
  signed comparison if the field is logically signed.

Sanity checks for `EncBool`:

- A correctly captured `EncBool` decodes to either `true` or `false`. If the
  raw byte XOR result is neither `0x80` nor `0x40`, the input is corrupt.

## Worked example: round trip a known plaintext

The following Python session produces a `(m_RawValue, m_KeyIndex)` pair that
encrypts `100.0f`, decrypts it back, and verifies the result:

```python
import struct
from reference_impl.python.encfloat_decrypt import (
    S_INT_XOR_KEY,
    decrypt_enc_float,
)

key_index = 5
plain_in = 100.0
plain_bits = struct.unpack("<I", struct.pack("<f", plain_in))[0]
raw_value = S_INT_XOR_KEY[key_index] ^ plain_bits

raw_bytes = struct.pack("<I", raw_value) + bytes([key_index])
print("encoded raw bytes:", raw_bytes.hex())

plain_out = decrypt_enc_float(raw_bytes)
print("decoded plaintext:", plain_out)
assert plain_out == plain_in
```

Expected output:

```
encoded raw bytes: 5d4b5f1a05
decoded plaintext: 100.0
```

## Worked example: dump and decode an array of EncFloat fields

In a forensic context you will often have a contiguous block of N
`EncFloat` instances, for example a `BattleProperties` struct holding life,
maxLife, shield, and so on. The block is exactly `5 * N` bytes. Decode each
one in turn:

```python
import struct
from reference_impl.python.encfloat_decrypt import decrypt_enc_float

def decrypt_array(blob: bytes, count: int) -> list[float]:
    if len(blob) < 5 * count:
        raise ValueError("blob too small")
    return [decrypt_enc_float(blob[i*5:(i+1)*5]) for i in range(count)]
```

For an `EncBool[N]`, replace `5` with `2` and call `decrypt_enc_bool`.

## Encrypted struct families in the studied build

These struct families share the layout described above and can be decoded
with the same set of decoders:

| Struct      | Element size | Plain type | Notes                              |
| ----------- | ------------ | ---------- | ---------------------------------- |
| `EncFloat`  | 5 bytes      | `float`    | Zero short-circuit on `(0, 0)`.    |
| `EncInt`    | 5 bytes      | `int32`    | No short-circuit.                  |
| `EncShort`  | 5 bytes      | `int16`    | Same key table; high bytes masked. |
| `EncLong`   | 9 bytes      | `int64`    | Two key indices.                   |
| `EncULong`  | 9 bytes      | `uint64`   | Same as `EncLong`.                 |
| `EncBool`   | 2 bytes      | `bool`     | Independent rolling key.           |
| `EncByte`   | 2 bytes      | `byte`     | Uses `s_ByteXorKey` instead.       |

The Python, C# and C++ reference implementations cover `EncFloat`,
`EncInt`, and `EncBool`. The remaining struct families are described in the
[encryption scheme reference](./encryption-scheme.md) for completeness.

## Common pitfalls

### Wrong endianness

The struct is stored little-endian on x86 and x64 IL2CPP targets. Ensure
your byte parser uses little-endian order when assembling the four-byte
`m_RawValue`.

### Wrong key table version

If a study covers multiple builds of the same game, only the first PRNG seed
of `0` is observed in the studied build. Future builds may change the seed,
which would invalidate the published candidate table. The decoder is still
correct; only the table needs to be regenerated.

### Reading before init

A field accessed in memory before `KeyFactory.InitIntXorKey()` has run will
have `m_KeyIndex == 0` and the array pointer at offset `0x0C` will be
`null`. The decoder should observe the zero short-circuit on `EncFloat` and
return zero for any field; if the in-process layout differs, your reader
must handle the null array explicitly.

### Mistaking `EncBool` for the low byte of `EncFloat`

`EncFloat` is 5 bytes. The first byte is the low byte of `m_RawValue`, not
an `EncBool`. Do not parse a 5-byte field as `(EncBool, EncFloat-1)` by
accident.

## See also

- [encryption-scheme.md](./encryption-scheme.md) for the algorithm.
- [key-table.md](./key-table.md) for the full table.
- [symbols-reference.md](./symbols-reference.md) for RVAs.
