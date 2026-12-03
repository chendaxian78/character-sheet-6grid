#!/usr/bin/env python3
"""技能包完整性自检（每个新会话第一步）。

用法:
    python3 scripts/selfcheck.py [--json out.json] [--quiet]

检查项:
  1. 必需文件齐全（SKILL.md / 脚本 / 标准成品图 / VERSION）
  2. 版本号一致（VERSION 与 SKILL.md）
  3. 模板关键结构句存在（四类卡型）
  4. 废弃/矛盾口径未以“可执行指令”形式残留
  5. 标准成品图可读、尺寸合理

退出码: 0=PASS, 1=FAIL
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = [
    "SKILL.md",
    "VERSION",
    "scripts/selfcheck.py",
    "scripts/preflight.py",
    "scripts/verify_output.py",
    "scripts/validate_layout.py",
    "scripts/selftest_templates.py",
    "assets/standard-outputs/hex_golden_feather.jpeg",
    "assets/standard-outputs/scene_card_v55_example.jpeg",
    "references/README.md",
    "references/professor-pack.md",
    "references/pitfalls.md",
    "references/full-workflow.md",
    "references/prompt-template.md",
    "assets/README.md",
]

# 已废弃方向：只允许出现在“历史/禁止/废弃”语境，禁止作为可执行指令
STALE_TERMS = [
    "上中下三等分",
    "九宫格",
    "两步拼接",
    "PIL 拼接",
    "顶部平面图20%",
    "顶部平面图 20%",
    "从正上方垂直俯视",
    "后面视角",
    "9 字段",
    "极致超高清",
]
ALLOW_MARKERS = (
    "历史", "废弃", "禁止", "禁用", "死路", "DEPRECATED", "deprecated",
    "不得", "旧", "错误方向", "已验证", "不采用", "错误", "反例", "取消",
)
STALE_REGEXES = [
    (re.compile(r"全文搜[^\n]{0,8}女性"), "旧性别替换法（应改为【性别】字段）"),
    (re.compile(r"场景[^\n]{0,14}3 字段"), "旧场景卡字段数（应为 5 字段）"),
]

REQUIRED_SENTENCES = {
    "mode_a": [
        "左列水平分隔线与中列水平分隔线严格在同一高度",
        "右列水平分隔线明显更高",
        "禁止中列水平分隔线与右列水平分隔线对齐",
        "下巴下方",
        "下巴不可见",
        "不出现嘴唇",
        "发尾垂落于身体前方胸前一侧",
        "撑满",
    ],
    "mode_b": [
        "左侧第一区占约一半宽度",
        "右侧三区等宽",
        "无分割线无边框",
        "四区同高",
    ],
    "scene": [
        "上下均分",
        "纤细浅灰水平线",
        "同一场景",
        "严格对应",
        "轴测俯视",
        "严格中轴对称",
        "材质色板",
        "核心结构锚点",
    ],
    "prop": [
        "上下二等分",
        "同一道具",
    ],
}


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def check_version(errors):
    version_path = ROOT / "VERSION"
    if not version_path.exists():
        errors.append("缺少 VERSION 文件")
        return None
    version = read_text(version_path).strip()
    skill = read_text(ROOT / "SKILL.md") if (ROOT / "SKILL.md").exists() else ""
    if f"v{version}" not in skill:
        errors.append(f"SKILL.md 未声明当前版本 v{version}")
    return version


def check_files(errors):
    for rel in REQUIRED_FILES:
        if not (ROOT / rel).exists():
            errors.append(f"缺少必需文件: {rel}")


def check_stale_terms(errors, warnings):
    md_files = [ROOT / "SKILL.md"] + sorted((ROOT / "references").glob("*.md"))
    for path in md_files:
        if not path.exists():
            continue
        section_allow = False
        for lineno, line in enumerate(read_text(path).splitlines(), 1):
            # 章节级白名单：历史/禁止/废弃类章节内的条目均视为“已隔离”
            if line.lstrip().startswith("#"):
                section_allow = any(marker in line for marker in ALLOW_MARKERS)
            hit = None
            for term in STALE_TERMS:
                if term in line:
                    hit = term
                    break
            if hit is None:
                for regex, desc in STALE_REGEXES:
                    if regex.search(line):
                        hit = desc
                        break
            if hit is None:
                continue
            if section_allow or any(marker in line for marker in ALLOW_MARKERS):
                continue
            errors.append(f"{path.relative_to(ROOT)}:{lineno} 废弃口径未隔离: {hit}")


def check_required_sentences(errors):
    skill = read_text(ROOT / "SKILL.md")
    for card, sentences in REQUIRED_SENTENCES.items():
        for sentence in sentences:
            if sentence not in skill:
                errors.append(f"SKILL.md 缺少 {card} 关键句: {sentence}")


def check_reference_versions(errors, version):
    for path in sorted((ROOT / "references").glob("*.md")):
        head = "\n".join(read_text(path).splitlines()[:5])
        if f"v{version}" not in head:
            errors.append(f"{path.relative_to(ROOT)} 头部未声明当前版本 v{version}")


def check_assets(errors, warnings):
    try:
        from PIL import Image
    except Exception as e:  # noqa: BLE001
        warnings.append(f"Pillow 不可用，跳过图片尺寸检查: {e}")
        return
    for rel in [
        "assets/standard-outputs/hex_golden_feather.jpeg",
        "assets/standard-outputs/scene_card_v55_example.jpeg",
    ]:
        path = ROOT / rel
        if not path.exists():
            continue
        try:
            with Image.open(path) as im:
                w, h = im.size
            if min(w, h) < 512:
                errors.append(f"{rel} 尺寸过小: {w}x{h}")
        except Exception as e:  # noqa: BLE001
            errors.append(f"{rel} 无法读取: {e}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", default=None)
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    errors, warnings = [], []
    version = check_version(errors)
    check_files(errors)
    check_stale_terms(errors, warnings)
    check_required_sentences(errors)
    if version:
        check_reference_versions(errors, version)
    check_assets(errors, warnings)

    status = "PASS" if not errors else "FAIL"
    report = {
        "skill": "character-sheet-6grid",
        "version": version,
        "status": status,
        "errors": errors,
        "warnings": warnings,
        "checked_root": str(ROOT),
    }

    if args.json:
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    if not args.quiet:
        print(f"[selfcheck] {status}  version={version}  root={ROOT}")
        for e in errors:
            print(f"  ERROR  {e}")
        for w in warnings:
            print(f"  WARN   {w}")
        if status == "PASS":
            print("  包完整，可进入卡型路由。")

    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
