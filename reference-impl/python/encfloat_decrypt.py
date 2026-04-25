"""Reference decoder for the EncFloat / EncInt / EncBool encryption family.

See docs/encryption-scheme.md for the algorithm and docs/key-table.md for the
key table reproduction. This module is dependency-free and self-contained.
"""

from __future__ import annotations

import struct
from typing import Final, List, Tuple


S_INT_XOR_KEY: Final[List[int]] = [
    0x7FFFFFFF, 0x5CF58A1A, 0x689E1E0C, 0x624E9146, 0x4771D36F,
    0x1A5F4B5D, 0x47898975, 0x73F8B1E4, 0x389948D8, 0x7D2059AD,
    0x2308BF67, 0x255D2F65, 0x3BD0F7D5, 0x50FAF8F5, 0x3C18F719,
    0x7DB721DB, 0x03E310C8, 0x6E62252B, 0x7F67887C, 0x56ADDF34,
    0x28448B3B, 0x68907037, 0x6C8CF5F8, 0x7EF6A685, 0x042D1000,
    0x5997B2EC, 0x435D475E, 0x778DEC64, 0x5803F100, 0x45FE0C53,
    0x0A61CF93, 0x17F3B2B3, 0x3A06A00D, 0x2609BA4A, 0x7E889A40,
    0x5243E929, 0x61A8CA75, 0x03E3F5CF, 0x30C4C174, 0x2BEC126C,
    0x7A8DE40F, 0x40A812F4, 0x5BA4FCBE, 0x0F3A01C2, 0x2300754D,
    0x741BC91E, 0x65BAE104, 0x2B2811EB, 0x3A85D14B, 0x12CB29B5,
    0x1C540A98, 0x347D47FE, 0x5BFF3DA8, 0x4F569946, 0x3E75BCB5,
    0x18F2EC6A, 0x70689421, 0x69A77786, 0x5E218146, 0x6DDA2082,
    0x570203FE, 0x4FFB9D10, 0x1BF4C0E4, 0x729B3C84, 0x72BE8A1A,
    0x0B150CB4, 0x6B568F57, 0x15C73D8B, 0x52725EB4, 0x69D50DEF,
    0x1C0E5766, 0x7FFF1AF8, 0x3D9D63B7, 0x537B7610, 0x5C1FFB24,
    0x679C7846, 0x0CEB7379, 0x5D52F436, 0x5BF63138, 0x101146E1,
    0x73DCD1E7, 0x18353573, 0x3D081B19, 0x4538C74B, 0x29AA01BB,
    0x55E48794, 0x3BF4750A, 0x6AB006C6, 0x6793FD94, 0x6595ADD6,
    0x61DB5507, 0x780152EE, 0x25C27488, 0x42EAA0F1, 0x54EA0E6D,
    0x2A9246FF, 0x24B35210, 0x6909C039, 0x1C7B77A7, 0x17EB6899,
    0x08C539C7, 0x4FF3A379, 0x58B5B336, 0x50B0C35B, 0x76BCD24E,
    0x1C54EF9F, 0x76DFE446, 0x0883C798, 0x73369E21, 0x56D9446E,
    0x0C0778F1, 0x13159FEB, 0x0DB1464E, 0x4E103A65, 0x79FD4E9A,
    0x3ECCCE8B, 0x12F381F7, 0x56BBF998, 0x48F13AC9, 0x1CDA0286,
    0x4F2097A9, 0x00A68891, 0x2E333FF6, 0x6CDCB0DD, 0x07F9B8E8,
    0x240D0477, 0x5A3CA670, 0x7AB2C2C5,
]
assert len(S_INT_XOR_KEY) == 128, "key table length must be 128"

ENC_FLOAT_SIZE: Final[int] = 5
ENC_INT_SIZE: Final[int] = 5
ENC_BOOL_SIZE: Final[int] = 2


def _split_5_bytes(blob: bytes) -> Tuple[int, int]:
    if len(blob) < 5:
        raise ValueError(f"need 5 bytes, got {len(blob)}")
    raw_value = int.from_bytes(blob[:4], "little", signed=False)
    key_index = blob[4]
    return raw_value, key_index


def decrypt_enc_float(blob: bytes) -> float:
    raw_value, key_index = _split_5_bytes(blob)
    if raw_value == 0 and key_index == 0:
        return 0.0
    plain_bits = S_INT_XOR_KEY[key_index % 128] ^ raw_value
    return struct.unpack("<f", plain_bits.to_bytes(4, "little"))[0]


def decrypt_enc_int(blob: bytes) -> int:
    raw_value, key_index = _split_5_bytes(blob)
    plain_unsigned = S_INT_XOR_KEY[key_index % 128] ^ raw_value
    if plain_unsigned >= 0x80000000:
        return plain_unsigned - 0x1_0000_0000
    return plain_unsigned


def decrypt_enc_bool(blob: bytes) -> bool:
    if len(blob) < 2:
        raise ValueError(f"need 2 bytes, got {len(blob)}")
    raw_value = blob[0]
    enc_key = blob[1]
    return ((raw_value ^ enc_key) & 0xFF) == 0x80


def encrypt_enc_float(value: float, key_index: int) -> bytes:
    if not 0 <= key_index < 128:
        raise ValueError("key_index must be in [0, 128)")
    plain_bits = struct.unpack("<I", struct.pack("<f", value))[0]
    raw_value = (S_INT_XOR_KEY[key_index] ^ plain_bits) & 0xFFFFFFFF
    return raw_value.to_bytes(4, "little") + bytes([key_index])


def encrypt_enc_int(value: int, key_index: int) -> bytes:
    if not 0 <= key_index < 128:
        raise ValueError("key_index must be in [0, 128)")
    plain_unsigned = value & 0xFFFFFFFF
    raw_value = (S_INT_XOR_KEY[key_index] ^ plain_unsigned) & 0xFFFFFFFF
    return raw_value.to_bytes(4, "little") + bytes([key_index])


def encrypt_enc_bool(value: bool, enc_key: int) -> bytes:
    enc_key &= 0xFF
    plaintext = 0x80 if value else 0x40
    raw_value = (enc_key ^ plaintext) & 0xFF
    return bytes([raw_value, enc_key])


def _selftest() -> None:
    def _f32(v: float) -> float:
        return struct.unpack("<f", struct.pack("<f", v))[0]

    for k in range(128):
        for v in (100.0, 33.3, -1.5, 12.5, 0.0, 1.4e-45, 1e30):
            expected = _f32(v)
            blob = encrypt_enc_float(v, key_index=k)
            decoded = decrypt_enc_float(blob)
            assert decoded == expected, (
                f"EncFloat round trip failed for v={v}, key={k}: "
                f"expected {expected}, got {decoded}"
            )

    assert decrypt_enc_float(bytes(5)) == 0.0, "EncFloat zero short circuit"

    for v in (0, 1, -1, 100, -100, 0x7FFFFFFF, -0x80000000):
        for k in (0, 1, 17, 127):
            blob = encrypt_enc_int(v, key_index=k)
            assert decrypt_enc_int(blob) == v, (
                f"EncInt round trip failed for v={v}, key={k}"
            )

    for v in (True, False):
        for k in (0, 1, 0x33, 0xFF):
            blob = encrypt_enc_bool(v, enc_key=k)
            assert decrypt_enc_bool(blob) is v, (
                f"EncBool round trip failed for {v}, key={k}"
            )

    print("encfloat_decrypt selftest passed")


if __name__ == "__main__":
    _selftest()
