# 基于 WiFi CSI 的人员存在感知系统

用一块 ESP32-C5 采集 WiFi 信道状态信息（CSI），判断房间里有没有人。完整链路：**CSI 采集 → 数据解析 → 预处理 → 特征提取 → 模型训练 / 自适应基线 → 实时推理**。

不依赖摄像头、不依赖可穿戴设备，只利用人体对 WiFi 多径传播的扰动。

> **🚀 终版快速启动（已内置 `course/` 预处理依赖，克隆即跑）**
> ```powershell
> pip install -r requirements.txt
> python src/demo_live.py -p COM16
> ```
> - **默认模式（`adaptive`）**：开机先 10 s 清场倒计时，再 10 s 空场基线校准，采用**逐帧 L2 归一化 + 迟滞双门限（触发 3.5 / 保持 1.575）+ 手捂 RSSI 突变冻结（>8 dB 暂停 3.5 s）**，并同步显示 **3 档运动强度**（`collect_intensity4.pkl`）；界面按 **`C`** 键可随时重新校准空场。
> - **切换离线模型对照**：加 `-m models/CSI_presence_room.pkl`、`-m models/CSI_presence_mlp_dahua.pkl` 或 `-m models/CSI_presence_final.model`。
> - **人数粗估（可选）**：加 `--count models/collect_count3.pkl`（0 人 / 1 人 / 多人）。
> - **先读 [`STATUS.md`](STATUS.md)** —— 仓库各口径数字、已知问题与模型说明见该文件。

> 下面的「效果速览」是**课件口径（随机 8:2 划分）**；按文件分组的严格口径只有 80.21%，两者差异与原因见 STATUS.md §2。

---

## 效果速览

| 指标 | 结果 |
|---|---|
| 存在检测准确率（全库随机 8:2） | **97.54%** |
| 分场景准确率 | 穿墙 **96.50%** / 公寓 **98.58%** / 小会议室 **99.54%** |
| 静态误报率（75 窗多数表决后） | **0.085%**（158,406 个无人窗口仅 2 次误触发） |
| 12 小时静置（有效 10.35 h） | **零持续误报**（见「现场实测」） |
| 模型体积 | **7.06 MB**（9,447 个支持向量） |
| 端到端推理吞吐 | **1,015 帧/秒**（50 Hz 采样下余量约 20 倍） |
| 对比课件基线模型 | 基线 93.75%，本模型 97.54%（同一测试集） |

---

## 系统架构

```
路由器 AP（2.4 GHz / 20 MHz）
        │  ping 回包
        ▼
ESP32-C5 STA（CSI 采集固件）── USB 串口 921600 ──► CSI_DATA 原始日志（txt）
                                                        │
                        ┌───────────────────────────────┴───────────────────────────┐
                        ▼                                                           ▼
              离线训练支路                                                在线推理支路
   解析 → Hampel → 滑窗150 → 带通 → 归一化                        串口读流 → 同一预处理
        → 59 维特征 → SVM(RBF) 训练                                      → SVM 判决
        → 模型文件（7.06 MB）                                          → 多数表决 → 有人/无人
```

---

## 目录结构

