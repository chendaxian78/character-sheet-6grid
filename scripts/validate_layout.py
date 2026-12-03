#!/usr/bin/env python3
"""兼容入口：校验角色六宫格（模式A）布局。

用法:
    python3 scripts/validate_layout.py <图片路径> [--json out.json] [--visual-confirm]

等价于:
    python3 scripts/verify_output.py --type mode_a --image <图片路径>
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_output import Gray, verify  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image")
    parser.add_argument("--json")
    parser.add_argument("--visual-confirm", action="store_true")
    args = parser.parse_args()

    path = Path(args.image)
    if not path.exists():
        print(f"[validate_layout] FAIL  图片不存在: {path}")
        return 2

    g = Gray(path)
    status, errors, warnings, notes, metrics = verify(g, "mode_a", args.visual_confirm)

    report = {
        "card_type": "mode_a",
        "image": str(path),
        "size": [g.w, g.h],
        "status": status,
        "metrics": metrics,
        "errors": errors,
        "warnings": warnings,
        "manual_checks": [n.replace("目测项：", "", 1) for n in notes if n.startswith("目测项")],
        "notes": [n for n in notes if not n.startswith("目测项")],
        "visual_confirmed": bool(args.visual_confirm),
    }
    if args.json:
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[validate_layout] {status}  {g.w}x{g.h}  bg={g.bg:.1f}")
    for e in errors:
        print(f"  ERROR  {e}")
    for w in warnings:
        print(f"  WARN   {w}")
    for n in notes:
        if n.startswith("目测项"):
            print(f"  MANUAL {n.replace('目测项：', '', 1)}")
        else:
            print(f"  NOTE   {n}")

    return 0 if status == "PASS" else (2 if status == "FAIL" else 3)


if __name__ == "__main__":
    sys.exit(main())
