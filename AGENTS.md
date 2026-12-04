# 仓库工作约定

本项目在 Windows 上开发。读取中文文本时显式指定 UTF-8。写入模组的简体中文本地化文件时使用 UTF-8 BOM。

维多利亚 3 的版本、资料来源、MCP 和开发流程见 [README](README.md)。处理模组任务时可使用项目技能 [victoria3-modding](.agents/skills/victoria3-modding/SKILL.md)。

## 多模组开发

先从[模组索引](docs/mods/README.md)定位目标，阅读该模组的项目说明。新模组的标识、加载根和文档位置遵循[目录规范](docs/repository-layout.md)。改动、验收与独立发布按[迭代 SOP](docs/iteration-sop.md)执行。涉及其他模组或共享工具时，在迭代记录中写明受影响的模组与验证结果。

用户要求制作或更新可玩模组时，默认完成[单个模组发布](docs/iteration-sop.md#单个模组发布)全流程。交付以玩家账户能从 Steam 创意工坊订阅并在播放集中玩到已验收版本为准，核实下载文件、实机效果和开发副本清理后再报完成。用户明确指定仅设计、调研或本地试做时，以指定范围为准。

## 代码提交

本项目后续完成的改动默认提交并推送到 Git 远端 `origin`，对应 [ZoraZora59/victoria-3-mod](https://github.com/ZoraZora59/victoria-3-mod)。

## 隐藏启动程序

使用隐藏窗口启动程序前，先在聊天里告诉用户将启动哪个程序、要做什么、是否可能播放声音。如果无法确定音频行为，明确说明。任务结束时，核实所启动进程的状态，并在聊天中告知进程是否已经退出。
