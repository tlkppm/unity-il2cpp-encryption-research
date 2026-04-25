# 符号与 RVA 参考

本文档汇总本研究所分析的 IL2CPP 构建中观察到的符号、相对虚拟地址（RVA）、
字段偏移与类继承关系。所有 RVA 相对于 `GameAssembly.dll` 的镜像基址；本研
究的 32 位构建中该基址为 `0x10000000`。

本参考的目的是让其他研究者能够在相关构建中定位相同代码路径，或在版本更新后
更新该表。

## 约定

- 所有 RVA 均假设 `GameAssembly.dll` 加载于其首选基址 `0x10000000`。如需计
  算进程内存中的绝对地址，将该 RVA 加上观察到的 `GameAssembly.dll` 模块基
  址即可。
- 字段偏移位于对象头部之内，不是相对于 IL2CPP 类元数据的偏移。
- IL2CPP 类元数据通过保存在 `GameAssembly.dll` 中的静态全局指针访问。读取
  静态字段的路径为：
  `g_<Class>_class -> [+0x5C] static_fields_data -> [+类内偏移]`。

## EncryptionModule.LMNA 命名空间

加密代码位于混淆命名空间 `EncryptionModule.LMNA`。本节中的类名是基于观察行
为后的去混淆命名。

### KeyFactory

| 符号                                | RVA           | 说明                                              |
| ----------------------------------- | ------------- | ------------------------------------------------- |
| `g_KeyFactory_class`                | `0x05DAF37C`  | `Il2CppClass*` 全局指针。                          |
| `KeyFactory..cctor`                 | `0x04D19520`  | 静态构造函数。                                     |
| `KeyFactory.InitIntXorKey`          | `0x04D19390`  | 懒初始化 `int[128]`。                              |
| `KeyFactory.InitByteXorKey`         | `0x04D19280`  | 懒初始化 `byte[200]`。                             |
| `KeyFactory.GetIntKey`              | `0x04D18FA0`  | `int GetIntKey(byte index)`。                      |
| `KeyFactory.GetShortKey`            | `0x04D19140`  | `short GetShortKey(byte index)`。                  |
| `KeyFactory.GetLongKey`             | `0x04D19030`  | `long GetLongKey(byte index)`。                    |
| `KeyFactory.GetULongKey`            | `0x04D191E0`  | `ulong GetULongKey(byte index)`。                  |
| `KeyFactory.GetByteKey`             | `0x04D18F10`  | `byte GetByteKey(byte index)`。                    |
| `KeyFactory.GetRandomIndex`         | `0x04D190D0`  | 返回 `s_Random.Next(0, MaxKeyIndex)`。             |

`KeyFactory` 静态字段布局（相对于 `static_fields_data`）：

| 偏移 | 大小 | 类型            | 字段             |
| ---- | ---- | --------------- | ---------------- |
| 0x00 | 1    | `byte`          | `MaxKeyIndex`    |
| 0x04 | 4    | `Random*`       | `s_Random`       |
| 0x08 | 4    | `byte[]*`       | `s_ByteXorKey`   |
| 0x0C | 4    | `int[]*`        | `s_IntXorKey`    |

### EncFloat

| 符号                | RVA           | 说明                          |
| ------------------- | ------------- | ----------------------------- |
| `g_EncFloat_class`  | `0x05DBDFFC`  | `Il2CppClass*` 全局。         |
| `EncFloat..cctor`   | `0x04D12220`  | 初始化 `Zero` 与 `One`。      |
| `EncFloat..ctor`    | `0x04D122B0`  | `EncFloat(float)`。           |
| `EncFloat.Enc`      | `0x04D11EB0`  | 加密。                        |
| `EncFloat.Dec`      | `0x04D12350`  | 解密。                        |

`EncFloat` 实例布局（共 5 字节）：

| 偏移 | 大小 | 类型  | 字段          |
| ---- | ---- | ----- | ------------ |
| 0x00 | 4    | `u32` | `m_RawValue` |
| 0x04 | 1    | `u8`  | `m_KeyIndex` |

### EncInt

