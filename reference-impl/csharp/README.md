# C\# reference decoder

A self-contained C# 9.0 / .NET 6+ decoder for the `EncFloat`, `EncInt` and
`EncBool` types. Drops into any console, library, or Unity Editor script
project.

## Files

- `EncFloatDecoder.cs` - decoder + round-trip encoder + built-in self-test.

## Quick start

```csharp
using UnityIl2cppEncryption;

byte[] raw = new byte[] { 0x5D, 0x4B, 0x5F, 0x1A, 0x05 };
float plain = EncFloatDecoder.Decrypt(raw);
Console.WriteLine(plain);   // 100
```

## Self-test

```csharp
UnityIl2cppEncryption.SelfTest.RunOrThrow();
```

The self-test round-trips representative values for every supported type
and throws on the first mismatch.

## Project setup

The file has no external dependencies and targets any C# 9.0 / .NET 6+
project. To use it as a NuGet-style library, copy the file into a project
configured for `unsafe` code (the `BitConverter*` helpers use
`unsafe` for the `float` to `uint` reinterpretation):

```xml
<PropertyGroup>
  <AllowUnsafeBlocks>true</AllowUnsafeBlocks>
  <LangVersion>latest</LangVersion>
</PropertyGroup>
```

If you cannot use unsafe code, replace the helpers with
`BitConverter.SingleToUInt32Bits` / `BitConverter.UInt32BitsToSingle`
(available in .NET 6 and later).
