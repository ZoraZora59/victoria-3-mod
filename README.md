# 维多利亚 3 模组开发仓库

本仓库用于在 Windows 上开发多个《维多利亚 3》模组。每个模组用稳定的 `slug` 标识，游戏加载的文件放在 `mods/<slug>/`，设计和迭代记录放在 `docs/mods/<slug>/`。各模组独立验收、定版本和发布，共用原版检索、静态校验和美术工具。

从[模组索引](docs/mods/README.md)选择要改的作品。首次立项按[目录规范](docs/repository-layout.md)确定标识和文件位置；后续开发、测试、发布和回退按[迭代 SOP](docs/iteration-sop.md)执行。

2026-12-04 核实的本机开发基线为 **1.15.3（Ivan-Chai），Steam Build 27028128**。每个模组的兼容范围见其项目说明。[Paradox 的 1.15.3 补丁说明](https://store.steampowered.com/news/app/529340/view/680768104678034493)

| 开发任务 | 从这里开始 |
| --- | --- |
| 查玩法入口、追踪原版对象、写元数据和本地化、设计实机测试 | [开发手册，含「锯木厂」和「谷物法」两条实例](docs/modding-guide.md) |
| 让 Codex 查询本补丁的定义、作用域、引用与中文键 | [项目 skill](.agents/skills/victoria3-modding/SKILL.md) 和下方 MCP 查询示例 |
| 查拼写、引用、作用域和错误行 | [Tiger 用法、退出码与版本局限](docs/validation.md) |
| 制作图标、检查透明度和 mipmap | [DDS 图像工具与原版格式](docs/art-tools.md) |
| 创建一个待开发模组 | [骨架生成器](scripts/new_mod.py)，仅在仓库写入启动器元数据 |

## 本机环境

| 项目 | 核实结果 |
| --- | --- |
| 游戏和原版内容 | `E:\SteamLibrary\steamapps\common\Victoria 3`，可执行文件和启动器报告相同版本。原版脚本位于其 `game/` 目录。 |
| 用户目录 | `C:\Users\Zora\Documents\Paradox Interactive\Victoria 3`，已有日志和存档。调研时本地 `mod/`、脚本导出 `docs/` 尚未生成，已有运行日志属于 1.9.6。 |
| 开发工具 | Python 3.12.2、Git 2.49.0、ripgrep 15.2.0、uv 0.7.8、PowerShell 7.6.9、VS Code 1.147.0。已装 CWTools 0.10.31 和 Paradox Syntax 0.1.18，CWTools 作者把 Vic3 支持标为开发中。[CWTools 支持范围](https://github.com/cwtools/cwtools-vscode#supported-games) |
| 仓库与缓存 | 源码、文档及 skill 放入 Git 工作区。下载的可执行文件、Python 环境、同版文档缓存在 `.tools/`，机器绝对路径写入本仓库独立的 `.codex/config.toml`，两处均由 Git 忽略。 |

在仓库根目录的 PowerShell 执行以下命令，可重新发现 Steam 多库和经过重定向的文档目录。也可传 `--game-root` 指定实际安装位置。读取中文文件时用 `Get-Content -Encoding utf8`，运行 Python 命令时显式选用 UTF-8。

```powershell
python -X utf8 scripts/inspect_environment.py
```

## 查询本补丁的资料

项目级 `vic3` MCP 使用固定提交的社区 Clausewitz MCP，加上本仓库的补丁选择、按语种查文本和 Windows 路径适配。本机通过 `codex mcp get vic3` 验证配置，并以独立客户端按该配置启动服务、完成 stdio 握手和真实查询。项目 MCP 由读取该项目配置的客户端加载；已有聊天尚未显示新工具时，可在同一目录新开聊天，或直接运行下方自检。[上游固定提交](https://github.com/jacklenzotti/clausewitz-mcp/tree/11724f3608f58c63d7882f075645cb5c19050680) · [项目级 MCP 配置](https://developers.openai.com/codex/mcp)

| 在 MCP 中依次调用 | 能得到什么 |
| --- | --- |
| `open_victoria3_workspace()` | 发现 Steam 游戏版本并建立索引。可传 `mod_roots` 加入实际模组目录。当前原版索引有 3,542 个脚本文件、32,556 个分类定义和 152,868 个去重本地化键。 |
| `find_definition(name="building_iron_mine", category="common/buildings")` | 找到 `common/buildings/03_mines.txt` 第 38 行。用 `read_block` 读该定义，或 `find_usages` 追踪引用。GUI、地图和独立的 DLC 内容目录可直接用 `rg` 检索。 |
| `lookup_vic3_localisation(key="building_iron_mine")` | 找到简中「铁矿」，返回原版文件名和第 64 行。传 `language="english"` 可查英文。上游通用查询会按读入次序保留单一语种，中文任务使用这个带语种的入口。 |
| `lookup_script(name="activate_building", kind="effect")` | 返回参数和 `state` 作用域，可回到原始 `effects.log` 对照。查找相近名称用 `search_script_docs`。 |

当前脚本文档取自 Victoria 3 Modding Co-op 的 **1.15.3** 版本快照。准备工具对 12 个原文件逐个验证 Git blob ID，再把其中六类转换为 MCP 能读取的 **13,789** 条记录。原始文件保存在 `.tools/script-docs/1.15.3/raw/`，含 GUI 数据类型和自定义本地化文档，可直接 `rg` 查询。游戏升级后，工具只自动选用与安装版本精确匹配的资料。要采用自己的导出，在同版游戏中执行 `script_docs`，然后指定来源和版本重新准备；版本明确的本机导出优先。[固定版本的社区导出](https://github.com/Victoria-3-Modding-Co-op/Modding-Digests/tree/d77a1c02e69ce377d9d2a613118f5b29c266a165/1.15.3/docs)

```powershell
# 核对当前机器上的配置和真实查询
codex mcp get vic3
& '.\.tools\clausewitz-mcp\.venv\Scripts\python.exe' -X utf8 scripts/smoke_mcp.py --require-docs

# 有本机 script_docs 导出时使用，版本填导出时的游戏版本
$envInfo = python -X utf8 scripts/inspect_environment.py | ConvertFrom-Json
python -X utf8 scripts/prepare_script_docs.py --source (Join-Path $envInfo.user_dir 'docs') --version 1.15.3
```

## 恢复工具与开始开发

当前机器上的工具已就绪。新检出的 Windows 工作区需要 Python 3.11+、Git 和 uv。在仓库根目录运行以下命令，可按固定版本恢复本地工具。首次下载需要网络。

```powershell
python -X utf8 scripts/setup_mcp.py
python -X utf8 scripts/prepare_script_docs.py
python -X utf8 tools/tiger.py install
python -X utf8 scripts/setup_texconv.py
```

确定题材后，用实际的目录标识及中文名称替换示例参数。生成器写入 `mods/<slug>/.metadata/metadata.json`，默认读取本机补丁版本。按[模组索引](docs/mods/README.md)登记并建立项目说明，再从[开发手册](docs/modding-guide.md)选择对应的原版链，添加首个可验收的改动。

```powershell
python -X utf8 scripts/new_mod.py my_industry --name '我的工业模组'
python -X utf8 tools/tiger.py check '.\mods\my_industry'
```

## 已验证的边界

MCP 已在实际原版上定位铁矿、读取其生产方式组、查出简中名称、读出效果的作用域，并区分正确脚本和缺失右花括号的脚本。上游解析器对未修改的原版也给出了 6 处语法诊断。Tiger 正反例能定位拼错的触发器，但其正式版规则早于 1.15.3。骨架生成器和 DDS 转换均已用临时样例验证。首个玩法模组的启动器发现、主菜单加载、开局触发、存读档和兼容性还需要实际运行游戏验收。
