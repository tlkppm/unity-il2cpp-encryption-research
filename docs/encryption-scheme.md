# Encryption scheme reference

This document is the normative reference for the encryption scheme studied in
this repository. It states the byte layout of every encrypted struct, the
exact algorithm of every encryption and decryption operation, and the
lifecycle of the shared key state.

The reference is grounded in disassembly of a 32-bit IL2CPP binary
(`GameAssembly.dll`, x86, image base `0x10000000`). All cited offsets refer to
the version studied; see [symbols-reference.md](./symbols-reference.md) for
the full table.

## Notation

The disassembly uses 32-bit little-endian integers throughout. The notation
in this document follows these conventions:

- `u8`, `u16`, `u32`, `i32` denote unsigned and signed integers of the
  indicated bit width.
- `IntBitsOf(f)` denotes the IEEE 754 bit pattern of a `float` reinterpreted
  as `u32`. The reverse is `FloatFromBits(b)`.
- All XOR operations are bitwise on `u32` unless explicitly typed.
- `Random(0)` denotes an instance of the .NET BCL `System.Random` class
  constructed with seed `0`. The .NET BCL `Random` algorithm is a Knuth
  subtractive PRNG specified in detail in the .NET reference source. The Mono
  BCL implementation used by IL2CPP produces identical output for a given
  seed.

## EncFloat

`EncFloat` is a 5-byte value type representing one obfuscated `float`.

### Layout

| Offset | Size | Type | Field        |
| ------ | ---- | ---- | ------------ |
| 0x00   | 4    | u32  | `m_RawValue` |
| 0x04   | 1    | u8   | `m_KeyIndex` |

The struct has no other fields. Its size is exactly 5 bytes (no padding).

### Encryption

```
EncFloat.Enc(this, value: float):
    KeyFactory.EnsureInitialized()
    this.m_KeyIndex = (this.m_KeyIndex + 1) mod KeyFactory.MaxKeyIndex
    this.m_RawValue = KeyFactory.s_IntXorKey[this.m_KeyIndex]
                      XOR IntBitsOf(value)
```

