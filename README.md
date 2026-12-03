# character-sheet-6grid · v7.0.0

> 一套可移植、可自检、可复现的 AI 设定母版图技能：角色六宫格、特写+三视图、场景 50/50、道具、状态变体、细节特写。
>
> A portable skill for AI character / scene / prop model sheets, with deterministic pre- and post-generation gates.

[![version](https://img.shields.io/badge/version-7.0.0-6ea8fe)](VERSION)
[![license](https://img.shields.io/badge/license-MIT-3fb950)](LICENSE)
[![python](https://img.shields.io/badge/python-3.10%2B-3776ab)](https://www.python.org/)
[![selfcheck](https://img.shields.io/badge/selfcheck-local%20PASS-3fb950)](#实测状态)

---

## 这是什么

这是一个给 AI 图像生成用的“设定母版图”技能包。它解决的不是“画得更好”，而是 **换一个对话、换一个实例、换一台机器，产物规格仍然一致**。

它把六类卡型的完整提示词模板、布局规格、失败重试规则、生成前后的确定性校验，全部收进一个自包含包：

- `SKILL.md`：唯一权威源（模板、规格、门禁、重试、交付）
- `scripts/`：可执行门禁（自检、预检、量化校验、模板自测）
- `references/`：方法与案例附录，不复制完整模板
- `assets/`：布局示意与标准成品图（视觉锚）

## 解决什么问题

AI 设定图“换对话就崩”，通常不是模型不行，而是技能包不稳定。本包针对七类根因逐项处理：

| 根因 | 处理 |
|---|---|
| 同一规格在多处重复、版本不一 | `SKILL.md` 单一权威，references 只做附录 |
| 字段数不一致（9/10、3/5） | 统一为 10 / 16 / 5 / 3，自检脚本拦截旧口径 |
| 废弃方向仍以可执行指令存在 | 统一收进“历史死路/禁止”章节，逐行或章节级隔离 |
| 固定画质后缀与用户策略冲突 | 删除固定后缀，预检默认拦截 8K/超高清 |
| 画布尺寸口径不一 | A/场景/道具 1672×2508；B 2048×1152；细节 1024×1024 |
| 没有确定性门禁 | 自检 → 预检 → 量化校验 → 人工目检，四道门禁 |
| 没有跨对话复现凭据 | 交付三件套：图片 + `verify.json` + `meta.json` |

## 六类卡型

| 卡型 | 布局 | 画布 | 适用 |
|---|---|---|---|
| **模式A 六宫格** | 2:3，竖线 1/3、2/3；左/中 40% 同高，右 30% | 1672×2508 | 主角 / 关键角色（强制） |
| **模式B 特写+三视图** | 16:9，左区≈47%，右三区各≈17.7% | 2048×1152 | 配角（戏份少、够用即可） |
| **场景卡** | 2:3，上下 50/50；上轴测俯视 + 下平视正视 | 1672×2508 | 场景 / 地图 / 建筑 |
| **道具卡** | 2:3，上下 50/50；上正 + 下背 | 1672×2508 | 武器 / 装备 / 物件 |
| **外观状态变体** | 单图变体，以主图为参考 | 沿用主图 | 伤疤 / 血迹 / 湿透 / 破损 |
| **细节特写** | 单物特写，无手无人物 | 1024×1024 | 材质 / 花纹 / 裂纹 / 五金 |

## 为什么能稳定

1. **布局用相对关系，不用抽象百分比**：模型理解“左列与中列严格同高；右列明显更高、高出约 10%；禁止对齐；禁止均分”，不理解孤立的 40/30。
2. **特写写“撑满”，不写“证件照”**：术语会带出留白习惯；写“头顶贴顶、肩部贴底、仅留极小边距”。
3. **无头格用三重否定**：只写“自下巴处”会残留鼻嘴；只写“锁骨”会砍到肩膀。必须“下巴下方 + 下巴不可见 + 不出现嘴唇鼻部”。
4. **长发必须指方向**：不指定就垂到背后；固定写“垂落于身体前方胸前一侧”。
5. **场景一次性生成**：拼接必然裁切/resize，比例必歪。必须在同一张图内写“上下均分 + 同一场景 + 布局严格对应 + 核心结构锚点”。
6. **俯视图用轴测**：模型画不出真正正俯视；“轴测俯视图、像园区地图”是能力边界内最优解。
7. **跨格一致性靠视觉锚**：发饰锚（种类+位置）、首饰锚（形状+颜色）、长度锚（发尾/裙摆落点）、持物锚（哪只手）。

## 四道门禁

```
selfcheck  →  preflight  →  generate  →  verify_output  →  manual checks
  包自检       生成前预检      生成        生成后量化         人工目检
```

| 门禁 | 命令 | 检查 |
|---|---|---|
| 包自检 | `python3 scripts/selfcheck.py` | 文件齐全、版本一致、模板关键句、废弃口径、标准图尺寸 |
| 模板自测 | `python3 scripts/selftest_templates.py` | 六类模板填样例字段后能否通过 preflight |
| 生成前预检 | `python3 scripts/preflight.py --type <卡型> --prompt-file <txt>` | 占位符、关键结构句、禁用方向、长度 ≤2000、画质后缀、性别残留 |
| 生成后量化 | `python3 scripts/verify_output.py --type <卡型> --image <jpeg>` | 比例、分隔线、四区宽度、上下 50/50、内容覆盖率 |
| 人工目检 | 五项一致性 + `MANUAL` 项 | 脸 / 身材 / 发型 / 衣物 / 动作；场景锚点对应、无拼接缝 |

**`PASS` 不等于可交付**：PASS 只表示几何量化项通过；`MANUAL` 项仍需完成并写入 `verify.json`。

## 快速开始

### 1. 放到技能目录

```bash
# 以豆包 / Doubao 的用户技能目录为例
cp -r character-sheet-6grid ~/.doubao/agent_mode/workspace/.user_skills/
```

> 其他 Agent 运行时，把整个目录放到其 `skills/` 或 `.user_skills/` 下即可；技能不依赖固定绝对路径。

### 2. 首次自检

```bash
cd character-sheet-6grid
python3 scripts/selfcheck.py
```

必须返回 `PASS`。返回 `FAIL` 先修包，不得生成。

依赖：Python 3.10+、Pillow；numpy 可选（无 numpy 自动走纯 Python 路径）。

```bash
pip install -r requirements.txt
```

### 3. 按 SKILL.md 执行

```bash
# 生成前：组装 prompt 后预检
python3 scripts/preflight.py --type mode_a \
  --prompt-file sheet_char_xxx_A_v1.prompt.txt

# 生成后：下载图片再量化校验
python3 scripts/verify_output.py --type mode_a \
  --image sheet_char_xxx_A_v1.jpeg \
  --json sheet_char_xxx_A_v1.verify.json
```

完整模板、字段规则、重试与降级、交付规范，全部在 [`SKILL.md`](SKILL.md)。

## 仓库结构

```
character-sheet-6grid/
├── SKILL.md                  # 唯一权威：模板 / 规格 / 门禁 / 重试 / 交付
├── VERSION                   # 7.0.0
├── scripts/
│   ├── selfcheck.py          # 包完整性自检
│   ├── preflight.py          # 生成前提示词预检
│   ├── verify_output.py      # 生成后量化校验
│   ├── validate_layout.py    # 模式A 兼容入口
│   └── selftest_templates.py # 六类模板可执行性自测
├── references/               # 附录：方法、案例、回归基线
├── assets/
│   ├── layout.png            # 模式A 布局示意
│   ├── layout_scene_prop_v7.png
│   └── standard-outputs/     # 标准成品图（视觉锚）
├── requirements.txt
├── Makefile
├── CONTRIBUTING.md
├── CHANGELOG.md
└── LICENSE
```

## 示例

### 模式A 六宫格布局

![模式A 六宫格布局](assets/layout.png)

### 场景卡 / 道具卡布局

![场景卡 / 道具卡布局](assets/layout_scene_prop_v7.png)

### 标准成品图（视觉锚，不是生成参考图）

| 模式A · 金羽古风 | 模式A · 蓝洛丽塔 |
|---|---|
| ![金羽](assets/standard-outputs/hex_golden_feather.jpeg) | ![蓝洛丽塔](assets/standard-outputs/hex_blue_lolita.jpeg) |

| 模式A · 粉公主 | 场景卡 · v5.5 |
|---|---|
| ![粉公主](assets/standard-outputs/hex_pink_princess.jpeg) | ![场景卡](assets/standard-outputs/scene_card_v55_example.jpeg) |

## 实测状态

| 测试 | 结果 |
|---|---|
| `selfcheck` | PASS，version 7.0.0 |
| 六类模板 `preflight` | 6/6 PASS（A 1326 / B 532 / 场景 356 / 道具 372 / 变体 54 / 细节 86） |
| 模式A 标准图 ×3 | 3/3 PASS |
| 场景标准图 | PASS + 2 MANUAL（分界 50.2%） |
| 20/80 场景负例 | FAIL（分界约 44%，偏离 50% 超过 3%） |
| 解压到独立目录再跑 | selfcheck + selftest + verify 全部 PASS |

## 已知边界

- **模式B 尚无实测成品与标准图**：模板通过 preflight，但未真实生成验证；首次通过后应补入 `assets/standard-outputs/` 并登记 `references/regression-cases.md`。
- **场景“是否拼接”机器测不出**：只能测 50% 分界与内容覆盖率；“无拼接缝、同一场景连续渲染”是 `MANUAL` 目检项。
- **暗背景 + 深灰线**会让灰度检测失效，走 `REVIEW` → 目测 → `--visual-confirm`，不得直接判 PASS。
- **三次不过必须显式降级**：模式A → 对称六格；模式B → 竖版叠放；场景 → 接受两半不完全对应；道具 → 背面可能简化。降级必须写入 `verify.json` 与交付说明。
- **模型可用性**：默认 `seedream_5.0_pro`；仅当不可用时用 `seedream_5.5`，并在交付标注“模型未认证”。

## 贡献

见 [`CONTRIBUTING.md`](CONTRIBUTING.md)。最低要求：

```bash
make check
```

即 `selfcheck` + `selftest_templates` 全 PASS。改模板必须同步改 `SKILL.md` 与对应脚本；不要在 references 里新增第二份完整模板。

## License

代码与文档采用 **MIT**，见 [`LICENSE`](LICENSE)。`assets/standard-outputs/` 中的示例图为 AI 生成，仅作视觉基准，不构成对任何第三方角色的复制或授权。

---

## English

A portable skill for AI model sheets: character six-grid (asymmetric 40/30 layout), close-up + three-view, scene 50/50 (axonometric top + eye-level front), prop, appearance variants, and detail close-ups.

It ships with deterministic gates: `selfcheck` (package integrity), `preflight` (prompt contract), `verify_output` (layout metrics), plus manual consistency checks. `SKILL.md` is the single source of truth; `references/` are appendices only.

Quick start: `pip install -r requirements.txt && python3 scripts/selfcheck.py`. See [`SKILL.md`](SKILL.md) for the full templates and workflow.
