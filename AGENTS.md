# cite-it

面向 Codex，以冷门领域的科研问题攻关为主，兼顾研究现状梳理和创新性核查。具体流程见 [SKILL.md](.agents/skills/cite-it/SKILL.md)。

## 设计原则

- 优先复用 Codex 现有工具。保持指令轻量，检索路径、篇数和交付格式由任务决定。仅按需调用 `scripts/lit.py` 处理密钥、精简查询和机构入口。
- 机构按用户配置，支持更换。不要把学校、账号或密钥写进通用 skill。以当前明确配置为准，登录和多因素验证由用户本人完成。
- 深挖保留多方向英文检索、跨库核对、两轮双向引用追踪、逐篇原文核验和研究空白复查。关键公式与实验条件须可定位，区分原文、推断和假设。
- 按需使用 OpenAlex、Crossref、NCBI 和 openFDA。全文先查已有及开放版本，再查机构资源，最后才考虑 Sci-Hub 等来源。授权不明须标 **【授权状态未确认】**，与内容核验分开。

## 安装与维护

用户要安装本项目时，按 [INSTALL.md](INSTALL.md) 在指定的科研项目内配置并验证。避免把临时下载目录当成目标。使用 `$cite-it` 调用，安装不会启动调研。

发布前按 `link_skill.py` 的 `REQUIRED_FILES` 和 `build_release.py` 的源码清单检查新增文件。根目录与技能中的 MIT 许可证应一致。在仓库根目录运行以下命令。

```sh
python -B -m unittest discover -s tests
python -B build_release.py
python -B build_release.py --check
```

版本号在 `link_skill.py`，发布时同步更新 README、安装指南和发布说明里的版本号。仅将 `SHA256SUMS` 列出的三个文件及校验文件本身用作发布附件。勿上传整个 `output/`。