`KeyFactory.MaxKeyIndex` is `0x80` (decimal 128). The increment-then-modulo
order means that calling `Enc` repeatedly walks the key index through
`1, 2, ..., 127, 0, 1, ...`. Index `0` is a sentinel, see
[The KeyFactory key table](#the-keyfactory-key-table).

### Decryption

```
EncFloat.Dec(this) -> float:
    if this.m_RawValue == 0 and this.m_KeyIndex == 0:
        return 0.0
    plain = KeyFactory.s_IntXorKey[this.m_KeyIndex] XOR this.m_RawValue
    return FloatFromBits(plain)
```

The early-out is required: a zero-initialized `EncFloat` has both fields zero
and must decode to `0.0` even before the key table is populated. Without the
guard, the decoder would index into a partially-initialized table and produce
undefined behaviour.

## EncInt

`EncInt` is structurally identical to `EncFloat`. The only difference is that
the plaintext is interpreted as `i32` rather than re-cast through IEEE 754.

### Layout

| Offset | Size | Type | Field        |
| ------ | ---- | ---- | ------------ |
| 0x00   | 4    | i32  | `m_RawValue` |
| 0x04   | 1    | u8   | `m_KeyIndex` |

### Encryption

```
EncInt.Enc(this, value: i32):
    KeyFactory.EnsureInitialized()
    this.m_KeyIndex = (this.m_KeyIndex + 1) mod KeyFactory.MaxKeyIndex
    this.m_RawValue = KeyFactory.s_IntXorKey[this.m_KeyIndex] XOR value
```

### Decryption

```
EncInt.Dec(this) -> i32:
    return KeyFactory.s_IntXorKey[this.m_KeyIndex] XOR this.m_RawValue
```

`EncInt` has no zero short-circuit. If a fresh `EncInt` value is read before
`KeyFactory.s_IntXorKey` is initialized, the decoder will dereference a
freshly-allocated zero-filled array and return `0`, which is the desired
default for `EncInt.Zero`.

## EncShort, EncLong, EncULong

These types reuse `KeyFactory.s_IntXorKey` but layer additional packing or
truncation. Their full layout was not captured in this study; consult
disassembly for any binary that uses them. The shared property is that they
all key off `KeyFactory.MaxKeyIndex` and consult `s_IntXorKey`. Decoding
follows the same XOR-with-key pattern as `EncInt`.

## EncBool

`EncBool` is a 2-byte value type that is independent of `KeyFactory`. It uses
its own rolling 1-byte key.

### Layout

| Offset | Size | Type | Field        |
| ------ | ---- | ---- | ------------ |
| 0x00   | 1    | u8   | `m_RawValue` |
| 0x01   | 1    | u8   | `m_EncKey`   |

### Encryption

```
EncBool.Enc(this, value: bool):
    this.m_EncKey  = (this.m_EncKey + 1) mod 255
    plaintext_byte = 0x80 if value else 0x40
    this.m_RawValue = this.m_EncKey XOR plaintext_byte
```

### Decryption

```
EncBool.Dec(this) -> bool:
    return (this.m_RawValue XOR this.m_EncKey) == 0x80
```

The `0x80` versus `0x40` choice ensures that the decoded byte is well-defined
even if a third-party tampers with `m_RawValue`: any value other than `0x80`
or `0x40` after XOR will be silently treated as `false`.

## The KeyFactory key table

`KeyFactory` is the static class that owns the shared key state. Its layout
in the IL2CPP class metadata is:

| Offset | Size | Type            | Field            |
| ------ | ---- | --------------- | ---------------- |
| 0x00   | 1    | u8              | `MaxKeyIndex`    |
| 0x04   | 4    | object pointer  | `s_Random`       |
| 0x08   | 4    | array pointer   | `s_ByteXorKey`   |
| 0x0C   | 4    | array pointer   | `s_IntXorKey`    |

`s_ByteXorKey` is a `byte[200]`. `s_IntXorKey` is an `int[128]`. Both are
lazily allocated; reads before initialization observe `null`.

### Static constructor

```
KeyFactory..cctor():
    KeyFactory.MaxKeyIndex   = 0x80
    KeyFactory.s_Random      = new System.Random(0)
    KeyFactory.s_ByteXorKey  = new byte[200]    # all zero
    KeyFactory.s_IntXorKey   = new int[128]
    KeyFactory.s_IntXorKey[0] = 0x7FFFFFFF       # sentinel
```

Index `0` is set to `int.MaxValue` and acts as a sentinel: any field whose
`m_KeyIndex` is `0` after first construction returns the wrapped plaintext
unchanged because the encryption operation always advances the index to
`1` before the first XOR.

### Lazy initialization

`KeyFactory.InitIntXorKey()` is invoked exactly once and populates indices
`1` through `127`:

```
KeyFactory.InitIntXorKey():
    if KeyFactory.s_IntXorKeyInitialized:
        return
    rng = KeyFactory.s_Random   # the same instance from the cctor
    for i in 1..127:
        KeyFactory.s_IntXorKey[i] = rng.Next()
    KeyFactory.s_IntXorKeyInitialized = true
```

`Random.Next()` (the parameterless overload) returns a non-negative `i32` in
the range `[0, 0x7FFFFFFF)`. The .NET BCL implementation is deterministic
and reproducible; see [key-table.md](./key-table.md) for the full table.

`KeyFactory.InitByteXorKey()` is the analogous initializer for
`s_ByteXorKey`. It calls `Random.NextBytes(byte[])` on the same `s_Random`
instance, after `InitIntXorKey()`. Because both initializers consume the same
PRNG state, the order in which they run affects the resulting byte table but
not the int table.

## Object reference layout

The struct fields are accessed in disassembly through the IL2CPP class
metadata. Two indirections matter:

```
g_KeyFactory_class -> static_fields_data (offset 0x5C in Il2CppClass)
                   -> [+0x00] MaxKeyIndex
                   -> [+0x04] s_Random
                   -> [+0x08] s_ByteXorKey   (byte[] object pointer)
                   -> [+0x0C] s_IntXorKey    (int[]  object pointer)
```

For an IL2CPP managed array, the data layout is:

```
array_object:
  +0x00  Il2CppArray header (vtable, klass, monitor, bounds)
  +0x0C  u32  length
  +0x10  T    elements[length]
```

So the int at index `i` lives at `s_IntXorKey + 0x10 + i*4`.

## Disassembly excerpts

The following disassembly fragments correspond to the algorithms above. They
are reproduced for verification only; the addresses are specific to the build
captured in this study.

### EncFloat.Enc at RVA 0x04D11EB0

```
push    ebp
mov     ebp, esp
cmp     byte_15F7846D, 0
jnz     short loc_init_done
push    offset g_KeyFactory_class
call    sub_il2cpp_class_init
add     esp, 4
mov     byte_15F7846D, 1
loc_init_done:
push    ebx
push    esi
mov     esi, [ebp+8]              ; this = EncFloat*
mov     bl,  [esi+4]              ; bl = m_KeyIndex
inc     bl                         ; bl = m_KeyIndex + 1
mov     [esi+4], bl
mov     eax, g_KeyFactory_class
mov     eax, [eax+5Ch]            ; static_fields_data
movzx   ecx, byte ptr [eax]       ; ecx = MaxKeyIndex (0x80)
xor     edx, edx
movzx   eax, bl
div     ecx                        ; edx = bl mod 0x80
mov     [esi+4], dl
mov     eax, g_KeyFactory_class
mov     eax, [eax+5Ch]
mov     ecx, [eax+0Ch]            ; s_IntXorKey
movzx   eax, dl
mov     eax, [ecx+eax*4+10h]      ; s_IntXorKey[index]
xor     eax, [ebp+0Ch]            ; XOR with input value
mov     [esi], eax                ; store as m_RawValue
pop     esi
pop     ebx
pop     ebp
retn
```

### EncFloat.Dec at RVA 0x04D12350

```
push    ebp
mov     ebp, esp
push    esi
mov     esi, [ebp+8]               ; this
mov     edi, [esi]                  ; m_RawValue
movzx   eax, byte ptr [esi+4]       ; m_KeyIndex
test    edi, edi
jnz     short loc_decrypt
test    eax, eax
jz      short loc_zero_short_circuit ; return 0.0f
loc_decrypt:
mov     eax, g_KeyFactory_class
mov     eax, [eax+5Ch]              ; static_fields_data
mov     eax, [eax+0Ch]              ; s_IntXorKey
movzx   ecx, byte ptr [esi+4]
mov     eax, [eax+ecx*4+10h]        ; s_IntXorKey[index]
xor     eax, edi                     ; XOR with m_RawValue
; cast to float on the FPU stack
```

The `loc_zero_short_circuit` block is the special case for a freshly-zeroed
`EncFloat`. It avoids dereferencing a possibly-null `s_IntXorKey`.

### EncBool.Enc at RVA 0x04D11750

```
mov     esi, [ebp+8]              ; this
movzx   eax, byte ptr [esi+1]     ; m_EncKey
inc     eax
mov     ecx, eax
xor     edx, edx
mov     eax, ecx
mov     ecx, 0xFF                  ; modulus 255
div     ecx                        ; edx = (m_EncKey + 1) mod 255
mov     al, dl
mov     [esi+1], al                ; new m_EncKey
movzx   eax, al
test    byte ptr [ebp+0Ch], 1     ; bool argument
jz      short loc_false
xor     eax, 0x80
jmp     short loc_store
loc_false:
xor     eax, 0x40
loc_store:
mov     [esi], al                 ; m_RawValue
```

### EncBool.Dec at RVA 0x04D11A30

```
mov     eax, [ecx]                 ; ecx = this; eax = packed u16
movzx   edx, ah                    ; m_EncKey
xor     al, dl
cmp     al, 0x80
sete    al
movzx   eax, al                    ; bool result
```

## Implementation notes

The decoder implementations in [`reference-impl/`](../reference-impl/) follow
the algorithms above byte-for-byte. They agree on:

- The 5-byte layout of `EncFloat` and `EncInt`, and the 2-byte layout of
  `EncBool`.
- The XOR-with-`s_IntXorKey[m_KeyIndex]` decryption.
- The `0x7FFFFFFF` sentinel at index `0` of the key table.
- The 127-call expansion of `Random.Next()` to populate indices `1` through
  `127`.
- The early-out for a fresh `EncFloat` at `(0, 0)`.
- The XOR-with-`m_EncKey`-then-compare-to-`0x80` for `EncBool`.

Any divergence from these properties is a bug in the corresponding decoder.

## See also

- [decryption-guide.md](./decryption-guide.md) for end-to-end examples.
- [key-table.md](./key-table.md) for the expanded 128-entry table.
- [symbols-reference.md](./symbols-reference.md) for RVA and offset tables.
