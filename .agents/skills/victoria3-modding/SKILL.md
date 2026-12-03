---
name: victoria3-modding
description: 在本仓库开发或排查维多利亚 3 模组时，定位当前补丁的原版定义、引用、中文本地化和作用域，并验证脚本、兼容性及实际游戏表现。
---

# 维多利亚 3 模组开发

从仓库根运行 `python -X utf8 scripts/inspect_environment.py` 获取当前游戏路径、补丁与用户日志目录。切换补丁后重新运行。开发指南和工具命令见[项目入口](../../../README.md)。

- 接到已有功能的修改请求，先查原版及目标模组中机制的入口和被引用对象。MCP 的 `open_victoria3_workspace` 会选择本机安装及同版本脚本文档；已有模组时，把实际模组根的绝对路径传入 `mod_roots`。文件改动后重新索引。使用 `find_definition`、`find_usages`、`read_block` 获取文件和行，用 `lookup_script` 核对条件或效果的输入作用域。查找简中用 `lookup_vic3_localisation`；返回同键多个定义时对照实际播放集。
- 查找界面、地图、DLC 文件或按中文显示名逆查键时，直接用 `rg` 查环境报告中 `game_root` 下的 `game/`。MCP 的 Vic3 脚本索引只扫描 `common/` 和 `events/`；本地化另有索引。脚本文档缺失时用原版实例和同版原始导出复核。升级后可将本机 `script_docs` 导出交给 `scripts/prepare_script_docs.py`。
- 新题材与名称确定后，可用 `scripts/new_mod.py` 在 `mods/<slug>/` 生成元数据。沿用已有模组的 ID、命名空间与语言键。修改原版对象前，查[开发手册](../../../docs/modding-guide.md)中的数据库注入支持和同版本用法。简中 `.yml` 用 UTF-8 BOM，复制原版语言头、格式标记和替换参数的写法。
- 改动后运行 `python -X utf8 tools/tiger.py check <模组根>`。先处理模组新增诊断。若规则版本落后或与有效原版代码冲突，用同补丁文档、原版用例和游戏日志判断。需要实机验收时，用独立播放集对照原版基线，复现功能正反条件并核对新日志。报告准确区分静态结果和本轮游戏内观察。
- 遵守用户的 Windows 启动约定。若要隐藏启动程序，先在聊天中说明程序、用途及可能的声音，结束时核实启动的进程并告知退出状态。
