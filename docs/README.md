# 基于 WiFi CSI 的人员存在感知 —— 源码说明

## 1. 运行环境

- Windows 10/11，Python 3.11+（本机实测 3.13）
- 依赖：`numpy`、`scipy`、`libsvm-official`（提供 `libsvm.svmutil`）、`pyserial`、`pyqtgraph`、`PyQt5`、`matplotlib`
- 注意：`requirements.txt` 里的 `serial==0.0.97` 是空壳包，会与 `pyserial` 冲突，**不要安装**

```
python -m pip install numpy scipy libsvm-official pyserial pyqtgraph PyQt5 matplotlib
```

## 2. 文件清单

| 文件 | 作用 |
|---|---|
| `build_dataset_rt.py` | 单文件特征提取：CSI_DATA 日志 → 59 维特征（27 方差 + 3 统计量 + 29 相关性） |
| `build_all.py` | 多进程批量提取，遍历数据集目录下全部 `.txt`，输出 `.feat` |
| `make_split_rand.py` | 全库分层随机 8:2 划分（口径 A） |
| `make_split_scene.py` | 分场景独立 8:2 划分（口径 B） |
| `make_split.py` | 按文件分组的 8:2 划分（口径 C 的早期版本，可按文件切分） |
| `train_eval.py` | 调用 libsvm 训练 + 评估，输出混淆矩阵与报告 JSON |
| `rt_infer.py` | 实时/回放推理：串口读流或 `--from-file` 回放，滑动窗口投票输出有人/无人 |
| `run_realtime.py` | 一键启动课件图形界面（复制模型到 ASCII 路径后调用 `RT_CSI_parseSVM_display.py`） |
| `fast_preprocess.py` | **向量化 Hampel**：继承课件 `DataPreprocess`，只替换 Hampel 一步，输出与课件逐位一致（偏差 <1e-6），端到端提速 4.9× |
| `eval_model.py` | 评估任意 libsvm 模型在指定测试集上的混淆矩阵（用于对比课件基础模型） |
| `eval_false_alarm.py` | 静态误报评估：全部无人样本逐窗口统计原始误报率与多数表决后的误报率 |
| `bench_infer.py` | 推理耗时基准测试 |
| `count_frames.py` | 统计各场景日志帧数与时长 |

## 3. 典型用法

### 3.1 从原始日志生成特征

```bash
python build_all.py --src "D:\Wifi CSI\数据集\发出给高校学生" --out ".\data\feat"
```

每个 `.txt` 生成同名 `.feat`，每行格式：`label idx:val idx:val ...`（59 维，可直接给 libsvm）。

### 3.2 划分与训练

```bash
python make_split_rand.py --feat-dir ".\data\feat" --out-dir ".\data\rand"
python train_eval.py --train ".\data\rand\train.txt" --test ".\data\rand\test.txt" --c 10 --g 1 --tag final
```

### 3.3 实时推理

```bash
python rt_infer.py --port COM5 --model "..\04_模型\CSI_presence_final.model" --vote 75
python rt_infer.py --from-file "some_log.txt" --model "..\04_模型\CSI_presence_final.model"
```

### 3.4 一键启动图形界面

```bash
python run_realtime.py --port COM5 --model "..\04_模型\CSI_presence_final.model"
```

## 4. 关键参数（与课件一致，勿随意改动）

| 参数 | 取值 |
|---|---|
| 有效子载波数 | 27（索引 `[1,3,7,9,13,15,19,21,25,27,31,33,37,39,43,45,49,51,55,57,61,65,67,71,73,75,77]`） |
| 滑动窗口长度 | 150 帧（约 3 s） |
| Hampel 窗口 / n_sigma | 40 / 2.5 |
| 带通滤波 | 0.006 – 0.4 Hz |
| 特征维度 | 59 |
| 采样率 | 50 Hz |
| 串口波特率 | 921600 |

## 5. 注意事项

- **libsvm 的 C 库打不开中文路径**：模型读写请放在纯 ASCII 路径下，脚本内部已用 `D:\wifi_csi_work\model` 作中转。
- 数据集文件名必须含 `exist`（有人）或 `none`（无人），否则标签判定会报错退出。
- 特征提取时若窗口内出现大幅跳变（如串口断连、AGC 跳档），该窗口会被丢弃，这是样本数少于帧数的原因（约 14% 保留率）。
- 实时推理默认启用 `fast_preprocess.FastDataPreprocess`；如需与课件完全一致的旧行为，把 `rt_infer.py` 里的 `USE_FAST` 置为 `False`。
