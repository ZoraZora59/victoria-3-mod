# 维多利亚 3 模组开发手册

本手册以 2026-12-03 本机 Steam 版 **1.15.3（Ivan-Chai）** 为基线。版本取自安装目录的 `launcher/launcher-settings.json`，下面两条案例均从该版本的原版文件逐项核对。1.15.3 的更新就增加了建筑的 `can_downsize` 条件，查字段时需要区分补丁版本。运行步骤供首个实际模组验收时使用，本次调研只进行了静态核验。[开发团队发布的 1.15.3 更新说明](https://store.steampowered.com/news/app/529340/view/680768104678034493)

## 创建本地模组

在 Paradox Launcher 的模组页面打开「模组工具」，创建本地模组。启动器会生成模组目录和 `.metadata/metadata.json`。本机启动器配置把用户数据指向 Windows 的「文档」已知文件夹下的 `Paradox Interactive/Victoria 3`，其中 `mod/` 存放本地模组。可在 PowerShell 运行以下两行，适用于文档目录经过重定向的情况。[Paradox 开发日志 #60 的创建和启用流程](https://www.paradoxinteractive.com/games/victoria-3/news/victoria-3-dev-diary-60-modding)

```powershell
$userData = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'Paradox Interactive/Victoria 3'
Join-Path $userData 'mod'
```

将准备交付游戏的目录作为模组根目录。启动器生成的 `.metadata/` 和游戏要读取的 `common/`、`events/`、`localization/` 都直接位于这一层。仓库保留源文件，本地测试时把这个根目录的内容部署至 `mod/<模组目录>/`。游戏资源路径从原版 `game/` 之下开始计算。例如原版 `game/common/decisions/` 对应模组 `common/decisions/`。本机已订阅模组的元数据中可见 `name`、`id`、`version`、`supported_game_version`、`relationships` 和 `game_custom_data` 等字段；其中 `version` 是作品版本，`supported_game_version` 声明适用游戏版本。保留自己模组的身份与依赖信息，声明范围以实际测试为准。

新建条目和本地化键可采用项目前缀，事件使用自己的 `namespace`。简中本地化使用 `localization/simp_chinese/<名称>_l_simp_chinese.yml`，保存为 **UTF-8 with BOM**。在本机原版中，文件前 3 字节是 `EF BB BF`。文本第一行是语言头，后续键前有空格。保留引用 `$…$`、动态表达式 `[…]`、格式标记和参数。项目说明、元数据 JSON、脚本和贴图各自按对应格式保存；本机抽样的玩法脚本带 BOM，`.gui` 与 `default.map` 样本没有 BOM。

```yaml
l_simp_chinese:
 example_decision: "示例决议"
```

## 按功能定位原版

下表所有路径都相对于安装目录的 `game/`。从界面上能看到的中文词出发，在 `localization/simp_chinese/` 反查键，再搜条件、效果和调用者。目录中的原版帮助文件也能直接解释作用域。

| 想改什么 | 起点 | 继续追踪 |
| --- | --- | --- |
| 决议、事件、日志条目 | `common/decisions/000_decisions_help.txt`、`events/`、`common/journal_entries/` | 决议在国家作用域计算。分开看显示条件 `is_shown`、可执行条件 `possible` 和执行结果 `when_taken`。查事件命名空间、选项及调用者。|
| 定期触发和共用逻辑 | `common/on_actions/_on_actions.md`、`common/scripted_triggers/`、`common/scripted_effects/`、`common/script_values/` | 先确定根作用域。原版帮助区分无根作用域的全局月脉冲、国家月脉冲和州月脉冲。按对象反复执行的昂贵查询会放大耗时。|
| 建筑、商品和科技 | `common/buildings/`、`common/production_method_groups/`、`common/production_methods/`、`common/goods/`、`common/technology/technologies/` | 查方法组的成员、科技解锁、投入产出、用工，再查可建设地区和开局配置。|
| 法律和政治 | `common/law_groups/`、`common/laws/`、`common/amendments/`、`common/interest_groups/`、`common/ideologies/` | 查法律组归属、利益集团立场、修正和 AI 权重。`common/laws/readme.md` 解释制定法律的 AI 权重与传入作用域。|
| 国家、人口与开局 | `common/country_definitions/`、`common/history/countries/`、`common/history/states/`、`common/history/pops/`、`common/history/buildings/` | 新建国家还要追踪首都、州归属、开局人口和建筑的国家引用；用新开局验收初始状态。|
| 界面、图像、地图 | `gui/`、`common/scripted_guis/`、`gfx/interface/`、`gfx/models/`、`map_data/`、`gfx/map/` | 建筑界面可从 `gui/building_details_panel.gui` 入手。图标沿原版的 `.dds` 路径核对尺寸、透明通道及压缩。州边界查 `map_data/state_regions/` 和 `provinces.png`，同时核对 `adjacencies.csv`、开局州归属，以及需要更新的地图对象。安装包还有 `tools/mapeditor/` 辅助资源。|

### 案例一：伐木营地怎样获得「锯木厂」

1. `common/buildings/09_misc_resource.txt` 中，`building_logging_camp` 将基础生产方式交给 `pmg_base_building_logging_camp`。同名文件在 `common/production_method_groups/` 中定义这个组，其成员包含 `pm_saw_mills`。
2. 在 `common/production_methods/09_misc_resource.txt` 找到 `pm_saw_mills`。其解锁科技是 `steelworking`，定义在 `common/technology/technologies/10_production.txt`。工具投入 5 和木材产出 60 写在 `workforce_scaled` 下，岗位写在 `level_scaled` 下。60 是脚本系数；实际面板产出还受用工和吞吐量等因素影响。
3. 简中名称分别在 `localization/simp_chinese/buildings_l_simp_chinese.yml` 和 `production_methods_l_simp_chinese.yml`。若新增方法，需要同时确认新键进了正确的方法组、解锁科技可达、图标和中文名存在。验收时比较同一建筑在切换前后的岗位和投入产出提示。

在 PowerShell 中复查这条链。更换 Steam 库后，把第一行换成实际安装位置。

```powershell
$game = 'E:/SteamLibrary/steamapps/common/Victoria 3/game'
rg -n 'building_logging_camp|pmg_base_building_logging_camp|pm_saw_mills' "$game/common/buildings/09_misc_resource.txt" "$game/common/production_method_groups/09_misc_resource.txt" "$game/common/production_methods/09_misc_resource.txt"
rg -n '^steelworking\s*=' "$game/common/technology/technologies"
```

### 案例二：「谷物法」从激活到事件结算

1. 简中「谷物法」对应 `je_corn_laws`。`common/journal_entries/00_corn_laws.txt` 的 `possible` 同时检查市场首都所在市场的谷物价格、贸易法律和地主状态。复现时核对三个条件，尤其要确认地主既有权势又在政府中。
2. 同一文件的一个 `outcome` 以自由贸易法为条件，设置 `corn_laws_abolished` 变量并触发 `corn_laws.1`。另一个结果处理地主被边缘化时的清理；月脉冲另有随机事件。这里的「日志条目」是游戏内容，与磁盘上的运行日志是两个不同概念。
3. `events/corn_laws_events.txt` 中 `namespace = corn_laws`，`corn_laws.1` 是国家事件。沿事件选项追踪条件满足时应用的 `repealed_corn_laws`，它定义于 `common/static_modifiers/105_modifiers.txt`。标题、描述和选项键可在 `localization/simp_chinese/content_105_l_simp_chinese.yml` 查到。验收时记录事件是否出现、选择后效果、变量是否阻止重复触发。单独调出事件只能验证弹窗和选项。

## 覆盖与 DLC 兼容

- **添加对象**时用独立文件和新键。**编辑已有对象**时先查数据库是否支持条目模式。开发团队从 1.12 引入 `INJECT:<key>`（修改已有条目）与 `REPLACE:<key>`（完整替换该条目）；两者都会报告目标缺失。带 `TRY_` 的形式可跳过不存在的目标，`_OR_CREATE` 形式可创建目标。建筑、生产方式组、生产方式、法律和日志条目均出现在开发团队公布的支持清单中。注入修正项可能会与原值相加，期望替换数值时先验证实际结果。[开发日志 #164 的数据库清单与示例](https://forum.paradoxplaza.com/forum/developer-diary/victoria-3-dev-diary-164-marvelous-modding-monday.1868975/)
- **替换整个文件**会同时影响文件内其他对象，更新后还可能遮住原版新增内容。数据库键、同路径文件和本地化键的冲突要分别处理。需要支持另一模组时，用两个模组同开的播放集验证变更，并记录实际加载顺序。数据库冲突可连同 `logs/database_conflicts.log` 与 `logs/error.log` 一起排查。
- **依赖 DLC** 时在原版对应功能旁查实际判定。`common/scripted_triggers/00_has_dlc_triggers.txt` 同时给出玩法 DLC 与外观 DLC 判定的用例；`dlc_metadata/dlc_metadata.md` 解释 DLC 标识和展示字段。安装目录里出现某个资料片的数据不代表本机拥有或启用它。若承诺基础版可用，要在对应 DLC 关闭时验证入口和回退行为，再在 DLC 开启时验证扩展内容。
- **兼容存档**时，开局历史用新档验证。更名、移除长期保存的 ID，或修改地图后，再单独用旧档副本读档和推进日期。发布说明列明实际验证的游戏版本、DLC、存档条件和播放集组合。

## 调试和交付

1. 在启动器建立单独的测试播放集。先用相同游戏版本和 DLC 跑一次原版基线，再只启用当前模组；确认首页选中目标播放集。模组能被启动器发现、游戏能抵达主菜单、开局能执行功能，是三个独立验收点。[Paradox 开发日志 #60](https://www.paradoxinteractive.com/games/victoria-3/news/victoria-3-dev-diary-60-modding)
2. 本机启动器提供「以调试模式打开游戏」，Steam 启动选项也支持 `-debug_mode`。在游戏控制台运行 `script_docs`，再到用户数据目录的 `docs/` 查效果、条件和作用域；界面数据类型使用 `dump_data_types`，输出在 `logs/data_types/`。本机二进制中查到了这两个命令名，本次没有运行命令生成文档。遇到补丁变化时，按同一版本重新生成。[Paradox Modding Toolkit 作者的分游戏命令与输出目录](https://paradoxtoolkit.jdeffner.com/docs/supported-games/)
3. 本轮启动后按时间读取最新 `logs/error.log`。从第一条与本模组路径或键相关的错误开始，记录触发路径、当时的作用域及引用 ID。用 `Get-Content -Encoding utf8 -LiteralPath (Join-Path $userData 'logs/error.log') -Tail 100` 查看末尾。复现成功后做一次冷启动，验证显示条件满足和不满足、效果只结算预期次数、存读档后的结果，再与原版基线比新增错误。长期机制需要批量回归时，可参考原版 `tools/scripted_tests/scripted_tests.md` 中按日期检查 `success`、`fail` 的测试机制。
4. 准备发布包时，从真正的模组根目录取 `.metadata/` 和改动所需的内容目录，解包检查顶层结构，避开额外套一层文件夹；说明、开发脚本、原版参考目录、日志、存档都留在开发环境。用这份包再跑一次独立播放集，确认目标语言和内容能加载。准备 Workshop 页面时，写清楚功能、支持版本、DLC、兼容性和测试条件。用户决定发布后再通过启动器的模组工具上传到对应作品。[Victoria 3 的 Steam 创意工坊](https://steamcommunity.com/app/529340/workshop/)

查询其他条目时，Paradox 托管的社区 Wiki 可作导航；页面标注的版本与本机不同时，用本机原版定义、随游戏分发的说明、同版控制台导出和实机表现复核。本次联网直接读取 Wiki 正文受限，以上两条案例的字段均已在本机安装文件中核对。[Wiki 模组入口](https://vic3.paradoxwikis.com/Modding) · [模组目录结构](https://vic3.paradoxwikis.com/Mod_structure) · [兼容性](https://vic3.paradoxwikis.com/Mod_compatibility)
