# Contributing

感谢参与。这个仓库的核心不是“加更多卡型”，而是**保持跨对话、跨实例的产物稳定**。改动前请先读 `SKILL.md` 与 `references/README.md`。

## 最低门禁

```bash
pip install -r requirements.txt
make check
```

必须 `selfcheck` + `selftest_templates` + 语法检查全 PASS。

## 硬规则

1. **模板只允许存在于 `SKILL.md` 第 3 节。** 不要在 `references/` 里新增第二份完整模板；附录只写方法、字段写法、案例。
2. **一个规格只写一处。** 画布尺寸、字段数、分隔线位置只在 `SKILL.md` 定义；其他地方用“见 SKILL.md 第 X 节”指回。
3. **废弃方向只能出现在“历史死路/禁止”章节**，且每条带“禁止/废弃/历史/已验证”标记；不得写成可执行指令。
4. **画质后缀不自动追加。** 禁止写死“8K/超高清/极致/masterpiece”；只有用户当次明确指定才加。
5. **版本号三处同步**：`VERSION`、`SKILL.md` 标题、全部 `references/*.md` 头部。`selfcheck` 会检查。
6. **不要提交水印参考图、受保护 IP 身份、密钥或 token。**

## 改模板时

同步检查：

- `scripts/preflight.py` 的 `REQUIRED[卡型]` 关键句是否仍匹配；
- `scripts/selftest_templates.py` 的样例字段是否覆盖新增字段；
- `scripts/verify_output.py` 的量化阈值是否需要调整；
- `references/regression-cases.md` 的基线数值是否仍成立。

## 加标准成品图

1. 必须来自真实生成，并通过 `verify_output`（PASS；有 `MANUAL` 项则已完成并记录）。
2. 尺寸：模式A / 场景 / 道具 1672×2508；模式B 2048×1152；细节 1024×1024。
3. 命名：`<卡型>_<名称>_example.jpeg`。
4. 更新 `assets/README.md` 与 `references/regression-cases.md` A1 的实测值。

## 加卡型

至少改五处：

1. `SKILL.md` 第 1 节路由 + 第 3 节模板 + 第 4 节流程；
2. `preflight.py` 的 `REQUIRED` / `NEGATION_TERMS`；
3. `selfcheck.py` 的 `REQUIRED_FILES` / `REQUIRED_SENTENCES`；
4. `selftest_templates.py` 的 `SECTIONS` / `SAMPLES`；
5. `verify_output.py` 的卡型分支与退出码。

## 提交

- 一个 PR 只做一件事；模板改动与脚本改动分开说明。
- PR 描述写清：改了什么、为什么、`make check` 结果、是否影响既有标准图。
- 贡献代码与文档默认按 MIT 许可合并。
