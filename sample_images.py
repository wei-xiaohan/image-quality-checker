r"""从大图片文件夹（如 VisDrone）随机抽 N 张到目标文件夹。

用法：
    # 测试集（原来的做法）
    python sample_images.py --src "C:\projects\datasets\VisDrone2019-DET-val\images" --dst my_photos --n 40
    # 调参集：换一个 seed，并排除测试集里已有的图，避免两边有同一张图
    python sample_images.py --src "C:\projects\datasets\VisDrone2019-DET-val\images" --dst my_photos_tune --n 40 --seed 1 --exclude my_photos

--seed 固定随机种子，保证每次抽到的是同一批（结果可复现）。
--exclude 可以写多个文件夹，里面已有的文件名不会再被抽到。
"""
import argparse
import os
import random
import shutil

from checks import IMAGE_EXTS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--src", required=True)
    parser.add_argument("--dst", default="my_photos")
    parser.add_argument("--n", type=int, default=40)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--exclude", nargs="*", default=[],
                        help="这些文件夹里已有的图片不再抽取")
    args = parser.parse_args()

    banned = set()
    for folder in args.exclude:
        if os.path.isdir(folder):
            banned.update(os.listdir(folder))
        else:
            print(f"警告：排除文件夹 {folder} 不存在，已忽略")

    files = sorted(f for f in os.listdir(args.src)
                   if os.path.splitext(f)[1].lower() in IMAGE_EXTS and f not in banned)
    if not files:
        print(f"{args.src} 里没有可抽取的图片，请检查路径。")
        return
    random.seed(args.seed)
    chosen = random.sample(files, min(args.n, len(files)))
    os.makedirs(args.dst, exist_ok=True)
    for name in chosen:
        shutil.copy(os.path.join(args.src, name), os.path.join(args.dst, name))
    print(f"已从 {len(files)} 张候选里抽取 {len(chosen)} 张到 {args.dst}/"
          f"（已排除 {len(banned)} 张）")


if __name__ == "__main__":
    main()
