# 加密机制参考

本文档是本仓库所研究加密方案的规范级参考。文档逐项给出每种加密结构的字节布
局、加解密操作的精确算法，以及共享密钥状态的生命周期。

参考资料以一份 32 位 IL2CPP 二进制（`GameAssembly.dll`，x86，镜像基址
`0x10000000`）的反汇编为依据。下文引用的所有偏移均针对该研究版本，完整列表
见 [symbols-reference.zh-CN.md](./symbols-reference.zh-CN.md)。

## 记号约定

反汇编中始终使用 32 位小端整数。本文档采用以下记号约定：

- `u8`、`u16`、`u32`、`i32` 表示对应位宽的无符号或有符号整数。
- `IntBitsOf(f)` 表示将 `float` 按 IEEE 754 位模式重解释为 `u32`。其逆运算
  为 `FloatFromBits(b)`。
- 除非显式指定类型，所有 XOR 操作均为对 `u32` 的按位异或。
- `Random(0)` 表示以种子 `0` 构造的 .NET BCL `System.Random` 实例。.NET BCL
  `Random` 算法是 Knuth 减法型 PRNG，详见 .NET 参考源代码。IL2CPP 所采用的
  Mono BCL 实现，对相同种子产生相同输出。

## EncFloat

`EncFloat` 是表示一个被混淆 `float` 的 5 字节值类型。

### 内存布局

| 偏移 | 大小 | 类型 | 字段          |
| ---- | ---- | ---- | ------------ |
| 0x00 | 4    | u32  | `m_RawValue` |
| 0x04 | 1    | u8   | `m_KeyIndex` |

该结构无其他字段，大小恰为 5 字节，无填充。

### 加密

```
EncFloat.Enc(this, value: float):
    KeyFactory.EnsureInitialized()
    this.m_KeyIndex = (this.m_KeyIndex + 1) mod KeyFactory.MaxKeyIndex
    this.m_RawValue = KeyFactory.s_IntXorKey[this.m_KeyIndex]
                      XOR IntBitsOf(value)
```

