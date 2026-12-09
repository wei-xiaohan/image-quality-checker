"""把分析结果写成 CSV 和 HTML 报告。"""
import base64
import csv
import html
import os

import cv2

from checks import read_image

CSV_COLUMNS = [
    "filename", "status", "issues_text", "width", "height", "size_kb",
    "blur_score", "mean_brightness", "overexposed_ratio", "underexposed_ratio",
]


def write_csv(rows, out_path):
    """写 CSV。用 utf-8-sig 编码，Excel 直接打开中文不会乱码。"""
    with open(out_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def thumbnail_data_uri(path, max_side=160):
    """生成缩略图并转成 base64，这样 HTML 是单文件，拷到哪都能看。"""
    img = read_image(path)
    if img is None:
        return ""
    h, w = img.shape[:2]
    scale = max_side / max(h, w)
    if scale < 1:
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 80])
    if not ok:
        return ""
    return "data:image/jpeg;base64," + base64.b64encode(buf).decode("ascii")


def write_html(rows, out_path, cfg):
    """写 HTML 报告：顶部是汇总，下面是异常图片列表（带缩略图和原因）。"""
    total = len(rows)
    abnormal = [r for r in rows if r["status"] == "ABNORMAL"]

    # 统计各类问题数量
    counts = {}
    for r in abnormal:
        for issue in r["issues"]:
            key = issue.split("（")[0]
            counts[key] = counts.get(key, 0) + 1
    summary = "、".join(f"{k} {v} 张" for k, v in counts.items()) or "无"

    cards = []
    for r in abnormal:
        thumb = thumbnail_data_uri(r["path"])
        img_tag = f'<img src="{thumb}" alt="">' if thumb else '<div class="noimg">无法预览</div>'
        cards.append(
            "<div class='card'>"
            f"{img_tag}"
            f"<div class='name'>{html.escape(r['filename'])}</div>"
            f"<div class='issue'>{html.escape(r['issues_text'])}</div>"
            f"<div class='meta'>清晰度 {r['blur_score']}｜亮度 {r['mean_brightness']}</div>"
            "</div>"
        )

    page = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>图像质量核验报告</title>
<style>
body {{ font-family: sans-serif; margin: 24px; color: #222; }}
.summary {{ background: #f4f6f8; padding: 12px 16px; border-radius: 8px; }}
.grid {{ display: flex; flex-wrap: wrap; gap: 12px; margin-top: 16px; }}
.card {{ width: 180px; border: 1px solid #ddd; border-radius: 8px; padding: 8px; }}
.card img {{ width: 100%; border-radius: 4px; }}
.noimg {{ height: 100px; background: #eee; display: flex; align-items: center; justify-content: center; }}
.name {{ font-size: 12px; word-break: break-all; margin-top: 6px; }}
.issue {{ color: #c0392b; font-size: 13px; margin-top: 4px; }}
.meta {{ color: #777; font-size: 11px; margin-top: 4px; }}
</style></head><body>
<h1>图像质量核验报告</h1>
<div class="summary">
共检查 <b>{total}</b> 张，正常 <b>{total - len(abnormal)}</b> 张，异常 <b>{len(abnormal)}</b> 张。<br>
异常分类：{html.escape(summary)}（同一张图可能同时有多种问题）<br>
阈值：清晰度 &lt; {cfg['blur_threshold']}，亮度范围 {cfg['dark_mean_threshold']}–{cfg['bright_mean_threshold']}，
重复判定汉明距离 ≤ {cfg['duplicate_hamming_threshold']}
</div>
<div class="grid">{''.join(cards) if cards else '<p>没有发现异常图片。</p>'}</div>
</body></html>"""
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(page)
