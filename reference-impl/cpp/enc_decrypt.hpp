#pragma once

#include <array>
#include <cstdint>
#include <cstring>

namespace unity_il2cpp_encryption {

inline constexpr std::array<std::uint32_t, 128> kIntXorKey = {{
    0x7FFFFFFFu, 0x5CF58A1Au, 0x689E1E0Cu, 0x624E9146u, 0x4771D36Fu,
    0x1A5F4B5Du, 0x47898975u, 0x73F8B1E4u, 0x389948D8u, 0x7D2059ADu,
    0x2308BF67u, 0x255D2F65u, 0x3BD0F7D5u, 0x50FAF8F5u, 0x3C18F719u,
    0x7DB721DBu, 0x03E310C8u, 0x6E62252Bu, 0x7F67887Cu, 0x56ADDF34u,
    0x28448B3Bu, 0x68907037u, 0x6C8CF5F8u, 0x7EF6A685u, 0x042D1000u,
    0x5997B2ECu, 0x435D475Eu, 0x778DEC64u, 0x5803F100u, 0x45FE0C53u,
    0x0A61CF93u, 0x17F3B2B3u, 0x3A06A00Du, 0x2609BA4Au, 0x7E889A40u,
    0x5243E929u, 0x61A8CA75u, 0x03E3F5CFu, 0x30C4C174u, 0x2BEC126Cu,
    0x7A8DE40Fu, 0x40A812F4u, 0x5BA4FCBEu, 0x0F3A01C2u, 0x2300754Du,
    0x741BC91Eu, 0x65BAE104u, 0x2B2811EBu, 0x3A85D14Bu, 0x12CB29B5u,
    0x1C540A98u, 0x347D47FEu, 0x5BFF3DA8u, 0x4F569946u, 0x3E75BCB5u,
    0x18F2EC6Au, 0x70689421u, 0x69A77786u, 0x5E218146u, 0x6DDA2082u,
    0x570203FEu, 0x4FFB9D10u, 0x1BF4C0E4u, 0x729B3C84u, 0x72BE8A1Au,
    0x0B150CB4u, 0x6B568F57u, 0x15C73D8Bu, 0x52725EB4u, 0x69D50DEFu,
    0x1C0E5766u, 0x7FFF1AF8u, 0x3D9D63B7u, 0x537B7610u, 0x5C1FFB24u,
    0x679C7846u, 0x0CEB7379u, 0x5D52F436u, 0x5BF63138u, 0x101146E1u,
    0x73DCD1E7u, 0x18353573u, 0x3D081B19u, 0x4538C74Bu, 0x29AA01BBu,
    0x55E48794u, 0x3BF4750Au, 0x6AB006C6u, 0x6793FD94u, 0x6595ADD6u,
    0x61DB5507u, 0x780152EEu, 0x25C27488u, 0x42EAA0F1u, 0x54EA0E6Du,
    0x2A9246FFu, 0x24B35210u, 0x6909C039u, 0x1C7B77A7u, 0x17EB6899u,
    0x08C539C7u, 0x4FF3A379u, 0x58B5B336u, 0x50B0C35Bu, 0x76BCD24Eu,
    0x1C54EF9Fu, 0x76DFE446u, 0x0883C798u, 0x73369E21u, 0x56D9446Eu,
    0x0C0778F1u, 0x13159FEBu, 0x0DB1464Eu, 0x4E103A65u, 0x79FD4E9Au,
    0x3ECCCE8Bu, 0x12F381F7u, 0x56BBF998u, 0x48F13AC9u, 0x1CDA0286u,
    0x4F2097A9u, 0x00A68891u, 0x2E333FF6u, 0x6CDCB0DDu, 0x07F9B8E8u,
    0x240D0477u, 0x5A3CA670u, 0x7AB2C2C5u
}};

#pragma pack(push, 1)
struct EncFloatRaw {
    std::uint32_t m_RawValue;
    std::uint8_t  m_KeyIndex;
};
struct EncIntRaw {
    std::int32_t  m_RawValue;
    std::uint8_t  m_KeyIndex;
};
struct EncBoolRaw {
    std::uint8_t  m_RawValue;
    std::uint8_t  m_EncKey;
};
#pragma pack(pop)

static_assert(sizeof(EncFloatRaw) == 5, "EncFloat must be 5 bytes");
static_assert(sizeof(EncIntRaw)   == 5, "EncInt must be 5 bytes");
static_assert(sizeof(EncBoolRaw)  == 2, "EncBool must be 2 bytes");

inline float DecryptEncFloat(const EncFloatRaw& v) noexcept {
    if (v.m_RawValue == 0 && v.m_KeyIndex == 0) return 0.0f;
    const std::uint32_t plain =
        kIntXorKey[v.m_KeyIndex % kIntXorKey.size()] ^ v.m_RawValue;
    float out;
    std::memcpy(&out, &plain, sizeof(float));
    return out;
}

inline std::int32_t DecryptEncInt(const EncIntRaw& v) noexcept {
    const std::uint32_t raw  = static_cast<std::uint32_t>(v.m_RawValue);
    const std::uint32_t key  = kIntXorKey[v.m_KeyIndex % kIntXorKey.size()];
    return static_cast<std::int32_t>(key ^ raw);
}

inline bool DecryptEncBool(const EncBoolRaw& v) noexcept {
    return static_cast<std::uint8_t>(v.m_RawValue ^ v.m_EncKey) == 0x80;
}

inline EncFloatRaw EncryptEncFloat(float value, std::uint8_t key_index) noexcept {
    std::uint32_t plain_bits;
    std::memcpy(&plain_bits, &value, sizeof(plain_bits));
    EncFloatRaw out{};
    out.m_KeyIndex = static_cast<std::uint8_t>(key_index % kIntXorKey.size());
    out.m_RawValue = kIntXorKey[out.m_KeyIndex] ^ plain_bits;
    return out;
}

inline EncIntRaw EncryptEncInt(std::int32_t value, std::uint8_t key_index) noexcept {
    EncIntRaw out{};
    out.m_KeyIndex = static_cast<std::uint8_t>(key_index % kIntXorKey.size());
    const std::uint32_t plain_bits = static_cast<std::uint32_t>(value);
    out.m_RawValue = static_cast<std::int32_t>(kIntXorKey[out.m_KeyIndex] ^ plain_bits);
    return out;
}

inline EncBoolRaw EncryptEncBool(bool value, std::uint8_t enc_key) noexcept {
    EncBoolRaw out{};
    out.m_EncKey = enc_key;
    out.m_RawValue = static_cast<std::uint8_t>(enc_key ^ (value ? 0x80 : 0x40));
    return out;
}

inline float DecryptEncFloatBytes(const std::uint8_t* p) noexcept {
    EncFloatRaw v{};
    std::memcpy(&v, p, sizeof(v));
    return DecryptEncFloat(v);
}
inline std::int32_t DecryptEncIntBytes(const std::uint8_t* p) noexcept {
    EncIntRaw v{};
    std::memcpy(&v, p, sizeof(v));
    return DecryptEncInt(v);
}
inline bool DecryptEncBoolBytes(const std::uint8_t* p) noexcept {
    EncBoolRaw v{};
    std::memcpy(&v, p, sizeof(v));
    return DecryptEncBool(v);
}

}
