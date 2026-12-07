# -*- coding: utf-8 -*-
"""SVM 轻量化扫描：调 C 减少支持向量 → 模型变小，看准确率掉多少。

libsvm 模型大小 ≈ 支持向量数 × 59 × 8 字节，所以 SV 数是唯一杠杆。
"""
import os
import time

import numpy as np
from libsvm.svmutil import svm_train, svm_predict, svm_save_model

BASE = r"D:\Wifi CSI\实验工作区"
TMP = r"D:\wifi_csi_work\model"

Xtr = np.load(os.path.join(BASE, "data", "_Xtr.npy"))
ytr = np.load(os.path.join(BASE, "data", "_ytr.npy"))
Xte = np.load(os.path.join(BASE, "data", "_Xte.npy"))
yte = np.load(os.path.join(BASE, "data", "_yte.npy"))


def tolist(X):
    return [{i + 1: float(v) for i, v in enumerate(row) if v != 0} for row in X]


ytr2 = np.where(ytr == 1, 1, -1)
yte2 = np.where(yte == 1, 1, -1)
Ptr, Pte = tolist(Xtr), tolist(Xte)

rows = []
for C in [0.3, 1.0, 3.0, 30.0]:
    t0 = time.time()
    m = svm_train(list(ytr2), Ptr, "-s 0 -t 2 -c %g -g 1 -q" % C)
    train_s = time.time() - t0
    p, acc, _ = svm_predict(list(yte2), Pte, m, "-q")
    n_sv = m.get_nr_sv()
    p_tmp = os.path.join(TMP, "svm_c%g.model" % C)
    svm_save_model(p_tmp, m)
    mb = os.path.getsize(p_tmp) / 1024.0 / 1024.0
    pred = np.array(p)
    tp = int(((pred == 1) & (yte == 1)).sum())
    tn = int(((pred == -1) & (yte == 0)).sum())
    fp = int(((pred == 1) & (yte == 0)).sum())
    fn = int(((pred == -1) & (yte == 1)).sum())
    print("C=%-5g 准确率 %.4f%%  召回 %.2f%%  误报 %.2f%%  SV %6d  模型 %6.2f MB  训练 %4.0fs"
          % (C, acc[0], 100 * tp / max(tp + fn, 1), 100 * fp / max(fp + tn, 1),
             n_sv, mb, train_s))
    rows.append(dict(C=C, acc=acc[0], n_sv=n_sv, size_mb=round(mb, 2), train_s=round(train_s)))

import json
with open(os.path.join(BASE, "data", "model", "report_svm_size.json"), "w", encoding="utf-8") as f:
    json.dump(rows, f, ensure_ascii=False, indent=2)
