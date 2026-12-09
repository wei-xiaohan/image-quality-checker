"""用人工标注评估工具的准确率，并列出判错的图片，方便调阈值。

labels.csv 格式（两列，表头必须是 filename,label）：
    filename,label
    IMG_001.jpg,ok
    IMG_002.jpg,bad
ok = 这张图质量合格；bad = 这张图有问题（模糊/过暗/过亮/重复/损坏）。

用法：
    python evaluate.py --results report/results.csv --labels labels.csv
"""
import argparse
import csv


def load_labels(path):
    with open(path, encoding="utf-8-sig") as f:
        return {r["filename"]: r["label"].strip().lower() for r in csv.DictReader(f)}


def load_predictions(path):
    with open(path, encoding="utf-8-sig") as f:
        return {r["filename"]: ("bad" if r["status"] == "ABNORMAL" else "ok")
                for r in csv.DictReader(f)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", default="report/results.csv")
    parser.add_argument("--labels", default="labels.csv")
    args = parser.parse_args()

    labels = load_labels(args.labels)
    preds = load_predictions(args.results)

    tp = fp = tn = fn = 0   # 以 "bad"（有问题）为正类
    wrong = []
    for name, truth in labels.items():
        if name not in preds:
            print(f"警告：结果里没有 {name}，已跳过")
            continue
        pred = preds[name]
        if truth == "bad" and pred == "bad":
            tp += 1
        elif truth == "ok" and pred == "bad":
            fp += 1
            wrong.append((name, "误报：本来合格，被判有问题"))
        elif truth == "ok" and pred == "ok":
            tn += 1
        else:
            fn += 1
            wrong.append((name, "漏检：本来有问题，被判合格"))

    total = tp + fp + tn + fn
    if total == 0:
        print("没有可评估的样本。")
        return
    acc = (tp + tn) / total
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0

    print(f"样本数 {total}：准确率 {acc:.1%}，精确率 {precision:.1%}，召回率 {recall:.1%}")
    print(f"TP={tp} FP={fp} TN={tn} FN={fn}")
    if wrong:
        print("\n判错的图片（用来调阈值）：")
        for name, why in wrong:
            print(f"  {name}  {why}")


if __name__ == "__main__":
    main()
