#!/usr/bin/env python3
"""生成后产物量化校验（PASS 才能交付）。

用法:
    python3 scripts/verify_output.py --type mode_a --image sheet.jpeg --json out.json
    python3 scripts/verify_output.py --type scene --image scene.jpeg --visual-confirm

判定:
    PASS   量化项达标
    FAIL   量化项超差，必须重出
    REVIEW 自动检测不可靠（暗背景/无明显分隔线），需裁剪目测后加 --visual-confirm 复跑

退出码: 0=PASS, 2=FAIL, 3=REVIEW
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

try:
    import numpy as np
except Exception:  # noqa: BLE001
    np = None

try:
    from PIL import Image
except Exception as e:  # noqa: BLE001
    print(f"Pillow 不可用: {e}")
    sys.exit(2)

MAX_SIDE = 800
ASPECT = {
    "mode_a": 2 / 3,
    "mode_b": 16 / 9,
    "scene": 2 / 3,
    "prop": 2 / 3,
}


class Gray:
    def __init__(self, path):
        im = Image.open(path).convert("L")
        w, h = im.size
        scale = MAX_SIDE / max(w, h)
        if scale < 1:
            im = im.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.LANCZOS)
        self.w, self.h = im.size
        self.arr = np.asarray(im, dtype=np.float32) if np is not None else None
        self.data = None if np is not None else list(im.getdata())
        border = max(2, int(min(self.w, self.h) * 0.03))
        if np is not None:
            edges = np.concatenate([
                self.arr[:border, :].ravel(), self.arr[-border:, :].ravel(),
                self.arr[:, :border].ravel(), self.arr[:, -border:].ravel(),
            ])
            self.bg = float(np.median(edges))
        else:
            edges = []
            for y in range(border):
                edges.extend(self.data[y * self.w:(y + 1) * self.w])
                edges.extend(self.data[(self.h - 1 - y) * self.w:(self.h - y) * self.w])
            for x in range(border):
                edges.extend(self.data[y * self.w + x] for y in range(self.h))
                edges.extend(self.data[y * self.w + (self.w - 1 - x)] for y in range(self.h))
            self.bg = float(statistics.median(edges))

    def col_median(self, x, y0=0.05, y1=0.95):
        a, b = int(self.h * y0), int(self.h * y1)
        if np is not None:
            return float(np.median(self.arr[a:b, x]))
        return float(statistics.median(self.data[y * self.w + x] for y in range(a, b)))

    def row_stats(self, y, x0, x1):
        if np is not None:
            vals = self.arr[y, x0:x1]
            return float(vals.mean()), float(vals.std())
        vals = self.data[y * self.w + x0: y * self.w + x1]
        mean = sum(vals) / len(vals)
        std = (sum((v - mean) ** 2 for v in vals) / len(vals)) ** 0.5
        return mean, std

    def ink_ratio(self, x0, x1, y0, y1):
        x0, x1 = max(0, x0), min(self.w, x1)
        y0, y1 = max(0, y0), min(self.h, y1)
        if x1 <= x0 or y1 <= y0:
            return 0.0
        if np is not None:
            block = self.arr[y0:y1, x0:x1]
            return float((np.abs(block - self.bg) > 12).mean())
        cnt = 0
        total = 0
        for y in range(y0, y1):
            base = y * self.w
            for x in range(x0, x1):
                total += 1
                if abs(self.data[base + x] - self.bg) > 12:
                    cnt += 1
        return cnt / max(1, total)


def detect_vlines(g, depth=1.5, max_width=4):
    """检测竖直分隔线：用局部突出度找窄峰，避免被大片内容区吞掉。"""
    meds = [g.col_median(x) for x in range(g.w)]
    dev = [abs(m - g.bg) for m in meds]
    peaks = []
    for x in range(2, g.w - 2):
        left = min(dev[max(0, x - 5):x]) if x > 0 else 0
        right = min(dev[x + 1:min(g.w, x + 6)])
        prom = dev[x] - max(left, right)
        if dev[x] >= 4 and prom >= 3:
            peaks.append((x, dev[x], prom))
    runs, cur = [], []
    for p in peaks:
        if not cur or p[0] <= cur[-1][0] + 1:
            cur.append(p)
        else:
            best = max(cur, key=lambda t: t[1])
            runs.append((best[0], best[1]))
            cur = [p]
    if cur:
        best = max(cur, key=lambda t: t[1])
        runs.append((best[0], best[1]))
    return runs


def detect_step(g, x0, x1, y0, y1, expected=None):
    """检测横向上半/下半的阶跃边界：上一行均匀、下一行明显变化。返回像素行号。"""
    prev_mean, prev_std = g.row_stats(int(g.h * y0), x0, x1)
    best = None
    for y in range(int(g.h * y0) + 1, int(g.h * y1)):
        mean, std = g.row_stats(y, x0, x1)
        grad = abs(mean - prev_mean)
        score = grad * (1.0 if prev_std < 12 else 0.3)
        if best is None or score > best[1]:
            best = (y, score)
        prev_mean, prev_std = mean, std
    if best is None or best[1] < 8:
        return None
    if expected is not None and abs(best[0] / g.h - expected) > 0.06:
        return None
    return best


def detect_boundary(g, y0, y1, x0, x1):
    """检测上下两半的分界行：用相邻行均值/内容占比的最大跳变，适配分隔线不可见的情况。"""
    rows = range(int(g.h * y0), int(g.h * y1))
    prev_mean = prev_ink = None
    best = None
    for y in rows:
        mean, _ = g.row_stats(y, x0, x1)
        ink = g.ink_ratio(x0, x1, y, y + 1)
        if prev_mean is not None:
            score = abs(mean - prev_mean) + 100 * abs(ink - prev_ink)
            if best is None or score > best[1]:
                best = ((y - 1 + y) / 2, score)
        prev_mean, prev_ink = mean, ink
    return best


def nearest(runs, target, tol):
    best = None
    for pos, score in runs:
        if abs(pos - target) <= tol:
            if best is None or score > best[1]:
                best = (pos, score)
    return best


def detect_hline(g, x0, x1, y0, y1, expected=None, strict_std=9.0, loose_std=16.0):
    for std_limit in (strict_std, loose_std):
        cands = []
        for y in range(int(g.h * y0), int(g.h * y1)):
            mean, std = g.row_stats(y, x0, x1)
            dev = abs(mean - g.bg)
            if std < std_limit and 0.8 <= dev <= 45:
                cands.append((y, dev, std))
        runs, start = [], None
        for y, dev, std in cands:
            if start is None:
                start = (y, dev)
                prev = y
            elif y == prev + 1:
                prev = y
            else:
                if prev - start[0] + 1 <= 6:
                    runs.append(((start[0] + prev) / 2, max(start[1], dev)))
                start = (y, dev)
                prev = y
        if start is not None and prev - start[0] + 1 <= 6:
            runs.append(((start[0] + prev) / 2, max(start[1], dev)))
        if runs:
            if expected is None:
                return max(runs, key=lambda r: r[1])
            best = None
            for pos, score in runs:
                if abs(pos / g.h - expected) <= 0.06:
                    if best is None or score > best[1]:
                        best = (pos, score)
            if best:
                return best
    return None


def fail(errors, msg):
    errors.append(msg)


def verify(g, card, visual_confirm):
    errors, warnings, notes, metrics = [], [], [], {}

    # 尺寸/比例
    aspect = g.w / g.h
    expected = ASPECT.get(card)
    if expected:
        metrics["aspect"] = round(aspect, 3)
        if abs(aspect - expected) / expected > 0.02:
            fail(errors, f"画布比例 {aspect:.3f} 偏离目标 {expected:.3f} 超过 2%")

    if card == "mode_a":
        vl = detect_vlines(g)
        metrics["vlines"] = [[round(p / g.w, 3), round(s, 1)] for p, s in vl]
        left_v = nearest(vl, g.w * 1 / 3, g.w * 0.04)
        right_v = nearest(vl, g.w * 2 / 3, g.w * 0.04)
        if left_v is None or right_v is None:
            notes.append("垂直分隔线未检出，需裁剪目测 1/3 与 2/3")
        else:
            metrics["vline_left_pct"] = round(left_v[0] / g.w * 100, 1)
            metrics["vline_right_pct"] = round(right_v[0] / g.w * 100, 1)

        left_h = detect_hline(g, 0, g.w // 3, 0.28, 0.52, expected=0.40) or detect_step(g, 0, g.w // 3, 0.28, 0.52, expected=0.40)
        mid_h = detect_hline(g, g.w // 3, 2 * g.w // 3, 0.28, 0.52, expected=0.40) or detect_step(g, g.w // 3, 2 * g.w // 3, 0.28, 0.52, expected=0.40)
        right_h = detect_hline(g, 2 * g.w // 3, g.w, 0.20, 0.42, expected=0.30) or detect_step(g, 2 * g.w // 3, g.w, 0.20, 0.42, expected=0.30)

        if left_h and mid_h:
            lp, mp = left_h[0] / g.h, mid_h[0] / g.h
            metrics["hline_left_pct"] = round(lp * 100, 1)
            metrics["hline_mid_pct"] = round(mp * 100, 1)
            if abs(lp - mp) > 0.03:
                fail(errors, f"左列与中列水平线未同高（{lp*100:.1f}% vs {mp*100:.1f}%）")
            if not (0.34 <= lp <= 0.48):
                fail(errors, f"左/中列水平线 {lp*100:.1f}% 超出 34%~48% 容差")
        else:
            notes.append("左/中列水平线未检出，需裁剪目测 40% 同高")

        if right_h:
            rp = right_h[0] / g.h
            metrics["hline_right_pct"] = round(rp * 100, 1)
            if not (0.24 <= rp <= 0.38):
                fail(errors, f"右列水平线 {rp*100:.1f}% 超出 24%~38% 容差")
            base = None
            if left_h:
                base = left_h[0] / g.h
            elif mid_h:
                base = mid_h[0] / g.h
            if base is not None and (base - rp) < 0.05:
                fail(errors, f"右列未明显高于左/中列（落差 {(base-rp)*100:.1f}% < 5%）")
        else:
            notes.append("右列水平线未检出，需裁剪目测 30%")

        # 上排撑满（空白带检测）
        cols = [(0, g.w // 3), (g.w // 3, 2 * g.w // 3), (2 * g.w // 3, g.w)]
        for i, (x0, x1) in enumerate(cols):
            line = (left_h if i < 2 else right_h)
            y_top = int((line[0] - 2)) if line else int(g.h * (0.38 if i < 2 else 0.28))
            ratio = g.ink_ratio(x0 + 4, x1 - 4, 4, max(5, y_top - 4))
            metrics[f"upper_ink_{i}"] = round(ratio, 3)
            if ratio < 0.08:
                fail(errors, f"第 {i+1} 个上排特写面板内容过少（ink={ratio:.3f}），疑似大面积留白")
            elif ratio < 0.15:
                warnings.append(f"第 {i+1} 个上排特写 ink={ratio:.3f} 偏空，目测是否撑满")
        notes.append("目测项：五项一致性（脸/身材/发型/衣物/动作）逐格核对")

    elif card == "mode_b":
        vl = detect_vlines(g, depth=3.0)
        metrics["vlines"] = [[round(p / g.w, 3), round(s, 1)] for p, s in vl]
        for target in (0.47, 0.647, 0.824):
            if any(abs(p / g.w - target) <= 0.03 for p, _ in vl):
                fail(errors, f"检测到竖直分割线（约 {target*100:.1f}%），规格要求无分割线无边框")

        right_avg = 0
        for i, (x0, x1) in enumerate([
            (0, int(g.w * 0.46)),
            (int(g.w * 0.48), int(g.w * 0.64)),
            (int(g.w * 0.65), int(g.w * 0.82)),
            (int(g.w * 0.83), g.w),
        ]):
            ratio = g.ink_ratio(x0, x1, 4, g.h - 4)
            metrics[f"band_ink_{i}"] = round(ratio, 3)
            if i == 0:
                if ratio < 0.08:
                    fail(errors, f"左区特写内容过少（ink={ratio:.3f}）")
                elif ratio < 0.15:
                    warnings.append(f"左区特写 ink={ratio:.3f} 偏空，目测是否撑满")
            else:
                right_avg += ratio
                if ratio < 0.03:
                    fail(errors, f"右侧第 {i} 区内容过少（ink={ratio:.3f}）")
        right_avg /= 3
        metrics["right_avg_ink"] = round(right_avg, 3)
        if metrics["band_ink_0"] < right_avg * 1.15:
            warnings.append("左区特写密度未明显高于右侧三区，目测特写是否足够大")
        notes.append("目测项：五项一致性（脸/身材/发型/衣物/动作）逐格核对")

    elif card in ("scene", "prop"):
        line = detect_hline(g, int(g.w * 0.03), int(g.w * 0.97), 0.44, 0.56, expected=0.50)
        if line:
            metrics["divider_source"] = "line"
            metrics["hline_pct"] = round(line[0] / g.h * 100, 1)
            if abs(line[0] / g.h - 0.5) > 0.02:
                fail(errors, f"水平分隔线 {line[0]/g.h*100:.1f}% 偏离 50% 超过 2%")
        else:
            boundary = detect_boundary(g, 0.43, 0.57, int(g.w * 0.03), int(g.w * 0.97))
            if boundary:
                metrics["divider_source"] = "boundary"
                metrics["hline_pct"] = round(boundary[0] / g.h * 100, 1)
                if abs(boundary[0] / g.h - 0.5) > 0.03:
                    fail(errors, f"上下分界 {boundary[0]/g.h*100:.1f}% 偏离 50% 超过 3%")
            else:
                notes.append("50% 分界未检出，需裁剪目测")

        top = g.ink_ratio(4, g.w - 4, 4, int(g.h * 0.48))
        bottom = g.ink_ratio(4, g.w - 4, int(g.h * 0.52), g.h - 4)
        metrics["top_ink"] = round(top, 3)
        metrics["bottom_ink"] = round(bottom, 3)
        if top < 0.02:
            fail(errors, f"上半内容过少（ink={top:.3f}），平面图可能空白")
        if bottom < 0.02:
            fail(errors, f"下半内容过少（ink={bottom:.3f}），正视图可能空白")
        if card == "scene":
            notes.append("目测项：俯视图是否轴测、两半锚点是否对应，机器无法判定")
            notes.append("目测项：是否存在拼接缝、上下是否为同一场景连续渲染")
        else:
            notes.append("目测项：两视角的属性、配色与关键部件是否一致")

    elif card in ("variant", "detail"):
        if min(g.w, g.h) < 512:
            fail(errors, f"图片过小 {g.w}x{g.h}，短边需 ≥512")
        notes.append("目测项：变体/细节卡仅做几何校验；内容一致性需逐项核对")

    blocking = [n for n in notes if not n.startswith("目测项")]

    if errors:
        status = "FAIL"
    elif blocking and not visual_confirm:
        status = "REVIEW"
    else:
        status = "PASS"

    return status, errors, warnings, notes, metrics


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--type", required=True,
                        choices=["mode_a", "mode_b", "scene", "prop", "variant", "detail"])
    parser.add_argument("--image", required=True)
    parser.add_argument("--json")
    parser.add_argument("--visual-confirm", action="store_true",
                        help="已裁剪目测确认 REVIEW 项后使用")
    args = parser.parse_args()

    path = Path(args.image)
    if not path.exists():
        print(f"[verify] FAIL  图片不存在: {path}")
        return 2

    g = Gray(path)
    status, errors, warnings, notes, metrics = verify(g, args.type, args.visual_confirm)

    report = {
        "card_type": args.type,
        "image": str(path),
        "size": [g.w, g.h],
        "background_gray": round(g.bg, 1),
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

    print(f"[verify:{args.type}] {status}  {g.w}x{g.h}  bg={g.bg:.1f}")
    for e in errors:
        print(f"  ERROR  {e}")
    for w in warnings:
        print(f"  WARN   {w}")
    for n in notes:
        if n.startswith("目测项"):
            print(f"  MANUAL {n.replace('目测项：', '', 1)}")
        else:
            print(f"  NOTE   {n}")
    if status == "PASS":
        if any(n.startswith("目测项") for n in notes) and not args.visual_confirm:
            print("  量化项通过；以上 MANUAL 项必须在交付前完成并写入 verify.json 备注。")
        else:
            print("  量化项通过，进入五项一致性核对。")
    elif status == "REVIEW":
        print("  自动检测不可靠：裁剪各格目测，确认后加 --visual-confirm 复跑。")

    return 0 if status == "PASS" else (2 if status == "FAIL" else 3)


if __name__ == "__main__":
    sys.exit(main())