`KeyFactory.MaxKeyIndex` 为 `0x80`（十进制 128）。先递增再取模的顺序意味着
反复调用 `Enc` 会让 key index 走过 `1, 2, ..., 127, 0, 1, ...`。索引 `0` 是
哨兵值，详见 [KeyFactory 密钥表](#keyfactory-密钥表)。

### 解密

```
EncFloat.Dec(this) -> float:
    if this.m_RawValue == 0 and this.m_KeyIndex == 0:
        return 0.0
    plain = KeyFactory.s_IntXorKey[this.m_KeyIndex] XOR this.m_RawValue
    return FloatFromBits(plain)
```

零值短路是必要的：刚刚分配的 `EncFloat` 两个字段都是 `0`，必须在密钥表尚未
被填充时也能正确返回 `0.0`。如果没有这一保护，解码器会去访问尚未完成初始化
的密钥表，结果将是未定义行为。

## EncInt

`EncInt` 与 `EncFloat` 在结构上完全相同，唯一区别在于明文按 `i32` 解释，而
不再做 IEEE 754 重解释。

### 内存布局

| 偏移 | 大小 | 类型 | 字段          |
| ---- | ---- | ---- | ------------ |
| 0x00 | 4    | i32  | `m_RawValue` |
| 0x04 | 1    | u8   | `m_KeyIndex` |

### 加密

```
EncInt.Enc(this, value: i32):
    KeyFactory.EnsureInitialized()
    this.m_KeyIndex = (this.m_KeyIndex + 1) mod KeyFactory.MaxKeyIndex
    this.m_RawValue = KeyFactory.s_IntXorKey[this.m_KeyIndex] XOR value
```

### 解密

```
EncInt.Dec(this) -> i32:
    return KeyFactory.s_IntXorKey[this.m_KeyIndex] XOR this.m_RawValue
```

`EncInt` 没有零值短路。如果在 `KeyFactory.s_IntXorKey` 完成初始化前读取一
个新建的 `EncInt`，解码器会访问刚分配的零数组并返回 `0`，这正好是
`EncInt.Zero` 期望的默认值。

## EncShort、EncLong、EncULong

这些类型同样使用 `KeyFactory.s_IntXorKey`，但增加了拼接或截断处理。本研究
未捕获其完整内存布局；如果某构建中确实使用了这些类型，应直接查阅其反汇编。
它们共有的属性是：均以 `KeyFactory.MaxKeyIndex` 索引、均查询 `s_IntXorKey`
表，解密遵循与 `EncInt` 相同的"密钥 XOR 密文"模式。

## EncBool

`EncBool` 是与 `KeyFactory` 完全独立的 2 字节值类型，使用自有的 1 字节滚动
密钥。

### 内存布局

| 偏移 | 大小 | 类型 | 字段          |
| ---- | ---- | ---- | ------------ |
| 0x00 | 1    | u8   | `m_RawValue` |
| 0x01 | 1    | u8   | `m_EncKey`   |

### 加密

```
EncBool.Enc(this, value: bool):
    this.m_EncKey  = (this.m_EncKey + 1) mod 255
    plaintext_byte = 0x80 if value else 0x40
    this.m_RawValue = this.m_EncKey XOR plaintext_byte
```

### 解密

```
EncBool.Dec(this) -> bool:
    return (this.m_RawValue XOR this.m_EncKey) == 0x80
```

`0x80` 与 `0x40` 的二选一保证了解码字节的可定义性：若第三方篡改
`m_RawValue`，使 XOR 结果既不等于 `0x80` 也不等于 `0x40`，将被静默地按
`false` 处理。

## KeyFactory 密钥表

`KeyFactory` 是持有共享密钥状态的静态类。其在 IL2CPP 类元数据中的布局：

| 偏移 | 大小 | 类型           | 字段             |
| ---- | ---- | -------------- | ---------------- |
| 0x00 | 1    | u8             | `MaxKeyIndex`    |
| 0x04 | 4    | object pointer | `s_Random`       |
| 0x08 | 4    | array pointer  | `s_ByteXorKey`   |
| 0x0C | 4    | array pointer  | `s_IntXorKey`    |

`s_ByteXorKey` 是 `byte[200]`，`s_IntXorKey` 是 `int[128]`。两者均为懒分
配；初始化前读取均观测到 `null`。

### 静态构造函数

```
KeyFactory..cctor():
    KeyFactory.MaxKeyIndex   = 0x80
    KeyFactory.s_Random      = new System.Random(0)
    KeyFactory.s_ByteXorKey  = new byte[200]    # 全零
    KeyFactory.s_IntXorKey   = new int[128]
    KeyFactory.s_IntXorKey[0] = 0x7FFFFFFF       # 哨兵值
```

索引 `0` 被设为 `int.MaxValue` 作为哨兵：任何字段在首次构造之后若
`m_KeyIndex` 仍为 `0`，由于加密操作每次调用前都会先递增 index 到 `1`，所以
原始字段实际不会用到 index `0` 的密钥。哨兵的作用是保证刚分配的全零
`EncFloat` 解码后正好为 `0.0f`。

### 懒初始化

`KeyFactory.InitIntXorKey()` 仅会被调用一次，用于填充索引 `1` 至 `127`：

```
KeyFactory.InitIntXorKey():
    if KeyFactory.s_IntXorKeyInitialized:
        return
    rng = KeyFactory.s_Random   # cctor 中创建的同一实例
    for i in 1..127:
        KeyFactory.s_IntXorKey[i] = rng.Next()
    KeyFactory.s_IntXorKeyInitialized = true
```

无参版的 `Random.Next()` 返回非负 `i32`，取值范围
`[0, 0x7FFFFFFF)`。.NET BCL 实现是确定性且可复现的，完整密钥表见
[key-table.zh-CN.md](./key-table.zh-CN.md)。

`KeyFactory.InitByteXorKey()` 是 `s_ByteXorKey` 的对应初始化器，调用同一
`s_Random` 实例的 `Random.NextBytes(byte[])`，并发生在 `InitIntXorKey()`
之后。两个初始化器消耗的是同一个 PRNG 状态，因此其执行顺序会影响 byte 表的
结果，但不影响 int 表。

## 对象引用布局

反汇编中通过 IL2CPP 类元数据访问结构字段。涉及两次间接：

```
g_KeyFactory_class -> static_fields_data (Il2CppClass 中偏移 0x5C)
                   -> [+0x00] MaxKeyIndex
                   -> [+0x04] s_Random
                   -> [+0x08] s_ByteXorKey   (byte[] 对象指针)
                   -> [+0x0C] s_IntXorKey    (int[]  对象指针)
```

对于 IL2CPP 托管数组，数据布局为：

```
array_object:
  +0x00  Il2CppArray 头部 (vtable, klass, monitor, bounds)
  +0x0C  u32  length
  +0x10  T    elements[length]
```

因此索引 `i` 处的 int 位于 `s_IntXorKey + 0x10 + i*4`。

## 反汇编片段

下列反汇编片段对应上文给出的算法，仅供验证之用，地址绑定到本研究捕获的具体
构建。

### EncFloat.Enc，RVA 0x04D11EB0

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
xor     eax, [ebp+0Ch]            ; 与输入参数做 XOR
mov     [esi], eax                ; 写回 m_RawValue
pop     esi
pop     ebx
pop     ebp
retn
```

### EncFloat.Dec，RVA 0x04D12350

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
xor     eax, edi                     ; 与 m_RawValue 做 XOR
; 在 FPU 栈上转回 float
```

`loc_zero_short_circuit` 块是新建零值 `EncFloat` 的特殊路径，避免对可能仍为
`null` 的 `s_IntXorKey` 进行解引用。

### EncBool.Enc，RVA 0x04D11750

```
mov     esi, [ebp+8]              ; this
movzx   eax, byte ptr [esi+1]     ; m_EncKey
inc     eax
mov     ecx, eax
xor     edx, edx
mov     eax, ecx
mov     ecx, 0xFF                  ; 模数 255
div     ecx                        ; edx = (m_EncKey + 1) mod 255
mov     al, dl
mov     [esi+1], al                ; 新 m_EncKey
movzx   eax, al
test    byte ptr [ebp+0Ch], 1     ; bool 参数
jz      short loc_false
xor     eax, 0x80
jmp     short loc_store
loc_false:
xor     eax, 0x40
loc_store:
mov     [esi], al                 ; m_RawValue
```

### EncBool.Dec，RVA 0x04D11A30

```
mov     eax, [ecx]                 ; ecx = this; eax = 打包的 u16
movzx   edx, ah                    ; m_EncKey
xor     al, dl
cmp     al, 0x80
sete    al
movzx   eax, al                    ; bool 结果
```

## 实现说明

[`reference-impl/`](../reference-impl/) 中的解码器实现严格按照上述算法逐字
节实现，所有实现一致地满足：

- `EncFloat` 与 `EncInt` 为 5 字节布局，`EncBool` 为 2 字节布局。
- 解密为"`s_IntXorKey[m_KeyIndex]` XOR 密文"。
- 密钥表索引 `0` 处放置 `0x7FFFFFFF` 哨兵值。
- 调用 `Random.Next()` 共 127 次以生成索引 `1` 至 `127`。
- 全零 `EncFloat`（`(0, 0)`）的解码短路。
- `EncBool` 的解密为"`m_RawValue` XOR `m_EncKey`，结果与 `0x80` 比较"。

任何与上述属性不一致的解码器都是 bug。

## 参见

- [decryption-guide.zh-CN.md](./decryption-guide.zh-CN.md)：端到端示例。
- [key-table.zh-CN.md](./key-table.zh-CN.md)：完整 128 项密钥表。
- [symbols-reference.zh-CN.md](./symbols-reference.zh-CN.md)：RVA 与偏移参
  考表。
