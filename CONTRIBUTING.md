# Contributing

Contributions are welcome. This repository is research-oriented; the goal
is to keep the documentation accurate and the reference implementations
small and auditable.

## Scope

In scope:

- Corrections to the encryption scheme reference, key table, decryption
  guide, or symbol/RVA tables.
- Additional reference decoder implementations in other languages, as long
  as they are self-contained, dependency-free, and ship with a self-test.
- Verification reports against new builds, including evidence of seed or
  algorithm changes.
- Translation improvements for the Chinese documentation.

Out of scope:

- Game binaries, decompiled source code, or any portion of a copyrighted
  asset.
- Tools whose primary purpose is to circumvent online anti-cheat in a live
  multiplayer service.
- Memory injection, kernel drivers, or anti-cheat bypass code.

If your contribution does not fit cleanly into the in-scope list, open an
issue first to discuss it.

## Style

Documentation:

- Use Microsoft and Google documentation style as the reference. Prefer
  declarative sentences and complete paragraphs over bullet-point sketches.
- Keep paragraphs at 80 characters or less so the source diffs are easy to
  review.
- Do not use decorative symbols or emoji.
- Match the existing English / `zh-CN` pair when adding or modifying a
  document. Both languages must stay in sync.

Code:

- Reference implementations should be header-only or single-file where
  possible.
- No external runtime dependencies.
- Ship a self-test. Round-trip every supported plain type for at least one
  representative key.

Commit messages:

- Use the imperative mood: "Add Rust decoder", not "Added Rust decoder".
- Keep the subject line at 72 characters or less.
- Reference the relevant document path or symbol when applicable.

## Verifying the key table

If you are reporting a build whose key table differs from the published
candidate, please include:

1. The build identifier (game version, executable hash, or other anchor).
2. The first eight live key entries observed in `s_IntXorKey`, in hex.
3. The candidate seed you reproduced the table with, if any.
4. Whether the algorithm appears to still be `Knuth subtractive` or has
   switched to a different generator.

The verification path is documented in
[`docs/key-table.md`](./docs/key-table.md).

## Pull requests

- Sign off your commits if your jurisdiction requires it.
- Include the self-test output in the pull request description for any
  reference-implementation change.
- For documentation-only changes, no build artifacts are required.

## License

By submitting a pull request, you agree that your contribution will be
distributed under the [MIT License](./LICENSE).

---

# 贡献指南（中文版）

我们欢迎贡献。本仓库以研究为导向，目标是让文档保持准确，让参考实现保持小巧
易审计。

## 适用范围

适合的贡献：

- 对加密机制参考、密钥表、解密方法指南或符号/RVA 表的更正。
- 用其他语言提供额外的参考解码器实现，前提是该实现自包含、无依赖、并附带
  自测程序。
- 针对新构建的验证报告，包括种子或算法变更的证据。
- 中文文档的翻译改进。

不适合的贡献：

- 游戏二进制、反编译源码，或任何受版权保护的资源片段。
- 主要目的是绕过在线服务反作弊系统的工具。
- 内存注入、内核驱动或反作弊绕过代码。

若你的贡献不能清晰落入"适合"列表，请先开一个 issue 讨论。

## 风格

文档：

- 以 Microsoft 与 Google 文档风格为参考。优先使用陈述句与完整段落，避免大
  量罗列零散要点。
- 段落控制在 80 字符以内，便于审阅 diff。
- 不使用任何装饰符号或 emoji。
- 在新增或修改文档时，请保持英文与 `zh-CN` 双版本同步。

代码：

- 参考实现尽可能采用 header-only 或单文件形式。
- 不引入任何外部运行时依赖。
- 必须提供自测程序，至少对每种支持的明文类型与一个代表性密钥做完整往返
  测试。

提交信息：

- 使用祈使句："Add Rust decoder"，不要 "Added Rust decoder"。
- 主题行控制在 72 字符以内。
- 在适用时引用相关文档路径或符号。

## 验证密钥表

如果你报告了某构建的密钥表与已发布候选不一致，请提供：

1. 构建标识（游戏版本、可执行文件哈希或其他锚点）。
2. `s_IntXorKey` 中前 8 个实际密钥的十六进制值。
3. 你所复现的候选种子（如果有）。
4. 算法看起来是否仍是 Knuth 减法型，或已切换到其他生成器。

验证路径见 [`docs/key-table.zh-CN.md`](./docs/key-table.zh-CN.md)。

## 拉取请求

- 如果你所在司法辖区有要求，请在提交中签署 sign-off。
- 涉及参考实现的更改，请在 PR 描述中附上自测输出。
- 仅文档类更改无需附带构建产物。

## 许可证

提交拉取请求即表示你同意你的贡献以 [MIT 许可证](./LICENSE)分发。
