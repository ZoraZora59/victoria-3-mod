# 多模组仓库目录规范

每个可单独启用的作品占用一个 `mods/<slug>/`，也是安装、校验和打包的根目录。仓库用同一个 `slug` 把游戏内容、维护说明和美术源件对应起来。新建模组时先查[模组索引](mods/README.md)，按[迭代 SOP](iteration-sop.md)登记和验收。

## 文件放在哪里

| 路径 | 放置内容 |
| --- | --- |
| `mods/<slug>/` | 交付给启动器和游戏的文件。顶层是 `.metadata/` 及该模组实际用到的游戏内容目录。 |
| `docs/mods/<slug>/README.md` | 模组的用途、当前目标、验收条件、依赖和兼容记录。可从[索引中的起稿](mods/README.md#项目说明起稿)复制。长篇设计和测试记录按需放在同目录，由此页链接。 |
| `docs/mods/<slug>/CHANGELOG.md` | 首次出现玩家可见变更时建立。开发中的条目放在“未发布”下，发布时归入该模组自己的版本。 |
| `assets/<slug>/` | 需要长期保留的可编辑源件，如分层图标。导出的游戏贴图放入本模组对应的 `gfx/` 子目录。 |
| `docs/`、`scripts/`、`tools/`、`.agents/skills/` | 多模组共用的手册、环境与创建脚本、工具封装、项目技能。只有一个模组用到的设计留在该模组文档中。 |
| `.tools/`、`dist/` | 本机工具缓存与本地打包产物，均已由 Git 忽略。存档、日志及大段录像保存在本机，需要复核的结论和精简复现步骤写入项目说明。 |

假设首个模组 `my_industry` 新增一项决议，仓库与游戏相关的部分可以只有这些文件。各目录在第一次有实际内容时创建。

```text
mods/
└── my_industry/
    ├── .metadata/metadata.json
    ├── common/decisions/my_industry_decisions.txt
    └── localization/simp_chinese/my_industry_l_simp_chinese.yml
docs/mods/
├── README.md
└── my_industry/
    ├── README.md
    └── CHANGELOG.md
```

在仓库根运行 `python -X utf8 scripts/new_mod.py my_industry --name '我的工业模组'` 会创建示例中的 `.metadata/metadata.json`。生成器自行创建模组根，要求目标目录尚不存在。它从本机读取目标游戏版本，也接受 `--game-version`。其余文件随功能手动添加。开发决议时从原版的 `game/common/decisions/` 对应到模组的 `common/decisions/`。安装或解包后应能直接看到 `.metadata/metadata.json`，多包一层 `mods/`、`game/` 或仓库目录会改变游戏读取的相对路径。[骨架生成器](../scripts/new_mod.py) · [开发手册](modding-guide.md)

## 身份、命名与编码

- 新作品的 `slug` 采用小写英文字母开头，后接小写字母、数字或下划线，如 `my_industry`。这是便于脚本复用的仓库约定。避开 Windows 保留名，如 `con`、`nul`、`com1`。生成器将 `slug` 原样写入元数据的 `id`，显示名称单独写在 `name`，可用中文。为已有模组调整显示名时保留原 ID、目录、事件编号及存档可能引用的键。
- 新增文件和自定义键使用本模组前缀，如 `my_industry_decisions.txt`、`my_industry_grant_subsidy`。游戏要求类型前缀时保留该前缀，如 `pm_my_industry_milling`。新事件可使用 `namespace = my_industry` 和 `my_industry.1`。有意修改已有对象或翻译时沿用目标键，并记录在覆盖清单中。
- 简中键写入 `localization/simp_chinese/<slug>_l_simp_chinese.yml`。文件较多时在 `<slug>` 后加主题。首行写 `l_simp_chinese:`，编码为 UTF-8 BOM。PowerShell 读取中文时用 `Get-Content -Encoding utf8`。[编辑器配置](../.editorconfig)
- 作品版本取自各自元数据的 `version`，游戏适用范围取自 `supported_game_version`。模组实际验证过的补丁、DLC 和播放集写进该模组的项目说明。

## 依赖、覆盖与兼容补丁

独立模组的资源路径、事件、脚本效果和本地化键应能在“原版 + 此模组”下解析。需要兄弟模组的功能时，明确记录所依赖的作品 ID、适用版本和播放集顺序，并核对启动器元数据的 `relationships`。修改共用的键时，从索引找到引用它的仓内模组，一同核对。

项目说明中的**覆盖清单**逐项写出“原版或第三方目标路径和键 → 修改方式 → 可能受影响的模组”。新增独立对象可记“无覆盖”。例如给 `pmg_base_building_logging_camp` 增加成员时，记下所属的 `common/production_method_groups/`、目标键和具体注入内容。替换整份原版文件时记录完整相对路径和采用整文件替换的理由。检查同一路径、同一数据库键、同一本地化键时分别比对。[开发手册中的覆盖说明](modding-guide.md#覆盖与-dlc-兼容)

若适配两个作品的改动需要让玩家单独启用，兼容补丁也占一个同级模组根目录，拥有自己的 ID、元数据、说明、更新记录与发布版本。登记其依赖和实测加载顺序，分别验收两个主体各自运行、两者合用以及加入补丁后的结果。完整清单见[迭代 SOP](iteration-sop.md)。
