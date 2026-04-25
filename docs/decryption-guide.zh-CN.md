# 解密方法指南

本指南端到端讲解如何对捕获到的 `EncFloat`、`EncInt` 或 `EncBool` 值进行解
码。前提是你已经获得加密字段的原始字节，且所研究构建符合
[encryption-scheme.zh-CN.md](./encryption-scheme.zh-CN.md) 中描述的布局。

## 前置条件

- `EncFloat`（或 `EncInt`）字段的 5 个原始字节，或 `EncBool` 字段的 2 个原
  始字节。字节序为小端。
- 128 项密钥表。该表可由 `new Random(0)` 复现，详见
  [key-table.zh-CN.md](./key-table.zh-CN.md) 或
  [`data/int-xor-key-table.json`](../data/int-xor-key-table.json)。
- 与下列任一参考实现匹配的运行时：
  - Python 3.8 或更高版本，或
  - .NET 6.0 或更高版本，或
  - C++17 编译器。

## 第一步：确认字节布局

`EncFloat` 与 `EncInt` 的布局：

```
偏移   0   1   2   3   4
       +---+---+---+---+---+
       | m_RawValue (LE)   | m_KeyIndex |
       +---+---+---+---+---+
```

`EncBool` 的布局：

```
偏移   0   1
       +---+---+
       | m_RawValue | m_EncKey |
       +---+---+
```

无论是用调试器、外部工具，还是用 in-process hook 拉取内存，都必须从
`EncFloat` 实例的起始位置开始读取。如果错位一个字节，由于 XOR 是对称运算，
表面上看似解密成功，实则得到的是垃圾数据。

## 第二步：解密字段

### Python

```python
from reference_impl.python.encfloat_decrypt import (
    decrypt_enc_float,
    decrypt_enc_int,
    decrypt_enc_bool,
)

raw = bytes.fromhex("5d 4b 5f 1a 05".replace(" ", ""))  # 5 字节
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

## 第三步：验证结果

`EncFloat` 的合理性检查：

- 典型血量值是一个不大的正 `float`，例如 `100.0`、`33.3`、`12.5`。如果解码
  器返回 `NaN` 或 `1.4e-45`，几乎可以确认输入字节错位。
- 由于零值短路，`EncFloat.Zero` 无论密钥表状态如何都会解码为 `0.0`。捕获
  到全零字节的字段没有信息量；至少在该值被写入一次之后再捕获。

`EncInt` 的合理性检查：

- 解码器返回 `i32` 明文。对于可见的 UI 计数（弹药、货币等），预期值应在合理
  量级范围内。
- 明文的最高位可能为 1，不要做无符号扩展。如果该字段在逻辑上是有符号的，请
  使用有符号比较。

`EncBool` 的合理性检查：

- 正确捕获的 `EncBool` 仅会解码为 `true` 或 `false`。如果原始字节 XOR 之后
  既不等于 `0x80` 也不等于 `0x40`，则输入已损坏。

## 工作示例：对已知明文做加解密往返

下列 Python 会话生成一对 `(m_RawValue, m_KeyIndex)` 对 `100.0f` 进行加密，
然后解密回来并验证：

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
print("加密后的原始字节:", raw_bytes.hex())

plain_out = decrypt_enc_float(raw_bytes)
print("解码后的明文:", plain_out)
assert plain_out == plain_in
```

预期输出：

```
加密后的原始字节: 5d4b5f1a05
解码后的明文: 100.0
```

## 工作示例：批量解码 EncFloat 数组

实战取证中常常遇到 N 个 `EncFloat` 实例的连续内存块，例如保存血量、最大血
量、护盾等的 `BattleProperties` 结构。该块恰好是 `5 * N` 字节。逐一解码：

```python
import struct
from reference_impl.python.encfloat_decrypt import decrypt_enc_float

def decrypt_array(blob: bytes, count: int) -> list[float]:
    if len(blob) < 5 * count:
        raise ValueError("blob 字节数不足")
    return [decrypt_enc_float(blob[i*5:(i+1)*5]) for i in range(count)]
```

对于 `EncBool[N]`，把 `5` 改成 `2` 并调用 `decrypt_enc_bool`。

## 所研究构建中的加密结构家族

下列结构家族共享上述布局，可由同一组解码器解码：

| 结构        | 元素大小 | 明文类型 | 说明                             |
| ----------- | -------- | -------- | -------------------------------- |
| `EncFloat`  | 5 字节   | `float`  | `(0, 0)` 上有零值短路。          |
| `EncInt`    | 5 字节   | `int32`  | 无短路。                          |
| `EncShort`  | 5 字节   | `int16`  | 同一密钥表；高位被遮蔽。          |
| `EncLong`   | 9 字节   | `int64`  | 使用两个 key index。              |
| `EncULong`  | 9 字节   | `uint64` | 与 `EncLong` 相同。              |
| `EncBool`   | 2 字节   | `bool`   | 独立滚动密钥。                    |
| `EncByte`   | 2 字节   | `byte`   | 改用 `s_ByteXorKey` 表。         |

Python、C# 与 C++ 的参考实现覆盖 `EncFloat`、`EncInt`、`EncBool` 三种最常
用结构。其余结构的解码方法在
[加密机制参考](./encryption-scheme.zh-CN.md)中有描述以保持完整。

## 常见误区

### 字节序错误

在 x86 与 x64 IL2CPP 目标上，结构以小端形式存储。请确保字节解析器以小端顺
序拼装 4 字节 `m_RawValue`。

### 密钥表版本错误

若研究覆盖了同一游戏的多个版本，本研究所观察到的 PRNG 种子仅 `0` 这一种。
未来构建可能更换种子，使已发布的候选表失效。届时解码器仍然正确，需要重新生
成密钥表。

### 在初始化前读取

在 `KeyFactory.InitIntXorKey()` 运行之前访问内存中的字段，会观测到
`m_KeyIndex == 0` 且偏移 `0x0C` 上的数组指针为 `null`。解码器应当观察到
`EncFloat` 上的零值短路，并对任意字段返回 0；若 in-process 布局有所不同，
读取代码必须显式处理 null 数组。

### 把 `EncBool` 误当成 `EncFloat` 的低字节

`EncFloat` 是 5 字节。其第一个字节是 `m_RawValue` 的低字节，不是
`EncBool`。请勿将一个 5 字节字段误解析为 `(EncBool, EncFloat-1)`。

## 参见

- [encryption-scheme.zh-CN.md](./encryption-scheme.zh-CN.md)：算法。
- [key-table.zh-CN.md](./key-table.zh-CN.md)：完整密钥表。
- [symbols-reference.zh-CN.md](./symbols-reference.zh-CN.md)：RVA。