| 符号             | RVA           | 说明                |
| ---------------- | ------------- | ------------------- |
| `EncInt..cctor`  | `0x04D14760`  | 初始化静态字段。    |
| `EncInt..ctor`   | `0x04D147E0`  | `EncInt(int)`。     |
| `EncInt.Enc`     | `0x04D14470`  | 加密。              |
| `EncInt.Dec`     | `0x04D14870`  | 解密。              |

`EncInt` 的实例布局与 `EncFloat` 逐字节一致；唯一区别是明文类型不同（`int`
对 `float`）。

### EncBool

| 符号           | RVA           | 说明           |
| -------------- | ------------- | -------------- |
| `EncBool.Enc`  | `0x04D11750`  | 加密。         |
| `EncBool.Dec`  | `0x04D11A30`  | 解密。         |

`EncBool` 实例布局（共 2 字节）：

| 偏移 | 大小 | 类型 | 字段          |
| ---- | ---- | ---- | ------------ |
| 0x00 | 1    | `u8` | `m_RawValue` |
| 0x01 | 1    | `u8` | `m_EncKey`   |

## IL2CPP 运行时结构

| 符号                  | RVA           | 说明                                 |
| --------------------- | ------------- | ------------------------------------ |
| `g_Random_class`      | `0x05DD6BC4`  | `System.Random` `Il2CppClass*`。     |
| `g_IntArray_class`    | `0x05DD22BC`  | `int[]` `Il2CppClass*`。             |
| `g_ByteArray_class`   | `0x05DBFE50`  | `byte[]` `Il2CppClass*`。            |

`Il2CppClass*` 部分布局：

| 偏移 | 大小 | 类型           | 字段                  |
| ---- | ---- | -------------- | --------------------- |
| 0x5C | 4    | `void*`        | `static_fields_data`  |
| 0x74 | 4    | `u32`          | `instance_size`       |
| 0xBB | 1    | `u8` (位域)     | 初始化标志             |

`Il2CppArray` 布局：

| 偏移 | 大小 | 类型  | 字段                   |
| ---- | ---- | ----- | ---------------------- |
| 0x00 | ...  |       | 数组头部                |
| 0x0C | 4    | `u32` | `length`               |
| 0x10 | ...  | `T[]` | `data`（length 项）     |

## 属性与状态枚举

下列枚举位于 `CommonLib` 程序集中，未被混淆。其取值在此列出仅供参考；权威
来源是游戏自身的 `dump.cs`。

### PropertyId（节选）

| 取值  | 名称                  |
| ----: | --------------------- |
|    12 | `MaxSpeedFactor`      |
|    19 | `EnhancedDamage`      |
|    23 | `BloodSucking`        |
|    26 | `Shield`              |
|    31 | `UndamagableMaxLife`  |
| 10011 | `SkillCD`             |

### PropertyStatus（节选）

| 取值 | 名称                  |
| ---: | --------------------- |
|    7 | `Invincible`          |
|  202 | `ThroughLayer`        |
|  203 | `FogViewThrowWall`    |
|  205 | `BulletAdsorb`        |
|  206 | `IsBodyInvisible`     |
|  220 | `CanNotBeKnockedDown` |
|  300 | `GetOtherFogView`     |

### RoleType

| 取值 | 名称             |
| ---: | ---------------- |
|    0 | `Police`         |
|    1 | `Thief`          |
|    2 | `Boss`           |
|    3 | `Judge`          |
|    4 | `PoliceOrThief`  |
|   99 | `None`           |

### PropertyDataAddType

| 取值 | 名称           |
| ---: | -------------- |
|    0 | `Default`      |
|    1 | `Base`         |
|    2 | `Multiply`     |
|    3 | `FixedAdd`     |
|    4 | `GlobalFactor` |

## 类继承关系（节选）

所研究构建中存在以下 `LivingEntity` 派生关系。仅列出与本研究相关的叶子类
型。

```
iJPJrWXdqDn... (根类型，~0x1C 字节)
    LivingEntity (抽象类；被 36+ 个派生类型复用)
        PlayerController (抽象)
        MonsterController
        AIController
        DamagableTarget
        ...
```

即便其他类型的名称被混淆，`LivingEntity` 仍暴露稳定的字段表面：

