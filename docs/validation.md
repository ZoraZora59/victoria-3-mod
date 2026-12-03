# 用 Tiger 检查 Victoria 3 模组

本仓库使用社区校验器 `vic3-tiger` 读取实际安装的原版数据，再检查模组脚本的拼写、引用、作用域和本地化。2026-12-03 核对时，维护者最新正式版为 **Tiger 1.19.0**，发布说明标注适配 **Victoria 3 1.13.8**，并明确列出 variable map 的覆盖缺口。该版 Windows 程序运行时自报的规则基线是 **1.13.5**。本机游戏为 **1.15.3**，两项上游版本信息都早于本机。处理新语法的诊断时，先在本机原版中找同类写法，再结合当次游戏日志和实际表现判断。[发行说明](https://github.com/amtep/tiger/releases/tag/v1.19.0) · [上游使用说明](https://github.com/amtep/tiger/blob/v1.19.0/README.md)

## Windows 用法

在仓库根目录运行。首次恢复工具需要联网，此后的检查使用本地文件。

```powershell
python -X utf8 tools/tiger.py install
```

把下方路径换成待检模组的目录。该层目录直接包含 `.metadata/metadata.json`。Tiger 可在本机自动找到 Steam 游戏库，也可以用 `--game` 指定含有 `game` 和 `launcher` 子目录的安装根。

```powershell
$modRoot = 'E:\你的模组目录'
python -X utf8 tools/tiger.py check "$modRoot"
python -X utf8 tools/tiger.py check "$modRoot" --game 'E:\SteamLibrary\steamapps\common\Victoria 3' --json
$LASTEXITCODE
```

默认输出包含诊断键、文件、行、列。加 `--json` 可从标准输出读取完整结构化诊断，版本提示与运行故障输出到标准错误。仓库入口统一了退出码。

| 退出码 | 含义 |
| --- | --- |
| 0 | 检查结束，未报告 `error` 或 `fatal`。仍可能有 warning 或提示。 |
| 1 | 检查结束，至少有一个 `error` 或 `fatal`。 |
| 2 | 检查未完成，例如元数据缺失、工具未安装或校验值不匹配。 |

有父模组的兼容补丁可在 Tiger 配置里用 `load_mod` 指定先加载的模组。配置也可用 `languages = { check = "simp_chinese" check = "english" }` 指定项目实际维护的语言；若要保持发布目录干净，可把配置放在外面，用 `--config` 指向它。上游配置范例演示的是英语、德语，实际选用时自行调整。[上游配置范例](https://github.com/amtep/tiger/blob/v1.19.0/vic3-tiger.conf)

## 本机实测

三个检查均读取已安装的 Victoria 3 1.15.3。临时样例位于仓库工具缓存，测试完已清理。

| 输入 | Tiger / 仓库入口结果 |
| --- | --- |
| 带元数据的最小模组，在 `common/scripted_triggers/test_fixture.txt` 定义 `tiger_test_fixture = { always = yes }` | 自动识别 E 盘 Steam 库，诊断为零，退出 0。 |
| 仅把 `always` 换为未定义的 `victest_misspelled_trigger` | `unknown-field`，级别 `error`，定位到第 1 行第 24 列。上游程序仍返回 0，仓库入口返回 1。 |
| 指向不存在的模组目录 | 上游报告无法读取 `.metadata/metadata.json`，仓库入口返回 2。 |

另取本机 `game/common/scripted_triggers/00_ai_triggers.txt` 中 `aro_is_acquire_states_target` 的函数体，更名放入独立样例。它包含 `has_variable_map` 与 `is_key_in_variable_map`，本次静态检查没有报告问题。该结果只记录这段代码的输出；涉及变量映射的行为仍需在目标游戏版本中复验。

## 工具来源和复现

安装器从维护者发布页下载固定的 `vic3-tiger-windows-v1.19.0.zip`，用发布 API 给出的 SHA-256 验证整个压缩包，然后写入本仓库的 `.tools/vic3-tiger-1.19.0/`。保留命令行程序、上游配置范例和许可证。运行检查前再次核对可执行文件哈希。[发行包与摘要](https://api.github.com/repos/amtep/tiger/releases/tags/v1.19.0)

| 文件 | SHA-256 |
| --- | --- |
| 发行 ZIP | `45022a8fd91ed817f49712f35626d05c142715c8d0dc715c7b5bb7ac926ef8d7` |
| 从已验证 ZIP 提取的 `vic3-tiger.exe` | `a5737e8c3fdcb1fdbd5e45767033e429bcb5b46ef996415f6b6d25c6adedd333` |
