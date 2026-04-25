# Symbol and RVA reference

This document collects the symbols, relative virtual addresses (RVAs), field
offsets and class hierarchy observed in the IL2CPP build studied for this
research. All RVAs are relative to the image base of `GameAssembly.dll`,
which is `0x10000000` for the 32-bit build under analysis.

The intent of this reference is to make it possible for another researcher
to locate the same code paths in a related build, or to update the table
when a new version is released.

## Conventions

- All RVAs assume `GameAssembly.dll` is loaded at its preferred base
  `0x10000000`. To compute the absolute address in process memory, add the
  observed module base of `GameAssembly.dll`.
- Field offsets are inside the corresponding object header, not relative to
  the IL2CPP class metadata.
- IL2CPP class metadata is reached through static globals stored in
  `GameAssembly.dll`. To read a static field, follow:
  `g_<Class>_class -> [+0x5C] static_fields_data -> [+offset_in_class]`.

## EncryptionModule.LMNA namespace

The encryption code lives in the obfuscated namespace
`EncryptionModule.LMNA`. The class names in this section are de-obfuscated
based on observed behaviour.

### KeyFactory

| Symbol                              | RVA           | Notes                                               |
| ----------------------------------- | ------------- | --------------------------------------------------- |
| `g_KeyFactory_class`                | `0x05DAF37C`  | `Il2CppClass*` global pointer.                      |
| `KeyFactory..cctor`                 | `0x04D19520`  | Static constructor.                                 |
| `KeyFactory.InitIntXorKey`          | `0x04D19390`  | Lazy init of `int[128]`.                            |
| `KeyFactory.InitByteXorKey`         | `0x04D19280`  | Lazy init of `byte[200]`.                           |
| `KeyFactory.GetIntKey`              | `0x04D18FA0`  | `int GetIntKey(byte index)`.                        |
| `KeyFactory.GetShortKey`            | `0x04D19140`  | `short GetShortKey(byte index)`.                    |
| `KeyFactory.GetLongKey`             | `0x04D19030`  | `long GetLongKey(byte index)`.                      |
| `KeyFactory.GetULongKey`            | `0x04D191E0`  | `ulong GetULongKey(byte index)`.                    |
| `KeyFactory.GetByteKey`             | `0x04D18F10`  | `byte GetByteKey(byte index)`.                      |
| `KeyFactory.GetRandomIndex`         | `0x04D190D0`  | Returns `s_Random.Next(0, MaxKeyIndex)`.            |

`KeyFactory` static field layout, relative to `static_fields_data`:

| Offset | Size | Type             | Field            |
| ------ | ---- | ---------------- | ---------------- |
| 0x00   | 1    | `byte`           | `MaxKeyIndex`    |
| 0x04   | 4    | `Random*`        | `s_Random`       |
| 0x08   | 4    | `byte[]*`        | `s_ByteXorKey`   |
| 0x0C   | 4    | `int[]*`         | `s_IntXorKey`    |

### EncFloat

| Symbol               | RVA           | Notes                       |
| -------------------- | ------------- | --------------------------- |
| `g_EncFloat_class`   | `0x05DBDFFC`  | `Il2CppClass*` global.      |
| `EncFloat..cctor`    | `0x04D12220`  | Initializes `Zero` and `One`. |
| `EncFloat..ctor`     | `0x04D122B0`  | `EncFloat(float)`.          |
| `EncFloat.Enc`       | `0x04D11EB0`  | Encryption.                 |
| `EncFloat.Dec`       | `0x04D12350`  | Decryption.                 |

`EncFloat` instance layout (5 bytes total):

| Offset | Size | Type   | Field        |
| ------ | ---- | ------ | ------------ |
| 0x00   | 4    | `u32`  | `m_RawValue` |
| 0x04   | 1    | `u8`   | `m_KeyIndex` |

### EncInt

