# 模型文件说明

> 所有指标的口径定义见根目录 `STATUS.md` §2。**引用数字前先确认口径**，否则会得出相反结论。

## 一、部署/演示用

### `CSI_presence_local_hgb.pkl` — 本房间模型（推荐演示用）

| 项 | 值 |
|---|---|
| 算法 | HistGradientBoostingClassifier（sklearn） |
| 输入 | 59 维（27 子载波方差 + 3 统计量 + 29 相关系数） |
| 训练数据 | 自采 action 14 段（7 类 × 2，同一房间同一块板） |
| 验证方式 | 留一文件交叉验证 + 75 窗多数表决 |
| 准确率 | **98.29%**（表决后）/ 94.13%（单窗口） |
| 体积 | 0.58 MB |
| 用途 | **演示视频、现场汇报**——同房间同板子 |

### `CSI_presence_final.model` — 大华主线模型（报告用）

| 项 | 值 |
|---|---|
| 算法 | libsvm C-SVC，RBF 核，C=10，γ=1 |
| 输入 | 59 维 |
| 训练数据 | 大华数据集随机 8:2（80,000 训练 / 26,000 测试） |
| 准确率 | **97.54%**（口径 A，随机划分） |
| 误报率 | 1.32%（单窗口）/ 0.085%（75 窗表决） |
| 体积 | 7.06 MB / 9,447 个支持向量 |
| 注意 | 随机划分存在窗口级泄漏，严格口径下只有 87.21%，见 `STATUS.md` §2 |

## 二、对比实验用

### `CSI_presence_mlp_dahua.pkl` — 轻量 MLP

| 项 | 值 |
|---|---|
| 结构 | 59 → 64 → 32 → 1，ReLU，StandardScaler 前置 |
| 准确率 | **88.51%**（口径 C，按文件分组） |
| 体积 | **0.08 MB**（5,953 个参数） |
| 推理速度 | 2,622,639 样本/秒（比 SVM 快 546 倍） |
| 用途 | 报告 4.6 模型对比的推荐方案 |

### `CSI_presence_local.model` — 本房间 SVM（已被 HGB 取代）

libsvm + StandardScaler，90.00% 表决后，0.95 MB。保留作对照。

## 三、扩展任务模型（输入 31 维）

三个模型都基于 `src/train_collect_models.py` 提取的 31 维特征（幅度统计 5 + 频带能量 5 + 谱熵/质心 2 + 时序包络 6 + 自相关 4 + 子载波相关 4 + 特征值谱 3 + 子载波差异 2）。

| 文件 | 任务 | 类别 | 窗口级 | 文件级（75 窗表决） | 体积 |
|---|---|---|---|---|---|
| `collect_count3.pkl` | 人数 | 0 人 / 1 人 / 多人 | 66.86% | **87.5%**（7/8 段） | 1.14 MB |
| `collect_action7.pkl` | 动作 | 无人/静止站/静止坐/走/挥手/蹲下/坐下 | 38.43% | 42.9%（6/14 段） | 2.54 MB |
| `collect_intensity4.pkl` | 运动强度 | 无/静止/走动/剧烈 | 60.64% | 78.6%（11/14 段）；**3 档（去"无"）91.7%** | 1.99 MB |

> ⚠️ `collect_action7.pkl` 效果不可用（每类只有 2 段 × 60 秒）。`collect_count3` 的唯一错误是可疑样本 `0人_160001`（疑似录制时有人）。

## 四、评估原始结果

`reports/` 下全部 JSON：

| 文件 | 内容 |
|---|---|
| `report_rand_g1.json` / `report_rand_g01.json` | 口径 A（随机划分）两组超参 |
| `report_scene_*.json` | 口径 B（分场景，窗口级随机） |
| `report_v1.json` | 口径 C 单次划分（SVM 87.21%） |
| `report_grouped_cv.json` | **口径 C 五折（MLP 80.21%）** |
| `report_model_compare.json` | 三模型同口径对比 |
| `report_light_models.json` / `report_svm_size.json` | 轻量化尝试（HGB 调参、SVM 压 C） |
| `report_baseline_*.json` | 课件自带模型的对照 |
| `collect_count3.json` / `collect_action7.json` / `collect_intensity4.json` | 扩展任务结果 |
| `CSI_presence_local_hgb.json` | 本房间 HGB 结果 |

## 五、加载方式

```python
# libsvm 模型（注意：libsvm 的 C 实现读不了中文路径，先复制到纯 ASCII 路径）
import shutil, os
from libsvm.svmutil import svm_load_model, svm_predict
os.makedirs(r"D:\wifi_csi_work\model", exist_ok=True)
shutil.copyfile("models/CSI_presence_final.model", r"D:\wifi_csi_work\model\tmp.model")
m = svm_load_model(r"D:\wifi_csi_work\model\tmp.model")

# sklearn 模型
import pickle
with open("models/CSI_presence_local_hgb.pkl", "rb") as f:
    clf = pickle.load(f)
```

`src/rt_infer.py` 里已封装好 59 维特征提取 + 表决 + 串口读取，直接用它最省事。
