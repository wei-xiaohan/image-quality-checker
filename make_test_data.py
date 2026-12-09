"""从一批"合格"照片自动生成带问题的测试图，并写好 labels.csv。

用法：
    python make_test_data.py --src my_photos --dst test_images
    python make_test_data.py --src my_photos_tune --dst test_images_tune --labels labels_tune.csv
（--labels 指定标注文件的名字，默认 labels.csv；调参集用单独的名字，避免覆盖测试集的标注）
src 里放你手机拍的、你确认质量合格的照片（建议 15 张以上，场景尽量不同）。
会生成：原图(ok)、模糊、过暗、过亮、重复、损坏 五类问题图(bad)。

注意：这是"合成的"问题图，适合快速验证流程。
简历上写准确率时，请同时加入你真实拍摄的模糊/过暗/连拍照片并人工标注。
"""
import argparse
import csv
import os
import shutil

import cv2
import numpy as np

from checks import IMAGE_EXTS, read_image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--src", required=True)
    parser.add_argument("--dst", default="test_images")
    parser.add_argument("--labels", default="labels.csv")
    args = parser.parse_args()

    os.makedirs(args.dst, exist_ok=True)
    labels = []

    files = sorted(f for f in os.listdir(args.src)
                   if os.path.splitext(f)[1].lower() in IMAGE_EXTS)
    for name in files:
        stem = os.path.splitext(name)[0]
        src_path = os.path.join(args.src, name)
        img = read_image(src_path)
        if img is None:
            continue

        # 文件名前缀 01~06 保证排序时原图排在前面，
        # 这样重复检测会把"后出现的副本"标记为重复，而不是原图。
        def save(prefix, image, label):
            out = f"{prefix}_{stem}.jpg"
            cv2.imencode(".jpg", image)[1].tofile(os.path.join(args.dst, out))
            labels.append((out, label))

        save("01_ok", img, "ok")
        save("02_blur", cv2.GaussianBlur(img, (31, 31), 10), "bad")
        save("03_dark", cv2.convertScaleAbs(img, alpha=0.25, beta=0), "bad")
        save("04_bright", cv2.convertScaleAbs(img, alpha=1.3, beta=110), "bad")
        save("05_dup", img, "bad")

        # 损坏文件：只写前 200 个字节，解码会失败
        raw = np.fromfile(src_path, dtype=np.uint8)[:200]
        out = f"06_corrupt_{stem}.jpg"
        raw.tofile(os.path.join(args.dst, out))
        labels.append((out, "bad"))

    with open(args.labels, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["filename", "label"])
        w.writerows(labels)
    print(f"已生成 {len(labels)} 张测试图到 {args.dst}/，标注写入 {args.labels}")


if __name__ == "__main__":
    main()
