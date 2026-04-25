# Python reference decoder

A dependency-free Python 3.8+ implementation of the `EncFloat`, `EncInt`
and `EncBool` decoders described in
[`docs/encryption-scheme.md`](../../docs/encryption-scheme.md).

## Files

- `encfloat_decrypt.py` - the decoder module.

## Usage

```python
from encfloat_decrypt import (
    decrypt_enc_float,
    decrypt_enc_int,
    decrypt_enc_bool,
    encrypt_enc_float,
    encrypt_enc_int,
    encrypt_enc_bool,
    S_INT_XOR_KEY,
)

raw = bytes.fromhex("5d4b5f1a05")
print(decrypt_enc_float(raw))     # 100.0
```

## Self-test

The module ships with a built-in self-test that round-trips every supported
plain type. Run it with:

```bash
python encfloat_decrypt.py
```

Expected output:

```
encfloat_decrypt selftest passed
```

## Notes

- `S_INT_XOR_KEY` contains the 128 candidate keys reproduced from
  `new System.Random(0)`. See
  [`docs/key-table.md`](../../docs/key-table.md).
- The decoder enforces the zero short-circuit for `EncFloat` at `(0, 0)`.
- All input is treated as little-endian.
