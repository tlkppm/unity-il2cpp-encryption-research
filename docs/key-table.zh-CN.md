# 密钥表恢复

本文档说明如何复现 `KeyFactory` 由 `new System.Random(0)` 填充得到的 128 项
密钥表。该密钥表被所研究构建中的所有 `EncFloat`、`EncInt`、`EncShort`、
`EncLong` 与 `EncULong` 字段共享。

## 算法

`KeyFactory` 分两阶段初始化密钥表：

1. 静态构造函数将 `s_IntXorKey[0]` 设为哨兵值 `0x7FFFFFFF`。
2. 懒初始化方法 `InitIntXorKey()` 在同一 `Random(0)` 实例上调用
   `Random.Next()` 共 127 次，将结果写入索引 `1` 至 `127`。

伪代码：

```
seed = 0
rng = new System.Random(seed)
keys = new int[128]
keys[0] = 0x7FFFFFFF
for i = 1 to 127:
    keys[i] = rng.Next()
```

无参版的 `Random.Next()` 返回非负 `int32`，取值范围
`[0, 0x7FFFFFFF)`。.NET BCL 的实现是 Knuth 减法型 PRNG，状态大小固定，对任
意给定种子均为确定性输出。Mono 与 CoreCLR 使用相同算法，输出一致。

## 一行复现

完整密钥表可在任意 .NET 主机用一行命令重建。在 Windows 上将下列命令贴入
PowerShell：

```powershell
$r = [Random]::new(0); 0..127 | ForEach-Object { if ($_ -eq 0) { '0x7FFFFFFF' } else { '0x{0:X8}' -f $r.Next() } }
```

该脚本在索引 `0` 上不调用 `Next()`，而是直接输出哨兵值，保留了与运行时一致
的 `Random.Next()` 调用顺序。

## 128 项候选密钥

完整密钥表见英文版 [`key-table.md`](./key-table.md)，亦保存在
[`data/int-xor-key-table.json`](../data/int-xor-key-table.json)。本节选列前
16 项以便速查，完整表格不在此重复列出。

| 索引 | 十六进制     | 十进制      |
| ---: | ------------ | ----------: |
|    0 | `0x7FFFFFFF` |  2147483647 |
|    1 | `0x5CF58A1A` |  1559595546 |
|    2 | `0x689E1E0C` |  1755192844 |
|    3 | `0x624E9146` |  1649316166 |
|    4 | `0x4771D36F` |  1198642031 |
|    5 | `0x1A5F4B5D` |   442452829 |
|    6 | `0x47898975` |  1200195957 |
|    7 | `0x73F8B1E4` |  1945678308 |
|    8 | `0x389948D8` |   949569752 |
|    9 | `0x7D2059AD` |  2099272109 |
|   10 | `0x2308BF67` |   587775847 |
|   11 | `0x255D2F65` |   626863973 |
|   12 | `0x3BD0F7D5` |  1003550677 |
|   13 | `0x50FAF8F5` |  1358625013 |
|   14 | `0x3C18F719` |  1008269081 |
|   15 | `0x7DB721DB` |  2109153755 |

完整 128 项见 [`key-table.md`](./key-table.md) 与 JSON 数据。

## 验证

如需确认候选表与运行时一致，从一个正在运行的进程中导出
`KeyFactory.s_IntXorKey` 并对照。标准定位路径：

```
GameAssembly.dll + 0x05DAF37C            ; 指向 Il2CppClass*
[+0]                                       ; Il2CppClass* g_KeyFactory_class
[+0x5C]                                    ; static_fields_data
[+0x0C]                                    ; s_IntXorKey 对象指针
[+0x0C]                                    ; 托管数组长度（应为 128）
[+0x10]                                    ; 托管数组数据
```

如果索引 `1` 至 `127` 处的值与上述表一致，则候选表正确。

如果运行时值不同，则该构建要么更换了种子，要么替换了 PRNG。届时只需用观察
到的种子重新跑 PowerShell 或 Python 脚本生成新表，再次验证即可。

## 工具

下列辅助工具可复现或导出密钥表：

- [`tools/generate-key-table.ps1`](../tools/generate-key-table.ps1)
  PowerShell 版本。
- [`tools/generate-key-table.py`](../tools/generate-key-table.py)
  Python 版本（内置移植版 .NET `Random` 算法）。
- [`data/int-xor-key-table.json`](../data/int-xor-key-table.json)
  以 JSON 序列化的 128 项密钥。

## 关于 .NET Random 算法的注记

.NET BCL 的 `System.Random` 在公开参考源代码中有完整文档。与本研究相关的关
键事实：

- 算法是 Knuth 的减法型 PRNG，使用 56 项的 `SeedArray` 与两个游标 `inext`
  与 `inextp`。
- 接受单个 `int` 种子的构造函数会先归一化种子，再初始化整个 `SeedArray`。
  种子 `0` 是已定义的良好起始状态。
- `Next()` 返回 `InternalSample()`，输出严格小于 `int.MaxValue` 的非负
  `int32`。
- Mono BCL 实现是 Microsoft 代码的逐行移植，在数值行为上完全一致。CoreCLR
  默认使用相同算法。

如果某构建未来切换到 `System.Random.Shared`，或使用 .NET 6 引入的
`xoshiro256**` 算法（针对无参构造函数），那么必须用该构建实际链接的算法重
新生成密钥表。
