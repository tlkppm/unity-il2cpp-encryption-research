using System;
using System.Runtime.CompilerServices;

namespace UnityIl2cppEncryption
{
    public static class IntXorKey
    {
        public const int Length = 128;

        public static readonly uint[] Table = new uint[Length]
        {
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
            0x240D0477u, 0x5A3CA670u, 0x7AB2C2C5u,
        };
    }

    public static class EncFloatDecoder
    {
        public const int RawSize = 5;

        public static float Decrypt(ReadOnlySpan<byte> blob)
        {
            if (blob.Length < RawSize)
                throw new ArgumentException("EncFloat needs 5 bytes", nameof(blob));

            uint rawValue = (uint)(blob[0] | (blob[1] << 8) | (blob[2] << 16) | (blob[3] << 24));
            byte keyIndex = blob[4];
            if (rawValue == 0 && keyIndex == 0) return 0.0f;
            uint plainBits = IntXorKey.Table[keyIndex % IntXorKey.Length] ^ rawValue;
            return BitConverterFromUInt32(plainBits);
        }

        public static byte[] Encrypt(float value, byte keyIndex)
        {
            if (keyIndex >= IntXorKey.Length)
                throw new ArgumentOutOfRangeException(nameof(keyIndex));
            uint plainBits = BitConverterToUInt32(value);
            uint rawValue = IntXorKey.Table[keyIndex] ^ plainBits;
            return new byte[]
            {
                (byte)(rawValue & 0xFF),
                (byte)((rawValue >> 8) & 0xFF),
                (byte)((rawValue >> 16) & 0xFF),
                (byte)((rawValue >> 24) & 0xFF),
                keyIndex,
            };
        }

        [MethodImpl(MethodImplOptions.AggressiveInlining)]
        private static unsafe float BitConverterFromUInt32(uint v)
        {
            return *(float*)&v;
        }

        [MethodImpl(MethodImplOptions.AggressiveInlining)]
        private static unsafe uint BitConverterToUInt32(float v)
        {
            return *(uint*)&v;
        }
    }

    public static class EncIntDecoder
    {
        public const int RawSize = 5;

        public static int Decrypt(ReadOnlySpan<byte> blob)
        {
            if (blob.Length < RawSize)
                throw new ArgumentException("EncInt needs 5 bytes", nameof(blob));
            uint rawValue = (uint)(blob[0] | (blob[1] << 8) | (blob[2] << 16) | (blob[3] << 24));
            byte keyIndex = blob[4];
            uint plainUnsigned = IntXorKey.Table[keyIndex % IntXorKey.Length] ^ rawValue;
            return unchecked((int)plainUnsigned);
        }

        public static byte[] Encrypt(int value, byte keyIndex)
        {
            if (keyIndex >= IntXorKey.Length)
                throw new ArgumentOutOfRangeException(nameof(keyIndex));
            uint plainUnsigned = unchecked((uint)value);
            uint rawValue = IntXorKey.Table[keyIndex] ^ plainUnsigned;
            return new byte[]
            {
                (byte)(rawValue & 0xFF),
                (byte)((rawValue >> 8) & 0xFF),
                (byte)((rawValue >> 16) & 0xFF),
                (byte)((rawValue >> 24) & 0xFF),
                keyIndex,
            };
        }
    }

    public static class EncBoolDecoder
    {
        public const int RawSize = 2;

        public static bool Decrypt(ReadOnlySpan<byte> blob)
        {
            if (blob.Length < RawSize)
                throw new ArgumentException("EncBool needs 2 bytes", nameof(blob));
            return ((blob[0] ^ blob[1]) & 0xFF) == 0x80;
        }

        public static byte[] Encrypt(bool value, byte encKey)
        {
            byte plain = value ? (byte)0x80 : (byte)0x40;
            byte rawValue = (byte)(encKey ^ plain);
            return new byte[] { rawValue, encKey };
        }
    }

    public static class SelfTest
    {
        public static void RunOrThrow()
        {
            var blob = EncFloatDecoder.Encrypt(100.0f, 5);
            if (EncFloatDecoder.Decrypt(blob) != 100.0f)
                throw new Exception("EncFloat round trip failed");

            byte[] zero = new byte[5];
            if (EncFloatDecoder.Decrypt(zero) != 0.0f)
                throw new Exception("EncFloat zero short circuit failed");

            int[] intCases = { 0, 1, -1, 100, -100, int.MaxValue, int.MinValue };
            foreach (int v in intCases)
            {
                var b = EncIntDecoder.Encrypt(v, 17);
                if (EncIntDecoder.Decrypt(b) != v)
                    throw new Exception($"EncInt round trip failed for {v}");
            }

            foreach (bool v in new[] { true, false })
            {
                foreach (byte k in new byte[] { 0, 1, 0x33, 0xFF })
                {
                    var b = EncBoolDecoder.Encrypt(v, k);
                    if (EncBoolDecoder.Decrypt(b) != v)
                        throw new Exception($"EncBool round trip failed for {v}, key={k}");
                }
            }
        }
    }
}
