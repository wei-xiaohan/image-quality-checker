"""把 checks.py 里的单项检测组合起来，对一个文件夹做完整分析。"""
import os
import cv2

from checks import (IMAGE_EXTS, read_image, blur_score, reblur_ratio,
                    exposure_stats, dhash, hamming)


def list_images(folder):
    """递归列出文件夹里所有图片，按路径排序（保证每次结果顺序一致）。"""
    paths = []
    for root, _, files in os.walk(folder):
        for name in files:
            if os.path.splitext(name)[1].lower() in IMAGE_EXTS:
                paths.append(os.path.join(root, name))
    return sorted(paths)


def analyze_one(path, cfg):
    """分析单张图片，返回一个字典（一行结果）。"""
    row = {
        "path": path,
        "filename": os.path.basename(path),
        "size_kb": round(os.path.getsize(path) / 1024, 1),
        "width": "", "height": "",
        "blur_score": "", "reblur_ratio": "", "mean_brightness": "",
        "overexposed_ratio": "", "underexposed_ratio": "",
        "hash": None,
        "issues": [],
    }
    img = read_image(path)
    if img is None:
        row["issues"].append("损坏或无法读取")
        return row

    h, w = img.shape[:2]
    row["width"], row["height"] = w, h
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 1) 分辨率
    if w < cfg["min_width"] or h < cfg["min_height"]:
        row["issues"].append("分辨率过低")

    # 2) 清晰度
    score = blur_score(gray, cfg["blur_max_side"])
    ratio = reblur_ratio(gray, cfg["blur_max_side"])
    row["blur_score"] = round(score, 1)
    row["reblur_ratio"] = round(ratio, 3)
    # 判定规则：清晰度分数低于阈值，并且（若启用二次模糊比值）比值也高于阈值，才算模糊。
    # reblur_ratio_threshold 为空（null）时不启用，行为和原来完全一样。
    ratio_thr = cfg.get("reblur_ratio_threshold")
    if score < cfg["blur_threshold"] and (ratio_thr is None or ratio > ratio_thr):
        row["issues"].append("模糊")

    # 3) 曝光
    mean, over, under = exposure_stats(gray)
    row["mean_brightness"] = round(mean, 1)
    row["overexposed_ratio"] = round(over, 3)
    row["underexposed_ratio"] = round(under, 3)
    if mean < cfg["dark_mean_threshold"] or under > cfg["underexposed_ratio_threshold"]:
        row["issues"].append("欠曝/过暗")
    if mean > cfg["bright_mean_threshold"] or over > cfg["overexposed_ratio_threshold"]:
        row["issues"].append("过曝/过亮")

    # 4) 哈希（重复检测在 analyze_folder 里统一做）
    row["hash"] = dhash(gray)
    return row


def mark_duplicates(rows, cfg):
    """给重复/近似重复的图片加标记。

    按顺序遍历：每张图和"它前面已经出现过的图"比较，
    汉明距离 <= 阈值就认为是重复，标记为后出现的那一张。
    """
    seen = []  # [(filename, hash)]
    for row in rows:
        if row["hash"] is None:
            continue
        for name, h in seen:
            if hamming(row["hash"], h) <= cfg["duplicate_hamming_threshold"]:
                row["issues"].append(f"重复（与 {name} 相似）")
                break
        seen.append((row["filename"], row["hash"]))


def analyze_folder(folder, cfg):
    """分析整个文件夹，返回结果列表。"""
    rows = [analyze_one(p, cfg) for p in list_images(folder)]
    mark_duplicates(rows, cfg)
    for row in rows:
        row["status"] = "ABNORMAL" if row["issues"] else "OK"
        row["issues_text"] = "；".join(row["issues"])
    return rows