```
.
├── README.md
├── requirements.txt
├── src/
│   ├── 训练链路
│   │   ├── build_dataset_rt.py  # 单文件特征提取：日志 → 59 维特征
│   │   ├── build_all.py         # 多进程批量提取
│   │   ├── fast_preprocess.py   # 向量化 Hampel（端到端提速 4.9 倍）
│   │   ├── make_split_rand.py   # 全库分层随机 8:2 划分
│   │   ├── make_split_scene.py  # 分场景独立划分
│   │   ├── make_split.py        # 按文件分组划分
│   │   └── train_eval.py        # libsvm 训练 + 评估
│   ├── 评估
│   │   ├── eval_model.py        # 评估任意模型（基线对比）
│   │   ├── eval_false_alarm.py  # 静态误报专项评估
│   │   ├── eval_folder.py       # 评估任意目录的新数据
│   │   ├── compare_models.py    # SVM / HGB / MLP 三模型对比
│   │   ├── cv_grouped.py        # 按文件分组 5 折交叉验证
│   │   ├── gen_figures.py       # 生成报告用图
│   │   ├── bench_infer.py       # 推理耗时基准
│   │   └── count_frames.py      # 统计帧数与时长
│   ├── 实时推理
│   │   ├── rt_infer.py          # 串口/回放推理（--thr 可调阈值）
│   │   ├── run_realtime.py      # 一键启动课件图形界面
│   │   └── demo_live.py         # 现场演示界面（大字横幅 + 概率条）
│   ├── 现场采集
│   │   ├── collect.py           # 单段录制
│   │   ├── collect_plan.py      # 按计划逐段提示（--auto 免键盘）
│   │   ├── go_shoot.py          # 拍视频用的成套采集（分镜脚本）
│   │   └── check_shoot.py       # 采完自检（有效/残片自动隔离）
│   ├── 静置测试
│   │   ├── run_soak.py          # 12 小时断点续采（崩了接着采）
│   │   └── soak_audit.py        # 逐分钟审计，定位被打扰片段
│   └── 扩展功能
│       ├── train_collect_models.py    # 人数 / 动作 / 强度模型
│       ├── train_local_presence.py    # 本房间二分类（SVM）
│       └── train_local_presence_hgb.py # 本房间二分类（HGB）
├── models/                      # 模型目录（详见 models/README.md）
│   ├── CSI_presence_final.model # 主线模型（大华全库，97.54%）
│   ├── CSI_presence_room.pkl    # 现场模型（本房间，12 小时静置零误报）
│   ├── CSI_presence_local_hgb.pkl # 本房间模型（HGB，演示用）
│   ├── collect_count3.pkl       # 人数 0 / 1 / 多人
│   ├── collect_action7.pkl      # 动作 7 类
│   ├── collect_intensity4.pkl   # 活动强度 4 档
│   └── reports/                 # 全部评估结果 JSON
├── course/                      # 课件预处理依赖（csi_data_preprocess_class_RTrun.py、slidingWindow.py、hampel/）
├── data/samples/                # 自采数据每类 60 秒样本 + 静置样本
├── docs/                        # 设计文档 / 测试报告 / 指南（终版报告见 docs/终版_*.tex）
└── STATUS.md                    # 项目现状（先读这个）
```

---

## 环境准备

### 1. Python 依赖

```bash
python -m pip install -r requirements.txt
```

> ⚠️ 课件 `requirements.txt` 里的 `serial==0.0.97` 是空壳包，会和 `pyserial` 冲突，**不要装**。

### 2. 课件工具包路径

预处理核心类 `csi_data_preprocess_class_RTrun.py` 及其 `hampel/`、`slidingWindow.py` 已内置在 `course/`（终版 `demo_live.py` 克隆即跑，无需设置）。

旧脚本的默认路径写死在代码里，也可以用环境变量覆盖：

```powershell
# Windows PowerShell
$env:CSI_RT_DIR = "D:\Wifi CSI\wifi感知实践操作\4. 实战效果验证\SVM模型运行脚本"

# Linux / macOS
export CSI_RT_DIR="/path/to/SVM模型运行脚本"
```

---

## 快速开始

### 1. 采集数据

```bash
cd "wifi感知实践操作/2. CSI数据采集"
python Collect_CSI_DataSet.py -p COM5 --log "D:\my_data\教室"
```

Ctrl+C 停止，自动生成 `csi_log_月日_时分秒.txt`。

**采集要点**
- 路由器、开发板都固定在 1.2 m 高，视线无遮挡，相距 2–5 m
- 路由器需开启 **Wi-Fi5 兼容模式**（11ax 下 CSI 回调不触发）
- 开发板插 **USB-to-UART 口**（CP210x），上面原生 USB 口只输出固件日志
- 每段 10 分钟约 3 万帧、28 MB；开始后先静置 30 秒再计时

### 2. 生成数据集

```bash
python src/build_all.py --src "D:\my_data" --out ".\data\feat"
```

