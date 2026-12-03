# Changelog

## v7.0.0 — 稳定性重构

目标：换对话、换实例、换环境，产物规格一致。

- `SKILL.md` 定为唯一权威源；references 改为附录，不再复制完整模板。
- 新增“最小执行清单”和首次执行协议：每个新会话先跑 `selfcheck.py`。
- 新增三道确定性门禁：
  - `selfcheck.py`：文件齐全、版本一致、模板关键句、废弃口径、标准图尺寸；
  - `preflight.py`：占位符、关键句、禁用方向、长度 ≤2000、画质后缀、性别残留；
  - `verify_output.py`：比例、分隔线、四区宽度、上下 50/50、内容覆盖率；
  - `selftest_templates.py`：六类模板填样例字段后可执行性自测。
- 统一画布：模式A / 场景 / 道具 1672×2508；模式B 2048×1152；细节 1024×1024。
- 统一字段数：模式A 10、模式B 16、场景 5、道具 3。
- 删除模式B 模板尾部的固定“极致超高清”后缀；个人画质后缀仅按当次用户指定。
- 场景卡补“核心结构锚点”并重复点名；明确机位为“俯视图中轴正前方、平视正对主立面”。
- 新增 `meta.json` 复现凭据：完整 prompt、字段、模型、尺寸、尝试次数、锚点 URL。
- 新增下游锚定规范：角色/场景/道具定稿后一律 `image_edit` 引用锚图，禁止纯文字重画。
- 重写 `professor-pack.md`、`pitfalls.md`、`full-workflow.md`、`prompt-template.md`、`character_sheet_alt_layout.md`、`appearance_variant_detail.md`、`regression-cases.md`；新增 `references/README.md`、`assets/README.md`。
- 重绘 `assets/layout.png`（模式A v7.0）与 `assets/layout_scene_prop_v7.png`（场景/道具 50/50）。
- `verify_output` 支持 `PASS + MANUAL` 语义：几何通过不等于可交付。

已知边界：

- 模式B 尚无实测成品与标准图，首次通过后补入。
- 场景“是否拼接”机器测不出，属于 `MANUAL` 目检项。
- 暗背景 + 深灰线走 `REVIEW` → 目测 → `--visual-confirm`。

## v6.1 — 扩展卡型

- 新增模式B“特写+三视图”（16:9）。
- 新增外观状态变体卡、细节特写卡。
- 性别字段化，替代全文替换“女性”。

## v2.9 — 模式A 定稿

- 角色六宫格定为不规则布局：左/中 40% 同高，右 30%。
- 加入相对关系句、撑满、无头三重否定、长发指方向等模型行为规则。
