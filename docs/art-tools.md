# 图标与 DDS 贴图

本机已验证微软 DirectXTex 的 `texconv.exe` 可以往返转换 PNG 和 DDS。工具位于仓库的 `.tools/texconv-may2026/`，文件版本为 2026.5.8.1，适用于 Windows x64。换机器后，在仓库根目录执行 `python -X utf8 scripts/setup_texconv.py` 即可恢复。脚本固定使用微软官方 `may2026` 发行附件，校验 966480 字节及 SHA-256 `dcfdec10244e02cf5037fba089c55fb7e1326b1c8181742d77d15fa5cb5eef06`。已有相同文件时直接复用。[微软官方发行页](https://github.com/microsoft/DirectXTex/releases/tag/may2026) · [texconv 参数文档](https://github.com/microsoft/DirectXTex/wiki/texconv)

## 给模组做一枚图标

先看目标槽位调用的原版纹理。下表为直接读取本机 1.15.3 原版 DDS 文件头的结果，路径均相对于 `game/gfx/interface/icons/`。四份样本都使用 32 位、带透明通道的未压缩 BGRA8。

| 原版图标 | 尺寸 | mip 层数（含原图） |
| --- | --- | --- |
| `building_icons/logging_camp.dds` | 256 × 256 | 9 |
| `production_method_icons/saw_mills.dds` | 104 × 104 | 7 |
| `goods_icons/wood.dds` | 256 × 256 | 9 |
| `event_icons/event_portrait.dds` | 150 × 150 | 8 |

准备与目标槽位尺寸相同、带透明背景的 RGBA PNG。以下 PowerShell 示例从当前目录的 `icon.png` 生成 DDS，再从 DDS 解出 PNG 预览。`-m 0` 会生成完整 mip 链，`-m 1` 只输出原图层。导出后将 DDS 放入模组对应的 `gfx/` 路径，并让实体的 `icon` 或 `texture` 字段指向这个文件。

```powershell
$texconv = Resolve-Path '.tools/texconv-may2026/texconv.exe'
New-Item -ItemType Directory -Force 'texture-output', 'texture-output/preview' | Out-Null
& $texconv -nologo -f B8G8R8A8_UNORM -m 0 -o 'texture-output' 'icon.png'
& $texconv -nologo -f R8G8B8A8_UNORM -ft png -m 1 -o 'texture-output/preview' 'texture-output/icon.dds'
```

目标资产使用 BC3 时，将第一条转换命令的格式改为 `BC3_UNORM`。这会产生 DXT5 块压缩，保存连续透明度，颜色经过有损压缩。其他原版素材可能使用不同的色彩空间、通道和 mip 策略；替换时以具体文件为准。

**实测结果。** 使用一幅临时创建的 32 × 32 RGBA 图，分别编码为 BGRA8 和 BC3，再解为 PNG。DDS 文件头均记录 32 × 32 和 6 层 mip，原版风格 BGRA8 产物为 5588 字节，DXT5 产物为 1520 字节。两份解码图的透明、半透明及不透明区域分别读回 alpha 0、128、255，BGRA8 的所有 RGBA 像素与源图逐字节一致。全部测试图已清理。实测范围是文件格式往返，游戏内显示需随使用该图标的模组验收。

## 地图与三维资源的后续条件

- **地图。** 州区与省份变更要同步核对 `game/map_data/` 的省份图、州区定义、邻接和相关开局数据。编辑彩色区块或索引图时，需要能保留原始颜色或调色板的图像工具。地图编辑器还依赖具体地图的定位点与对象；本机随附 `game/tools/mapeditor/` 的配置，尚未运行编辑器或验证地图导出。
- **三维。** 先选一项同类原版资源，沿 `game/gfx/models/` 查 `.asset` 的实体、网格、材质及其纹理。要创建新网格，需要能够输出相应 Paradox 网格格式的建模与导出工具，再核对材质、缩放和动画。安装包的 `game/tools/pdxexporter.settings` 给出原版着色器配置。具体建模软件、导出器版本及实机加载能力有待三维任务选型验证。