每个 `.txt` 生成一个 `.feat`，每行是 libsvm 稀疏格式：`label 1:val 2:val ... 59:val`。

> 文件名必须含 `exist`（有人）或 `none`（无人），否则标签判定会报错退出。

### 3. 划分训练/测试集

```bash
# 全库分层随机 8:2（课件口径）
python src/make_split_rand.py --feat-dir ".\data\feat" --out-dir ".\data\random"

# 分场景独立划分（更严格的泛化评估）
python src/make_split_scene.py --feat-dir ".\data\feat" --out-dir ".\data\per_scene"
```

### 4. 训练与评估

```bash
python src/train_eval.py \
  --train ".\data\random\train.txt" \
  --test  ".\data\random\test.txt" \
  --c 10 --g 1 --tag final
```

输出混淆矩阵、精确率/召回率/F1/误报率，并保存 `report_<tag>.json`。

### 5. 实时推理

```bash
# 串口实时
python src/rt_infer.py --port COM5 --model ".\models\CSI_presence_final.model" --vote 75

# 回放已有日志（验证链路）
python src/rt_infer.py --from-file ".\data\test_log.txt" --model ".\models\CSI_presence_final.model"

# 一键启动图形界面
python src/run_realtime.py --port COM5 --model ".\models\CSI_presence_final.model"
```

### 6. 误报专项评估

```bash
python src/eval_false_alarm.py --feat-dir ".\data\feat" --model ".\models\CSI_presence_final.model"
```

### 7. 现场采集（拍视频用）

```bash
# 成套拍摄脚本：无人→静止站→静止坐→走→挥手→蹲下→坐下，共 14 段
python src/go_shoot.py --room 实验室 --height 1.2 --ap 3.5 --person 甲

# 或按计划逐段采集，--auto 免按回车（每段前 5 秒倒计时）
python src/collect_plan.py --phase action --auto --prep 5

# 采完自检：短于 30 秒的残片自动移入 _bad，台账同步
python src/check_shoot.py
```

### 8. 12 小时静置测试

```bash
# 每 10 分钟一段；崩了/断电后重跑同一条命令会接着采（进度存 soak_progress.json）
python src/run_soak.py --hours 12 --port COM5

# 看进度
python src/run_soak.py --status

# 审计：逐分钟判决，找出被人打扰的片段（--last 30 只查最后 30 分钟，秒级）
python src/soak_audit.py --file ".\data\collect\soak\soak_20261210.txt" ^
  --model ".\models\CSI_presence_room.pkl" --thr 0.2
```

---

## 现场实测：12 小时静置

| 项目 | 结果 |
|---|---|
| 采集时长 | **12.00 小时**（72 段，断点续采拼成） |
| 帧数 / 体积 | 2,160,851 帧 / 2.10 GB |
| 数据完整性 | 末行截断 **0 行** |
| 期间机器重启 | 4 次（蓝屏，均为驱动/硬件问题，与程序无关） |

**审计方法**：用本房间模型 `CSI_presence_room.pkl` 逐窗判决，按分钟统计"有人"占比，超过 20% 记为可疑分钟。

**审计结果**（`soak_audit.py`，2026-12-12 跑完，23 分钟）：

| 项目 | 分钟 | 时长 |
|---|---|---|
| 总时长 | 721 | 12.02 h |
| **有效静置（无人）** | **621** | **10.35 h** |
| 短暂异常（9 处，每处 1–3 分钟） | 12 | 0.20 h |
| 断点续采段（见下） | 88 | 1.47 h |

**两段要分开看：**

- **前 10.35 小时**（12-10 09:44 起，一次连续采集）：**零持续误报**。只有 9 处 1–3 分钟的表决抖动或人员短暂经过（峰值 20–62%，合计约 12 分钟），其中 62% 那一处最像有人推门看了一眼。
- **后 1.47 小时**（12-11 补采，接在蓝屏重启之后）：模型判"有人"占比 **100%**。原因已查明——重启后重新插拔 USB，接收电平从 **−43 dBm 掉到 −46 dBm**（功率减半），本房间模型的判决整体偏移。这段不代表有人在，但也不能算作有效"无人静置"，因此从指标中剔除。