| Symbol             | RVA           | Notes                |
| ------------------ | ------------- | -------------------- |
| `EncInt..cctor`    | `0x04D14760`  | Initializes statics. |
| `EncInt..ctor`     | `0x04D147E0`  | `EncInt(int)`.       |
| `EncInt.Enc`       | `0x04D14470`  | Encryption.          |
| `EncInt.Dec`       | `0x04D14870`  | Decryption.          |

`EncInt` instance layout matches `EncFloat` byte for byte; only the plain
type differs (`int` vs `float`).

### EncBool

| Symbol            | RVA           | Notes                    |
| ----------------- | ------------- | ------------------------ |
| `EncBool.Enc`     | `0x04D11750`  | Encryption.              |
| `EncBool.Dec`     | `0x04D11A30`  | Decryption.              |

`EncBool` instance layout (2 bytes total):

| Offset | Size | Type | Field        |
| ------ | ---- | ---- | ------------ |
| 0x00   | 1    | `u8` | `m_RawValue` |
| 0x01   | 1    | `u8` | `m_EncKey`   |

## IL2CPP runtime structures

| Symbol                 | RVA           | Notes                                |
| ---------------------- | ------------- | ------------------------------------ |
| `g_Random_class`       | `0x05DD6BC4`  | `System.Random` `Il2CppClass*`.      |
| `g_IntArray_class`     | `0x05DD22BC`  | `int[]` `Il2CppClass*`.              |
| `g_ByteArray_class`    | `0x05DBFE50`  | `byte[]` `Il2CppClass*`.             |

`Il2CppClass*` layout, partial:

| Offset | Size | Type            | Field                 |
| ------ | ---- | --------------- | --------------------- |
| 0x5C   | 4    | `void*`         | `static_fields_data`  |
| 0x74   | 4    | `u32`           | `instance_size`       |
| 0xBB   | 1    | `u8` (bitfield) | initialization flags  |

`Il2CppArray` layout:

| Offset | Size | Type   | Field                  |
| ------ | ---- | ------ | ---------------------- |
| 0x00   | ...  |        | array header           |
| 0x0C   | 4    | `u32`  | `length`               |
| 0x10   | ...  | `T[]`  | `data` (length copies) |

## Property and status enumerations

These enumerations live in the `CommonLib` assembly and are not obfuscated.
The values are reproduced here for reference; the canonical source is the
game's own `dump.cs`.

### PropertyId (selected)

| Value | Name                  |
| ----: | --------------------- |
|    12 | `MaxSpeedFactor`      |
|    19 | `EnhancedDamage`      |
|    23 | `BloodSucking`        |
|    26 | `Shield`              |
|    31 | `UndamagableMaxLife`  |
| 10011 | `SkillCD`             |

### PropertyStatus (selected)

| Value | Name                   |
| ----: | ---------------------- |
|     7 | `Invincible`           |
|   202 | `ThroughLayer`         |
|   203 | `FogViewThrowWall`     |
|   205 | `BulletAdsorb`         |
|   206 | `IsBodyInvisible`      |
|   220 | `CanNotBeKnockedDown`  |
|   300 | `GetOtherFogView`      |

### RoleType

| Value | Name             |
| ----: | ---------------- |
|     0 | `Police`         |
|     1 | `Thief`          |
|     2 | `Boss`           |
|     3 | `Judge`          |
|     4 | `PoliceOrThief`  |
|    99 | `None`           |

### PropertyDataAddType

| Value | Name           |
| ----: | -------------- |
|     0 | `Default`      |
|     1 | `Base`         |
|     2 | `Multiply`     |
|     3 | `FixedAdd`     |
|     4 | `GlobalFactor` |

## Class hierarchy excerpt

The studied build has the following `LivingEntity`-derived hierarchy. Only
the leaf types relevant to this research are listed.

```
iJPJrWXdqDn... (root, ~0x1C bytes)
    LivingEntity (abstract; reused for 36+ derived types)
        PlayerController (abstract)
        MonsterController
        AIController
        DamagableTarget
        ...
```

