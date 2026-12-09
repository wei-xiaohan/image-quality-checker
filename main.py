"""命令行入口。

用法：
    python main.py --input test_images --output report
会在 report/ 下生成 results.csv 和 report.html。
"""
import argparse
import json
import os

from analyzer import analyze_folder
from report import write_csv, write_html


def main():
    parser = argparse.ArgumentParser(description="批量图像质量核验工具")
    parser.add_argument("--input", required=True, help="图片文件夹")
    parser.add_argument("--output", default="report", help="报告输出文件夹")
    parser.add_argument("--config", default="config.json", help="阈值配置文件")
    args = parser.parse_args()

    with open(args.config, encoding="utf-8") as f:
        cfg = json.load(f)

    rows = analyze_folder(args.input, cfg)
    if not rows:
        print(f"在 {args.input} 里没有找到图片。")
        return

    os.makedirs(args.output, exist_ok=True)
    write_csv(rows, os.path.join(args.output, "results.csv"))
    write_html(rows, os.path.join(args.output, "report.html"), cfg)

    abnormal = sum(1 for r in rows if r["status"] == "ABNORMAL")
    print(f"共 {len(rows)} 张，异常 {abnormal} 张。报告已保存到 {args.output}/")


if __name__ == "__main__":
    main()
