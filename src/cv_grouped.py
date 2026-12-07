# -*- coding: utf-8 -*-
"""按文件分组的 5 折交叉验证（诚实口径）。

全部 59 个 .feat 文件 → 320,880 条样本；GroupKFold 按文件分组，
同一段录制的窗口绝不跨训练/测试。用 MLP 做主评估（训练快），
同时给出逐文件准确率分布与"排除异常文件"的对照。
"""
import glob
import json
import os
import time

import numpy as np
from sklearn.model_selection import GroupKFold
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

FEAT_DIR = r"D:\Wifi CSI\实验工作区\data\feat"
OUT = r"D:\Wifi CSI\实验工作区\data\model\report_grouped_cv.json"


def load_all():
    files = sorted(glob.glob(os.path.join(FEAT_DIR, "*.feat")))
    Xs, ys, gs, names = [], [], [], []
    t0 = time.time()
    for gi, p in enumerate(files):
        name = os.path.basename(p).replace(".feat", "")
        lab = 1 if "exist" in name else 0
        rows = []
        with open(p, "r", encoding="utf-8") as f:
            for line in f:
                parts = line.split()
                if not parts:
                    continue
                v = np.empty(len(parts) - 1, dtype=np.float32)
                for i, pv in enumerate(parts[1:]):
                    v[i] = float(pv.split(":")[1])
                rows.append(v)
        if not rows:
            continue
        Xs.append(np.vstack(rows))
        ys.append(np.full(len(rows), lab, dtype=np.int8))
        gs.append(np.full(len(rows), gi, dtype=np.int16))
        names.append(name)
        print("  %2d/%d  %6d  %s" % (gi + 1, len(files), len(rows), name[:50]), flush=True)
    print("读取耗时 %.0fs" % (time.time() - t0))
    return np.vstack(Xs), np.concatenate(ys), np.concatenate(gs), names


def main():
    X, y, g, names = load_all()
    print("总样本 %d，文件 %d，正样本 %.1f%%" % (len(y), len(names), 100 * y.mean()))

    gkf = GroupKFold(n_splits=5)
    pred = np.zeros(len(y), dtype=np.int8)
    fold_stats = []
    for k, (tr, te) in enumerate(gkf.split(X, y, g), 1):
        t0 = time.time()
        sc = StandardScaler().fit(X[tr])
        m = MLPClassifier(hidden_layer_sizes=(64, 32), batch_size=512,
                          max_iter=40, early_stopping=True, n_iter_no_change=5,
                          random_state=0)
        m.fit(sc.transform(X[tr]), y[tr])
        pred[te] = m.predict(sc.transform(X[te]))
        acc = (pred[te] == y[te]).mean()
        print("折 %d: 训练 %d / 测试 %d  准确率 %.2f%%  (%.0fs)"
              % (k, len(tr), len(te), 100 * acc, time.time() - t0), flush=True)
        fold_stats.append(dict(fold=k, n_train=len(tr), n_test=len(te), acc=float(acc)))

    acc = float((pred == y).mean())
    tp = int(((pred == 1) & (y == 1)).sum()); tn = int(((pred == 0) & (y == 0)).sum())
    fp = int(((pred == 1) & (y == 0)).sum()); fn = int(((pred == 0) & (y == 1)).sum())
    rec = tp / max(tp + fn, 1); fpr = fp / max(fp + tn, 1)
    print("\n== 按文件分组 5 折 CV ==")
    print("总准确率 %.2f%%  召回 %.2f%%  误报 %.2f%%  平衡 %.2f%%"
          % (100 * acc, 100 * rec, 100 * fpr, 100 * (rec + 1 - fpr) / 2))

    per_file = []
    for gi, name in enumerate(names):
        mask = g == gi
        a = float((pred[mask] == y[mask]).mean())
        per_file.append(dict(file=name, label=int(y[mask][0]), n=int(mask.sum()), acc=a))
    per_file.sort(key=lambda r: r["acc"])
    print("\n最差 8 个文件：")
    for r in per_file[:8]:
        print("  %6.2f%%  %s  %s" % (100 * r["acc"], "有人" if r["label"] else "无人", r["file"][:56]))

    # 排除"无人但干扰"的异常文件（准确率 < 60% 的 none 文件）
    bad = [r for r in per_file if r["label"] == 0 and r["acc"] < 0.6]
    if bad:
        keep = np.ones(len(y), bool)
        for r in bad:
            keep &= ~(g == names.index(r["file"]))
        print("\n异常文件 %d 个（%s），排除后准确率 %.2f%%"
              % (len(bad), "、".join(r["file"][:20] for r in bad),
                 100 * (pred[keep] == y[keep]).mean()))

    json.dump(dict(acc=acc, recall=rec, fpr=fpr, n=len(y), folds=fold_stats,
                   per_file=per_file, bad_files=[r["file"] for r in bad]),
              open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("\n已存 %s" % OUT)


if __name__ == "__main__":
    main()