`LivingEntity` exposes a stable surface even when type names are obfuscated
elsewhere:

| Offset | Size | Type            | Field                            |
| -----: | ---: | --------------- | -------------------------------- |
|  0x1C  |    4 | `PhotonView*`   | `m_PhotonView`                   |
|  0x20  |    4 | `Animator*`     | `m_Animator`                     |
|  0x24  |    4 | `UnityAction*`  | `OnDamageApplied`                |
|  ...   |  ... | ...             | ...                              |
|  0x5C  |    4 | `ProjectileLauncher*` | `m_ProjectileLauncher`     |
|  0x60  |    4 | `int[]*`        | `Cards`                          |
|  0x64  |    4 | `int[]*`        | `CardLevels`                     |
|  0x68  |    4 | `int[]*`        | `CardSkins`                      |
|  0x6C  |    4 | `int[]*`        | `CardStyles`                     |
|  0x70  |    4 | `int[]*`        | `LockCardConfig`                 |
|  0x74  |    4 | `string*`       | `UserId`                         |
|  0x78  |    4 | `string*`       | `RoleId`                         |
|  0x7C  |    4 | `int`           | `CharacterID`                    |

## PlayerController layout (selected offsets)

| Offset | Size | Type                   | Field                      |
| -----: | ---: | ---------------------- | -------------------------- |
| static |    4 | `PlayerController*`    | `Inst` (at static `0x2C`)  |
|  0x98  |    4 | `MovementProperties*`  | `m_MovementProperties`     |
|  0xA0  |    4 | `BattleProperties*`    | `m_BattleProperties`       |
|  0x14C |    4 | `float`                | `LastPosX`                 |
|  0x150 |    4 | `float`                | `LastPosZ`                 |
|  0x1E0 |    5 | `EncFloat`             | obfuscated `DLoNsOAL...`   |
|  0x1F5 |    2 | `EncBool`              | `m_IsLocalPlayer`          |
|  0x28C |    5 | `EncFloat`             | obfuscated `hZQIzZmF...`   |
|  0x2F8 |    5 | `EncFloat`             | obfuscated `MruNFVLL...`   |
|  0x438 |    8 | `Vector2`              | `m_LastPos`                |
|  0x498 |    4 | `PropertyComp*`        | obfuscated `nralH...`      |

`BattleProperties` partial layout:

| Offset | Size | Type        | Field        |
| -----: | ---: | ----------- | ------------ |
|  0x10  |    5 | `EncFloat`  | `life`       |
|  0x18  |    5 | `EncFloat`  | `maxLife`    |

`PropertyComp` (in unobfuscated `DMMLogic.Common.Legacy`) partial layout:

| Offset | Size | Type                          | Field             |
| -----: | ---: | ----------------------------- | ----------------- |
|  0x28  |    4 | `Dictionary<int, PropertyData>*` | `m_Values`     |
|  0x30  |    4 | `Dictionary<int, ...>*`       | `m_StatusValues`  |

`PropertyComp` exposes plain methods such as `GetPropertyValue`,
`SetBaseValue`, `AddValueByType`, `AddStatus`, and `RemoveStatus`. The
caller graph of these methods is a useful starting point for further
research into how stats are computed and applied at runtime.

## Notes on stability across builds

The RVA table above is exact for one build. Across patches you should
expect:

- `g_*_class` globals to move; locate them via the IL2CPP metadata file
  produced by Il2CppDumper.
- Method RVAs to drift; locate them via signature scan or by following
  cross references from the `g_*_class` globals.
- Struct layouts to remain stable, because the encryption scheme is
  deliberately designed to allow a fixed offset table to be reused.
- Property IDs and status IDs to be stable because they are part of the
  game's design vocabulary.

If the candidate key table fails verification, the most likely cause is a
seed change rather than an algorithm change. See
[key-table.md](./key-table.md) for the verification procedure and the
fallback of regenerating the table from a live process.
