#include "enc_decrypt.hpp"

#include <cassert>
#include <cstdio>
#include <cstring>

using namespace unity_il2cpp_encryption;

static void TestEncFloatRoundTrip() {
    const float values[] = { 100.0f, 33.3f, -1.5f, 0.0f, 1.4e-45f, 12.5f };
    for (float v : values) {
        for (std::uint8_t k = 0; k < 128; ++k) {
            const auto raw = EncryptEncFloat(v, k);
            const float back = DecryptEncFloat(raw);
            if (v == 0.0f && k == 0) {
                assert(back == 0.0f);
            } else {
                std::uint32_t a, b;
                std::memcpy(&a, &v, 4);
                std::memcpy(&b, &back, 4);
                assert(a == b);
            }
        }
    }
}

static void TestEncFloatZeroShortCircuit() {
    EncFloatRaw zero{};
    assert(DecryptEncFloat(zero) == 0.0f);

    const std::uint8_t bytes[5] = { 0, 0, 0, 0, 0 };
    assert(DecryptEncFloatBytes(bytes) == 0.0f);
}

static void TestEncIntRoundTrip() {
    const std::int32_t values[] = {
        0, 1, -1, 100, -100, 0x7FFFFFFF, static_cast<std::int32_t>(0x80000000),
    };
    for (std::int32_t v : values) {
        for (std::uint8_t k = 0; k < 128; ++k) {
            const auto raw = EncryptEncInt(v, k);
            assert(DecryptEncInt(raw) == v);
        }
    }
}

static void TestEncBoolRoundTrip() {
    const std::uint8_t keys[] = { 0, 1, 0x33, 0x80, 0xFE, 0xFF };
    for (bool v : { true, false }) {
        for (std::uint8_t k : keys) {
            const auto raw = EncryptEncBool(v, k);
            assert(DecryptEncBool(raw) == v);
        }
    }
}

int main() {
    TestEncFloatRoundTrip();
    TestEncFloatZeroShortCircuit();
    TestEncIntRoundTrip();
    TestEncBoolRoundTrip();
    std::printf("enc_decrypt selftest passed\n");
    return 0;
}
