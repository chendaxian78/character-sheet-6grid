#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""模板可执行性自测：抽取 SKILL.md 六类模板，填样例字段，跑 preflight。

用途：升级技能后验证“模板本身能被 preflight 接受”，防止模板缺关键句或超长。
不用于日常生成；日常生成仍走 preflight 对实际 prompt 预检。

用法：
  python3 scripts/selftest_templates.py [--keep]
退出码：0 全过；1 有失败。
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "SKILL.md"
PREFLIGHT = ROOT / "scripts" / "preflight.py"

SECTIONS = {
    "mode_a": ("### 3.1", "### 3.2"),
    "mode_b": ("### 3.2", "### 3.3"),
    "scene": ("### 3.3", "### 3.4"),
    "prop": ("### 3.4", "### 3.5"),
    "variant": ("### 3.5", "### 3.6"),
    "detail": ("### 3.6", "## 4."),
}

SAMPLES = {
    "mode_a": {
        "【风格】": "仙侠古风", "【性别】": "女性",
        "【发型描述】": "墨黑及腰长发，霜银发冠束高马尾，鬓边两缕垂发",
        "【发型背面描述】": "高马尾束发与及腰长发自背部垂落",
        "【头身比】": "九头身", "【百分比】": "三分之二",
        "【体型描述】": "沙漏型身材，腰臀比约0.7",
        "【局部细节描述】": "腰线紧致内收，臀线浑圆上翘，小腿纤细修长",
        "【服装与配色描述】": "月白交领广袖长裙，银丝云纹暗绣，黛青渐变裙摆至脚踝，朱砂宫绦束腰",
        "【鞋履】": "月白云纹绣花鞋",
    },
    "mode_b": {
        "【年龄区间】": "20-25", "【性别】": "女性", "【角色身份】": "仙门执剑弟子",
        "【面容气质词】": "清冷", "【面容特征】": "窄鹅蛋脸，眉峰平直",
        "【眼神气质】": "平静", "【肌肤质感】": "瓷白细腻",
        "【发型描述】": "乌黑及腰长发，银质小冠", "【五官细节】": "杏眼、鼻梁挺直",
        "【发饰】": "银质小冠", "【妆容】": "素妆",
        "【服装完整描述】": "月白交领广袖长裙，黛青裙摆", "【配饰位置】": "腰间玉佩",
        "【服装侧面细节】": "广袖垂坠", "【发型全貌】": "及腰长发披散",
        "【服装背面细节】": "背部云纹暗绣",
    },
    "scene": {
        "【场景类型】": "云端仙宫",
        "【空间布局描述】": "最前长方形倒影水池，中段汉白玉台阶广场，广场正北圆形月洞门，门后云海主殿；左右对称，左红枫右白花",
        "【核心结构锚点】": "月洞门、重檐主殿、倒影水池、两侧楼阁",
        "【主视图描述】": "从中轴正前方看广场，近景水池倒影，中景月洞门，远景云海主殿",
        "【材质色板】": "汉白玉、朱红木构、鎏金、深蓝瓦、暖黄灯笼、红枫、白花、靛蓝天",
    },
    "prop": {
        "【道具类型】": "古风长剑", "【道具描述】": "青锋剑刃、鎏金护手、墨色剑柄缠绳",
        "【方向】": "水平横放",
    },
    "variant": {"【状态点描述】": "右颧骨一道陈旧疤痕，约3厘米，色浅、边缘平滑"},
    "detail": {"【物体】": "衣袖", "【细节描述】": "袖口刺绣缠枝莲纹，金色丝线，线迹密度与主图一致"},
}


def extract(section: str, end: str) -> str:
    text = SKILL.read_text(encoding="utf-8")
    i = text.index(section)
    j = text.index(end, i)
    block = re.search(r"```\n(.*?)\n```", text[i:j], re.S)
    if not block:
        raise RuntimeError(f"{section} 未找到代码块")
    return block.group(1)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--keep", action="store_true", help="保留生成的 prompt 文件")
    args = parser.parse_args()
    if not PREFLIGHT.exists():
        print("[selftest] FAIL  缺少 scripts/preflight.py")
        return 1

    outdir = Path(tempfile.mkdtemp(prefix="sheet_templates_")) if not args.keep else ROOT / "build" / "selftest"
    outdir.mkdir(parents=True, exist_ok=True)
    ok = True
    for card, (start, end) in SECTIONS.items():
        prompt = extract(start, end)
        for key, value in SAMPLES[card].items():
            prompt = prompt.replace(key, value)
        if "【" in prompt:
            print(f"[{card}] FAIL  仍有未替换占位符")
            ok = False
            continue
        path = outdir / f"prompt_{card}.txt"
        path.write_text(prompt, encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(PREFLIGHT), "--type", card, "--prompt-file", str(path)],
            capture_output=True, text=True,
        )
        first = (result.stdout.strip().splitlines() or [""])[0]
        print(f"[{card}] len={len(prompt)}  {first}")
        if result.returncode != 0:
            for line in result.stdout.strip().splitlines()[1:]:
                print(f"    {line.strip()}")
            ok = False

    print(f"\n[selftest] {'PASS' if ok else 'FAIL'}  输出目录: {outdir}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