| 偏移   | 大小 | 类型                     | 字段                             |
| -----: | ---: | ------------------------ | -------------------------------- |
|  0x1C  |    4 | `PhotonView*`            | `m_PhotonView`                   |
|  0x20  |    4 | `Animator*`              | `m_Animator`                     |
|  0x24  |    4 | `UnityAction*`           | `OnDamageApplied`                |
|  ...   |  ... | ...                      | ...                              |
|  0x5C  |    4 | `ProjectileLauncher*`    | `m_ProjectileLauncher`           |
|  0x60  |    4 | `int[]*`                 | `Cards`                          |
|  0x64  |    4 | `int[]*`                 | `CardLevels`                     |
|  0x68  |    4 | `int[]*`                 | `CardSkins`                      |
|  0x6C  |    4 | `int[]*`                 | `CardStyles`                     |
|  0x70  |    4 | `int[]*`                 | `LockCardConfig`                 |
|  0x74  |    4 | `string*`                | `UserId`                         |
|  0x78  |    4 | `string*`                | `RoleId`                         |
|  0x7C  |    4 | `int`                    | `CharacterID`                    |

## PlayerController 布局（部分偏移）

| 偏移   | 大小 | 类型                     | 字段                       |
| -----: | ---: | ------------------------ | -------------------------- |
| 静态   |    4 | `PlayerController*`      | `Inst`（静态偏移 `0x2C`）   |
|  0x98  |    4 | `MovementProperties*`    | `m_MovementProperties`     |
|  0xA0  |    4 | `BattleProperties*`      | `m_BattleProperties`       |
|  0x14C |    4 | `float`                  | `LastPosX`                 |
|  0x150 |    4 | `float`                  | `LastPosZ`                 |
|  0x1E0 |    5 | `EncFloat`               | 混淆字段 `DLoNsOAL...`      |
|  0x1F5 |    2 | `EncBool`                | `m_IsLocalPlayer`          |
|  0x28C |    5 | `EncFloat`               | 混淆字段 `hZQIzZmF...`      |
|  0x2F8 |    5 | `EncFloat`               | 混淆字段 `MruNFVLL...`      |
|  0x438 |    8 | `Vector2`                | `m_LastPos`                |
|  0x498 |    4 | `PropertyComp*`          | 混淆字段 `nralH...`         |

`BattleProperties` 部分布局：

| 偏移   | 大小 | 类型       | 字段        |
| -----: | ---: | ---------- | ----------- |
|  0x10  |    5 | `EncFloat` | `life`      |
|  0x18  |    5 | `EncFloat` | `maxLife`   |

`PropertyComp`（位于未混淆的 `DMMLogic.Common.Legacy`）部分布局：

| 偏移   | 大小 | 类型                              | 字段              |
| -----: | ---: | --------------------------------- | ----------------- |
|  0x28  |    4 | `Dictionary<int, PropertyData>*`  | `m_Values`        |
|  0x30  |    4 | `Dictionary<int, ...>*`           | `m_StatusValues`  |

`PropertyComp` 暴露明文方法，如 `GetPropertyValue`、`SetBaseValue`、
`AddValueByType`、`AddStatus`、`RemoveStatus`。这些方法的调用图是进一步研
究运行时数值如何被计算与应用的良好起点。

## 关于跨版本稳定性

上文给出的 RVA 表对单一构建准确。跨补丁时应预期：

- `g_*_class` 全局可能移动；通过 Il2CppDumper 输出的 IL2CPP 元数据文件定
  位即可。
- 方法 RVA 可能漂移；通过特征签名扫描或从 `g_*_class` 全局的交叉引用追踪即
  可定位。
- 结构体布局应当保持稳定，因为加密方案本身的设计就允许复用固定的偏移表。
- `PropertyId` 与 `PropertyStatus` 的取值应当稳定，因为它们是游戏设计语言
  的一部分。

如果候选密钥表验证失败，最可能的原因是种子变化而非算法变化。验证流程与从运
行时进程重生成密钥表的回退方案见 [key-table.zh-CN.md](./key-table.zh-CN.md)。
