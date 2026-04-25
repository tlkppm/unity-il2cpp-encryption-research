# C++ reference decoder

A header-only, dependency-free C++17 implementation of the `EncFloat`,
`EncInt` and `EncBool` decoders.

## Files

- `enc_decrypt.hpp` - the decoder header. Drop into any C++17 project.
- `selftest.cpp` - round-trip self-test for every supported type.

## Quick start

```cpp
#include "enc_decrypt.hpp"

using namespace unity_il2cpp_encryption;

const std::uint8_t raw[5] = {0x5D, 0x4B, 0x5F, 0x1A, 0x05};
const float plain = DecryptEncFloatBytes(raw);   // 100.0f
```

## Run the self-test

```bash
# MSVC
cl /std:c++17 /EHsc /W3 selftest.cpp
selftest.exe

# GCC / Clang
g++ -std=c++17 -O2 selftest.cpp -o selftest
./selftest
```

Expected output:

```
enc_decrypt selftest passed
```

## API summary

```cpp
namespace unity_il2cpp_encryption {

constexpr std::array<std::uint32_t, 128> kIntXorKey;

struct EncFloatRaw { std::uint32_t m_RawValue; std::uint8_t m_KeyIndex; };
struct EncIntRaw   { std::int32_t  m_RawValue; std::uint8_t m_KeyIndex; };
struct EncBoolRaw  { std::uint8_t  m_RawValue; std::uint8_t m_EncKey;   };

float        DecryptEncFloat(const EncFloatRaw&);
std::int32_t DecryptEncInt(const EncIntRaw&);
bool         DecryptEncBool(const EncBoolRaw&);

EncFloatRaw  EncryptEncFloat(float, std::uint8_t key_index);
EncIntRaw    EncryptEncInt(std::int32_t, std::uint8_t key_index);
EncBoolRaw   EncryptEncBool(bool, std::uint8_t enc_key);

float        DecryptEncFloatBytes(const std::uint8_t*);
std::int32_t DecryptEncIntBytes(const std::uint8_t*);
bool         DecryptEncBoolBytes(const std::uint8_t*);

}
```

## Notes

- The struct types are `#pragma pack(1)` so they are exactly 5 / 5 / 2
  bytes respectively, matching the in-game memory layout.
- The decoder enforces the zero short-circuit for `EncFloat` at `(0, 0)`,
  matching the disassembly.
- `kIntXorKey` is the candidate table reproduced from
  `new System.Random(0)`. To verify against a live process, see
  [`docs/key-table.md`](../../docs/key-table.md).
