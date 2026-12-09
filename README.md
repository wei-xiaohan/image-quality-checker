# 图像采集质量自动核验工具

批量检查一个文件夹里的图片，自动找出**模糊、过暗、过亮、分辨率过低、重复、损坏**的文件，
输出 CSV 表格和带缩略图的 HTML 异常报告。

背景：无人机航拍、工业相机采集常一次拍几百上千张，人工逐张检查慢且容易漏；
本工具用于采集后的快速初筛，并留下可追溯的异常记录。

## 功能

| 检测项 | 方法 | 对应配置项 |
|---|---|---|
| 损坏文件 | 无法解码即判为损坏 | — |
| 分辨率过低 | 宽或高小于下限 | `min_width` / `min_height` |
| 模糊 | 拉普拉斯方差低于阈值，**并且**二次模糊比值高于阈值 | `blur_threshold` / `reblur_ratio_threshold` |
| 过暗 / 过亮 | 平均亮度 + 过曝/欠曝像素占比 | `dark_mean_threshold` 等 |
| 重复 / 近似重复 | dHash 感知哈希 + 汉明距离 | `duplicate_hamming_threshold` |

**二次模糊比值**：把图再高斯模糊一次，比较清晰度下降的比例。清晰图细节多，再模糊损失大，比值接近 0；
本来就模糊的图变化小，比值接近 1。它看的是相对变化，用来减少航拍图因画面纹理少（大片路面、屋顶）而被误判为模糊的情况。

## 使用方法

```bash
pip install -r requirements.txt

# 1. 检查一个图片文件夹
python main.py --input 你的图片文件夹 --output report

# 2. 用人工标注评估准确率
python evaluate.py --results report/results.csv --labels labels.csv
```

输出：
- `report/results.csv`：每张图的检测结果和各项指标
- `report/report.html`：异常图片缩略图 + 原因（单文件，可直接发给别人）

`labels.csv` 格式：两列 `filename,label`，`ok` 表示合格，`bad` 表示有问题。

## 项目结构

```
├── main.py              命令行入口
├── analyzer.py          组合各项检测，处理整个文件夹
├── checks.py            单项检测函数（读图、清晰度、二次模糊比值、曝光、哈希）
├── report.py            生成 CSV 和 HTML 报告
├── evaluate.py          用人工标注计算准确率、列出判错图片
├── sample_images.py     从大数据集随机抽图（固定 seed，可复现）
├── make_test_data.py    从合格图合成带问题的测试图，并生成标注
├── tune.py              在调参集上选二次模糊比值的阈值
├── config.json          所有阈值
├── labels.csv           测试集标注
├── labels_tune.csv      调参集标注
├── docs/principles.md   各项检测的原理说明
└── docs/DEBUG_LOG.md    调试与迭代记录
```

## 数据与评估方法

- 数据来源：[VisDrone2019-DET-val](https://github.com/VisDrone/VisDrone-Dataset)（无人机航拍图，共 548 张）。**仓库不包含图片**，需自行下载。
- **测试集**：随机抽 40 张（seed=0），人工剔除 5 张质量不合格的，剩 35 张合格原图。
- **调参集**：另抽一批（seed=1，排除测试集已有图片），人工剔除后剩 39 张，只用来确定阈值。
- 每张合格原图合成 6 个版本：原图（ok）、模糊、过暗、过亮、重复、损坏（后五类为 bad）。测试集共 35 × 6 = 210 张，其中 175 张为**合成**的问题图。
- 指标以"有问题"为正类：
  - 准确率 = 判对的 / 全部
  - 精确率 = 报出的问题图里真有问题的比例（低说明误报多）
  - 召回率 = 真有问题的图里被找出来的比例（低说明漏检多）
  - TP：问题图被报出；FP：合格图被误报；TN：合格图被放过；FN：问题图被漏掉

## 测试结果（测试集，210 张）

| 阶段 | 准确率 | 精确率 | 召回率 | TP / FP / TN / FN |
|---|---|---|---|---|
| 仅用清晰度分数（blur=100） | 99.5% | 99.4% | 100.0% | 175 / 1 / 34 / 0 |
| 加入二次模糊比值（阈值 0.3） | 100.0% | 100.0% | 100.0% | 175 / 0 / 35 / 0 |

二次模糊比值的阈值在**独立的调参集**上确定（`tune.py`）：调参集里合格图的比值范围是 0.008~0.083，
人为模糊图最小 0.738，两者之间有明显空白，取 0.3。测试集只用于最后报告。

完整的排查和决策过程见 [docs/DEBUG_LOG.md](docs/DEBUG_LOG.md)。

## 复现步骤

```bash
# 测试集
python sample_images.py --src <VisDrone val 的 images 路径> --dst my_photos --n 40
# 人工检查 my_photos，删除质量不合格的图
python make_test_data.py --src my_photos --dst test_images
python main.py --input test_images --output report
python evaluate.py

# 调参集
python sample_images.py --src <同上> --dst my_photos_tune --n 40 --seed 1 --exclude my_photos
# 人工检查并剔除后
python make_test_data.py --src my_photos_tune --dst test_images_tune --labels labels_tune.csv
python tune.py --images test_images_tune
```

## 已知局限

- 问题图是**合成**的，且模糊程度较重，所以召回率高。轻度模糊、运动模糊等真实情况没有充分测试。
- 合格原图只有 35 张，被消除的误报只有 1 张，统计意义有限；100% 只代表在这批数据上没有出错，不代表真实场景下也能达到。
- 改进思路来自观察测试集里的那个误报，所以测试集不算完全"没见过"，结果略偏乐观。
- 评估只区分 ok/bad，没有按问题类型分别评估。合成的模糊、过暗、过亮图因为和原图相似，同时也被"重复"检测标记，所以总成绩不能说明每项检测各自都准。
- 数据全部来自航拍图，阈值是否适用于普通照片没有验证。
- 清晰度阈值 100 来自经验值，对纹理少的图偏严。
- 曝光检测只看灰度分布，无法判断"故意的夜景"。
- 重复检测对高度相似但不同的连拍也可能判重，阈值可调。

## 开发说明

本项目借助 AI 编程工具完成初版。我逐模块运行、阅读并核验了代码，测试中发现并修正的问题记录在 `docs/DEBUG_LOG.md`。

## 后续计划

- 用真实拍摄的轻度模糊、逆光照片补充测试，并与航拍图分开统计
- 相机标定：用棋盘格求内参并去畸变
- 标注文件检查：检查 YOLO/VOC/VisDrone 标注是否越界、为空
