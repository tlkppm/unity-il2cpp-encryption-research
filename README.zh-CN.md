# Unity IL2CPP 加密研究

针对部分 Unity IL2CPP 游戏所采用的 5 字节对称 XOR 加密方案的逆向分析。该方
案用于在运行时混淆数值字段，对抗外部内存扫描工具。本仓库完整记录算法、还原
密钥表的方法，并提供多语言的参考解码器实现。

[English version](./README.md)

---

## 目录

- [背景](#背景)
- [研究范围与免责声明](#研究范围与免责声明)
- [快速上手](#快速上手)
- [文档](#文档)
- [参考实现](#参考实现)
- [仓库结构](#仓库结构)
- [引用](#引用)
- [许可证](#许可证)

---

## 背景

经 IL2CPP 编译发布的 Unity 游戏通常会用一种轻量级的内存级别密文保护敏感运
行时数值（角色血量、弹药、货币、坐标等），以阻止类似 Cheat Engine 的明文搜
索。一种常见设计称为 `EncFloat` / `EncInt` / `EncBool` 结构家族：每个加密字
段保存的是密文加上一个单字节索引，索引用于在全局密钥池中选择一项密钥。

本研究项目记录了在某款 Unity IL2CPP 游戏中观察到的此类方案。其可观测属性如
下：

- 一个名为 `KeyFactory` 的类（位于混淆命名空间 `EncryptionModule.LMNA`）持
  有一个 `byte[200]` 与一个 `int[128]`，二者均通过 `new System.Random(0)`
  懒初始化。
- 该 `int[128]` 表被进程内全部 `EncFloat`、`EncInt`、`EncShort`、`EncLong`
  与 `EncULong` 字段共享。索引 0 是静态构造函数中写入的哨兵值；索引 1 至
  127 由 `Random.Next()` 连续调用 127 次产生。
- `EncBool` 是独立设计，使用 1 字节滚动密钥，不依赖 `KeyFactory`。

由于 `Random` 的种子固定为 `0` 且 .NET BCL 的 `Random` 算法是确定性且公开规
范的，整张 128 项密钥表可由一行 .NET 表达式离线复现。一旦密钥表已知，进程
内任意 `EncFloat` / `EncInt` 字段都可以通过一次 XOR 解密。

完整研究在 `docs/` 目录中，并附带 Python、C# 和 C++ 的参考解码器实现。

## 研究范围与免责声明

本仓库是研究产物。其存在目的是记录一种在大量 Unity IL2CPP 游戏中被广泛复用
的加密模式，以支持对内存级反篡改方案的学术研究，并为安全研究者、模组作者与
工具开发者提供可复现的解码方法。

本仓库不会：

- 包含或分发任何被修改的游戏二进制、资源，或受版权保护的游戏内容。
- 提供可直接运行的作弊器、注入器、内核驱动，或任何主要目的为绕过在线服务反
  作弊系统的工具。
- 推荐、鼓励或协助任何违反某款具体游戏服务条款的行为。

此处描述的方案被许多独立 Unity 游戏复用，包括单机游戏与多人游戏。读者有责
任确保自身对本材料的使用方式符合相应的最终用户许可协议、当地法律以及平台服
务条款。作者不对任何误用承担责任。

## 快速上手

完整密钥表可以通过 `new System.Random(0)` 离线复现。无需写代码，可在
Windows 上通过下列 PowerShell 一行命令直接获得 128 个候选密钥：

```powershell
$r = [Random]::new(0)
$keys = ,0x7FFFFFFF
for ($i = 1; $i -lt 128; $i++) { $keys += $r.Next() }
$keys | ForEach-Object { '0x{0:X8}' -f $_ }
```

要对一段从内存抓取的 5 字节 `EncFloat` 字段进行解密：

```python
import struct

S_INT_XOR_KEY = [0x7FFFFFFF, 0x5CF58A1A, 0x689E1E0C, ...]  # 共 128 项

def decrypt_enc_float(raw_5_bytes: bytes) -> float:
    raw_value = int.from_bytes(raw_5_bytes[:4], "little")
    key_index = raw_5_bytes[4]
    if raw_value == 0 and key_index == 0:
        return 0.0
    plain = S_INT_XOR_KEY[key_index] ^ raw_value
    return struct.unpack("<f", plain.to_bytes(4, "little"))[0]
```

完整可运行的解码器位于 [`reference-impl/`](./reference-impl/)。完整密钥表的
JSON 文件位于
[`data/int-xor-key-table.json`](./data/int-xor-key-table.json)。

## 文档

| 主题 | English | 简体中文 |
| ---- | ------- | ------- |
| 加密机制参考 | [encryption-scheme.md](./docs/encryption-scheme.md) | [encryption-scheme.zh-CN.md](./docs/encryption-scheme.zh-CN.md) |
| 解密方法指南 | [decryption-guide.md](./docs/decryption-guide.md) | [decryption-guide.zh-CN.md](./docs/decryption-guide.zh-CN.md) |
| 密钥表恢复 | [key-table.md](./docs/key-table.md) | [key-table.zh-CN.md](./docs/key-table.zh-CN.md) |
| 符号与 RVA 参考 | [symbols-reference.md](./docs/symbols-reference.md) | [symbols-reference.zh-CN.md](./docs/symbols-reference.zh-CN.md) |

`encryption-scheme` 文档为规范级参考。它以伪代码和反汇编片段形式给出
`EncFloat`、`EncInt`、`EncBool` 的精确算法以及 `KeyFactory` 静态状态的生命
周期。

## 参考实现

提供三种语言的参考解码器。它们刻意保持小巧、易审计、无外部依赖。

| 语言 | 路径 | 状态 |
| ---- | ---- | ---- |
| Python 3 | [`reference-impl/python/encfloat_decrypt.py`](./reference-impl/python/encfloat_decrypt.py) | 完成 |
| C# (.NET 6+) | [`reference-impl/csharp/EncFloatDecoder.cs`](./reference-impl/csharp/EncFloatDecoder.cs) | 完成 |
| C++17 (header-only) | [`reference-impl/cpp/enc_decrypt.hpp`](./reference-impl/cpp/enc_decrypt.hpp) | 完成 |

每个解码器都暴露 `decrypt_enc_float`、`decrypt_enc_int` 与
`decrypt_enc_bool` 函数，并与加密机制参考文档中描述的字节布局保持一致。

## 仓库结构

```
unity-il2cpp-encryption-research/
  README.md                   英文版（本文件指向的另一面）。
  README.zh-CN.md             简体中文版（本文件）。
  LICENSE                     MIT 许可证。
  docs/
    encryption-scheme.md      算法参考。
    decryption-guide.md       如何对捕获到的字段进行解码。
    key-table.md              如何复现 128 项密钥表。
    symbols-reference.md      所研究构建的 RVA / 偏移表。
    *.zh-CN.md                以上各文档的中文译版。
  reference-impl/
    python/                   Python 3 解码器。
    csharp/                   C# 解码器。
    cpp/                      头文件式 C++17 解码器。
  tools/
    generate-key-table.ps1    PowerShell 密钥表生成脚本。
    generate-key-table.py     Python 密钥表生成脚本。
  data/
    int-xor-key-table.json    JSON 格式的 128 项候选密钥。
```

## 引用

若本研究为某篇学术论文、安全公告或其他公开作品所参考，请按下列格式注明出
处：

```
unity-il2cpp-encryption-research, 2026.
GitHub 仓库, https://github.com/tlkppm/unity-il2cpp-encryption-research
```

## 许可证

依据 MIT 许可证发布。完整文本见 [LICENSE](./LICENSE)。
