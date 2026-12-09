"""单张图片的各项质量检测函数。

每个函数只做一件事，方便单独测试和讲解：
  read_image      读图（读不出来 = 损坏）
  blur_score      清晰度：拉普拉斯方差，越小越模糊
  reblur_ratio    二次模糊比值：辅助判断，受画面纹理多少的影响比绝对分数小
  exposure_stats  曝光：平均亮度 + 过曝/欠曝像素占比
  dhash           感知哈希：用来找重复/近似重复图
"""
import cv2
import numpy as np

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


def read_image(path):
    """读取图片，读不出来返回 None。

    不直接用 cv2.imread，因为它在 Windows 下不支持中文路径；
    先用 np.fromfile 读字节，再 imdecode 解码。
    """
    try:
        data = np.fromfile(path, dtype=np.uint8)
        if data.size == 0:
            return None
        return cv2.imdecode(data, cv2.IMREAD_COLOR)
    except Exception:
        return None


def blur_score(gray, max_side=1024):
    """清晰度得分 = 拉普拉斯图像的方差。

    原理：清晰图像边缘多、灰度变化剧烈，拉普拉斯（二阶导数）响应大，方差高；
    模糊图像变化平缓，方差低。
    先把长边缩到 max_side，避免高分辨率图片和低分辨率图片的得分不可比。
    """
    h, w = gray.shape
    scale = max_side / max(h, w)
    if scale < 1:
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def reblur_ratio(gray, max_side=1024):
    """二次模糊比值 = 再模糊一次后的清晰度 / 原清晰度。

    原理：清晰图再模糊一次，细节大量损失，比值很小（接近 0）；
    本来就模糊的图再模糊，几乎没变化，比值接近 1。
    它看的是"相对变化"，不像 blur_score 那样直接受画面纹理多少影响
    （航拍图大片路面、屋顶，纹理少，blur_score 天然偏低）。
    和 blur_score 用同样的缩放，保证两者口径一致。
    """
    h, w = gray.shape
    scale = max_side / max(h, w)
    if scale < 1:
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    v1 = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    if v1 < 1e-6:  # 几乎纯色的图，没有细节可比，按"极模糊"处理
        return 1.0
    again = cv2.GaussianBlur(gray, (9, 9), 0)
    v2 = float(cv2.Laplacian(again, cv2.CV_64F).var())
    return v2 / v1


def exposure_stats(gray):
    """返回 (平均亮度, 过曝像素占比, 欠曝像素占比)。

    平均亮度太低 = 整体偏暗，太高 = 整体偏亮；
    >=250 的像素占比高 = 局部过曝（白一片）；<=5 的占比高 = 局部死黑。
    """
    mean = float(gray.mean())
    over = float((gray >= 250).mean())
    under = float((gray <= 5).mean())
    return mean, over, under


def dhash(gray, size=8):
    """差值哈希（dHash），返回一个 64 位整数。

    步骤：缩成 9x8 的小图 -> 比较每行相邻像素的亮暗 -> 得到 64 个 0/1。
    两张图的哈希"汉明距离"（不同的位数）越小，内容越相似。
    """
    small = cv2.resize(gray, (size + 1, size), interpolation=cv2.INTER_AREA)
    diff = small[:, 1:] > small[:, :-1]
    return int("".join("1" if v else "0" for v in diff.flatten()), 2)


def hamming(a, b):
    """两个哈希之间不同的位数。"""
    return bin(a ^ b).count("1")