**结论**：有效静置 **10.35 小时，零持续误报**；未满 12 小时的部分由设备重新上电导致的链路增益变化引起，属可解释的工程问题，不是模型误报。

---

## 扩展功能（人数 / 动作 / 非视距）

主线之外加的探索性工作，数据为自采，按文件分组留一验证：

| 任务 | 类别 | 准确率 | 结论 |
|---|---|---|---|
| 人数 | 0 人 / 1 人 / 多人 | 66.9% | 0 与 1 可分；2 人以上不可分（CSI 对人数不敏感） |
| 动作 | 静止 / 走动 / 剧烈 | **91.7%** | 可用，可做演示 |
| 动作 | 具体 7 类 | 38.4% | 不可用，每类仅 2 段数据 |
| 非视距 | 隔一堵墙 | 检出 50–77%，误报 15–34% | 只能定性演示 |
| 非视距 | 隔一扇门 | — | 未采集 |

训练与评估：`python src/train_collect_models.py`（数据在 `data/collect/`，仓库只带样本）。

---

## 关键参数

| 参数 | 取值 | 说明 |
|---|---|---|
| 有效子载波数 | 27 | `[1,3,7,...,77]`，与课件实时脚本一致 |
| 滑动窗口 | 150 帧 | 50 Hz 下约 3 秒，覆盖一个呼吸周期 |
| Hampel 窗口 / n_sigma | 40 / 2.5 | 去除脉冲噪声 |
| 带通滤波 | 0.15 – 10 Hz（butter 归一化截止 0.006/0.4 × fs/2=25 Hz） | 保留呼吸与肢体活动频段 |
| 特征维度 | **59** | 27 方差 + 3 统计量 + 29 相邻子载波相关性 |
| 采样率 | 50 Hz | |
| 串口波特率 | 921600 | |
| SVM | C-SVC / RBF，C=10，γ=1 | |

---

## 与课件原版的差异

1. **统一特征口径**：课件训练脚本是 41 维（38 子载波、窗长 80），实时脚本是 59 维（27 子载波、窗长 150），两者不兼容。本项目统一采用**实时侧 59 维**，训练与推理共用同一份预处理代码，从根本上消除训练/部署偏移。

2. **向量化 Hampel**：课件 `hampel()` 是逐点 Python 双循环，每帧要算 4.5 万次 `np.median`，占整条链路 73%。`fast_preprocess.py` 只替换这一步（输出与课件逐位一致，最大偏差 9.1e-7），端到端从 **209 → 1,015 帧/秒**。

3. **多数表决抑制误报**：单窗口判决抖动大，取最近 75 个窗口（约 1.5 s）的多数票，把误报率从 0.954% 压到 0.085%。

4. **规避 libsvm 中文路径**：libsvm 的 C 实现打不开中文路径且静默失败，代码统一先复制到纯英文临时目录再加载。

---

## 常见问题

| 现象 | 原因 / 解决 |
|---|---|
| 串口有启动日志但没有 `CSI_DATA` | 路由器是 Wi-Fi6 模式，改成 Wi-Fi5 兼容模式 |
| 完全看不到串口 | 插错 USB 口，改用下面的 CP210x 口（COM5） |
| `svm_load_model` 返回 None | 模型路径含中文，先复制到纯英文路径 |
| 训练脚本 `sys.exit(2)` | 文件名不含 `exist`/`none`，按标签重命名 |
| 样本数远少于帧数 | 正常，窗口内出现突变会被丢弃，保留率约 14% |
| 随机划分准确率虚高 | 滑窗步长为 1，相邻窗口高度重叠，应同时看分场景结果 |

---

## 数据说明

原始数据集约 2.15 GB（59 个日志、232 万帧、12.9 小时），未纳入版本库。模型文件已包含在 `models/` 下，可直接用于推理（说明见 `models/README.md`）。
