# assets 索引 v7.0.0

## 现行

| 文件 | 内容 | 用途 |
|---|---|---|
| `layout.png` | 模式A 六宫格布局示意（2:3，左/中 40%、右 30%，标注下排 60%/70%） | 给人看，不参与生成 |
| `layout_scene_prop_v7.png` | 场景卡 50/50、道具卡 50/50 示意 + 禁止项 | 给人看，不参与生成 |

这两张只做“规格长什么样”的说明，**不得**作为 image_gen / image_edit 的参考图。参考图会把示意线、文字带进成品。

## 标准成品图（`standard-outputs/`）

| 文件 | 卡型 | 尺寸 | verify |
|---|---|---|---|
| `hex_golden_feather.jpeg` | 模式A | 1672×2508 | PASS + MANUAL |
| `hex_blue_lolita.jpeg` | 模式A | 1672×2508 | PASS + MANUAL |
| `hex_pink_princess.jpeg` | 模式A | 1672×2508 | PASS + MANUAL |
| `scene_card_v55_example.jpeg` | 场景卡 | 1672×2508 | PASS + 2 MANUAL |

用途：新对话里给“合格成品”的视觉锚，避免只凭文字猜。它们不是生成参考图；要做同款请用文字模板重画。

## 旧版说明

旧版 `layout_nonhuman.png`（场景卡“上中下三等分”）已移除，不再随仓库分发；现行场景布局见 `layout_scene_prop_v7.png`。

## 新增标准图的规则

1. 必须来自真实生成并通过 `verify_output`（PASS；有 MANUAL 项则已完成并记录）。
2. 模式A / 场景 / 道具统一 1672×2508；模式B 2048×1152。
3. 命名：`<卡型>_<名称>_example.jpeg`。
4. 加入本表，并在 `references/regression-cases.md` A1 登记关键实测值。
