#!/usr/bin/env python3
"""生成前提示词预检（PASS 才能提交生成）。

用法:
    python3 scripts/preflight.py --type mode_a --prompt-file prompt.txt --json out.json
    python3 scripts/preflight.py --type scene --text "……"
    cat prompt.txt | python3 scripts/preflight.py --type mode_b

检查:
  1. 占位符残留（【】）
  2. 卡型关键结构句
  3. 禁用方向（证件照/锁骨/九宫格/拼接/裁剪/正俯视）
  4. 提示词长度 ≤ max-length
  5. 画质后缀（默认禁止，需显式 --quality-suffix-approved）
  6. 性别字段残留

退出码: 0=PASS, 1=FAIL
"""
import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED = {
    "mode_a": [
        ("左中列同高句", "左列水平分隔线与中列水平分隔线严格在同一高度"),
        ("右列更高句", "右列水平分隔线明显更高"),
        ("禁止对齐句", "禁止中列水平分隔线与右列水平分隔线对齐"),
        ("撑满句", "撑满"),
        ("截断句", "下巴下方"),
        ("下巴不可见句", "下巴不可见"),
        ("无面部特征句", "不出现嘴唇"),
        ("长发方向句", "发尾垂落于身体前方胸前一侧"),
    ],
    "mode_b": [
        ("左区半宽句", "左侧第一区占约一半宽度"),
        ("右三区等宽句", "右侧三区等宽"),
        ("无分割线句", "无分割线无边框"),
        ("四区同高句", "四区同高"),
    ],
    "scene": [
        ("上下均分句", "上下均分"),
        ("水平分隔句", "纤细浅灰水平线"),
        ("同一场景句", "同一场景"),
        ("布局对应句", "严格对应"),
        ("轴测俯视句", "轴测俯视"),
        ("中轴对称句", "严格中轴对称"),
        ("材质色板句", "材质色板"),
        ("锚点句", "核心结构锚点"),
    ],
    "prop": [
        ("上下二等分句", "上下二等分"),
        ("同一道具句", "同一道具"),
    ],
    "variant": [
        ("锚定句", "同一角色同一套服装同一发型"),
        ("仅改状态点句", "其余一切不变"),
    ],
    "detail": [
        ("纯物句", "无手无人物"),
        ("同机位句", "同机位同光源"),
    ],
}

QUALITY_WORDS = ["8k", "超高清", "masterpiece", "best quality"]
NEGATIONS = ("不", "禁止", "禁用", "不得", "勿")
NEGATION_TERMS = {
    "mode_a": [
        ("证件照式构图", "会带出大面积留白"),
        ("锁骨上方", "会画成砍头残躯"),
        ("锁骨高度", "会画成砍头残躯"),
        ("锁骨处", "会画成砍头残躯"),
    ],
    "mode_b": [
        ("证件照式构图", "会带出大面积留白"),
    ],
    "scene": [
        ("九宫格", "已废弃方向，禁止九宫格"),
        ("两步拼接", "已废弃方向，禁止拼接"),
        ("PIL 拼接", "已废弃方向，禁止拼接"),
        ("裁剪母版", "已废弃方向，禁止裁切"),
        ("从正上方垂直俯视", "模型画不出真俯视，改轴测俯视图"),
        ("后面视角", "已废弃的三视角口径"),
    ],
    "prop": [
        ("九宫格", "道具卡不使用九宫格"),
    ],
}


def find_placeholders(text):
    full = re.findall(r"【[^】]*】", text)
    stray = re.findall(r"[【】]", re.sub(r"【[^】]*】", "", text))
    return full + stray


def contains_unnegated(text, term):
    for line in text.splitlines():
        idx = line.find(term)
        while idx != -1:
            window = line[max(0, idx - 12): idx + len(term) + 12]
            if not any(n in window for n in NEGATIONS):
                return True
            idx = line.find(term, idx + 1)
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--type", required=True,
                        choices=["mode_a", "mode_b", "scene", "prop", "variant", "detail"])
    parser.add_argument("--prompt-file")
    parser.add_argument("--text")
    parser.add_argument("--max-length", type=int, default=2000)
    parser.add_argument("--gender", default=None, help="男性/女性/其他；用于检查残留")
    parser.add_argument("--quality-suffix-approved", action="store_true")
    parser.add_argument("--json")
    args = parser.parse_args()

    if args.prompt_file:
        text = Path(args.prompt_file).read_text(encoding="utf-8")
    elif args.text:
        text = args.text
    else:
        text = sys.stdin.read()

    errors, warnings = [], []
    card = args.type

    # 1. 占位符
    placeholders = find_placeholders(text)
    if placeholders:
        unique = sorted(set(placeholders))
        errors.append(f"占位符残留 {len(placeholders)} 处: {unique[:10]}")

    # 2. 关键句
    found = []
    for name, sentence in REQUIRED[card]:
        if sentence in text:
            found.append(name)
        else:
            errors.append(f"缺少{name}: 「{sentence}」")

    # 3. 禁用方向
    for term, why in NEGATION_TERMS.get(card, []):
        if contains_unnegated(text, term):
            errors.append(f"出现禁用表述「{term}」: {why}")

    # 4. 长度
    length = len(text)
    if length > args.max_length:
        errors.append(f"提示词 {length} 字符 > 上限 {args.max_length}（先删装饰词，不得删结构句）")

    # 5. 画质后缀
    lowered = text.lower()
    hit_quality = [w for w in QUALITY_WORDS if w in lowered]
    if hit_quality and not args.quality_suffix_approved:
        errors.append(f"出现固定画质后缀 {hit_quality}；仅当用户当次明确指定时，才加 --quality-suffix-approved")

    # 6. 性别
    if args.gender in ("男性", "男") and "女性" in text:
        errors.append("性别为男性，但提示词中仍出现「女性」")
    if args.gender in ("女性", "女") and "男性" in text:
        warnings.append("性别为女性，但提示词中出现「男性」，请确认是描述还是残留")
    if args.gender is None and "女性" in text and "男性" in text:
        warnings.append("未声明 --gender，且提示词同时出现男/女，请确认性别字段")

    status = "PASS" if not errors else "FAIL"
    report = {
        "card_type": card,
        "status": status,
        "length": length,
        "max_length": args.max_length,
        "required_found": found,
        "errors": errors,
        "warnings": warnings,
    }

    if args.json:
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[preflight:{card}] {status}  length={length}/{args.max_length}")
    for e in errors:
        print(f"  ERROR  {e}")
    for w in warnings:
        print(f"  WARN   {w}")
    if status == "PASS":
        print(f"  关键句 {len(found)}/{len(REQUIRED[card])} 全在，可提交生成。")

    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
