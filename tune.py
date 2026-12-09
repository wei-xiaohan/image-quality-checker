"""在【调参集】上选二次模糊比值的阈值（reblur_ratio_threshold）。

用法：
    python tune.py --images test_images_tune
只用 01_ok（合格原图）和 02_blur（人为模糊）这两类图，
因为只有"模糊"这一项检测会用到这个阈值。
判定规则：blur_score < blur_threshold 并且 reblur_ratio > t，才判为模糊。
注意：这个脚本只能对调参集用。测试集不参与选阈值。
"""
import argparse
import json
import os

import cv2

from checks import read_image, blur_score, reblur_ratio


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--images", required=True, help="调参集的测试图文件夹")
    parser.add_argument("--config", default="config.json")
    args = parser.parse_args()

    with open(args.config, encoding="utf-8") as f:
        cfg = json.load(f)
    thr = cfg["blur_threshold"]
    side = cfg["blur_max_side"]

    ok, blur = [], []
    for name in sorted(os.listdir(args.images)):
        if name.startswith("01_ok"):
            group = ok
        elif name.startswith("02_blur"):
            group = blur
        else:
            continue
        img = read_image(os.path.join(args.images, name))
        if img is None:
            continue
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        group.append((name, blur_score(gray, side), reblur_ratio(gray, side)))

    if not ok or not blur:
        print("没有找到 01_ok 或 02_blur 开头的图片，请检查文件夹。")
        return

    print(f"合格图 {len(ok)} 张，人为模糊图 {len(blur)} 张，blur_threshold={thr}\n")
    print("合格图里 blur_score 低于阈值的（现在会被误报的）：")
    flagged = [x for x in ok if x[1] < thr]
    if not flagged:
        print("  无")
    for name, s, r in flagged:
        print(f"  {name}  blur_score={s:.1f}  reblur_ratio={r:.3f}")
    print(f"\n人为模糊图的 reblur_ratio 最小值：{min(r for _, _, r in blur):.3f}")
    print(f"合格图的 reblur_ratio 范围：{min(r for _, _, r in ok):.3f} ~ {max(r for _, _, r in ok):.3f}\n")

    print("t       误报(FP,合格被判模糊)  漏检(FN,模糊没抓到)")
    fp0 = sum(1 for _, s, _ in ok if s < thr)
    fn0 = sum(1 for _, s, _ in blur if not s < thr)
    print(f"不启用  {fp0:>6}                {fn0:>6}")
    for t in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        fp = sum(1 for _, s, r in ok if s < thr and r > t)
        fn = sum(1 for _, s, r in blur if not (s < thr and r > t))
        print(f"{t:<7} {fp:>6}                {fn:>6}")
    print("\n选一个让 FP 最少、FN 仍为 0 的 t（偏中间的，别贴着边缘），写进 config.json。")


if __name__ == "__main__":
    main()
