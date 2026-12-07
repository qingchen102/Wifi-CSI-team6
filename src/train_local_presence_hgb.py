# -*- coding: utf-8 -*-
"""本房间 presence 模型（HGB 版）：与 rt_infer.py 同一条 59 维特征流水线。

对比 train_local_presence.py（libsvm SVM，87.56%/90.00%），
本脚本用 HistGradientBoosting 训练同一批特征，输出 pkl 供演示程序加载。
"""
import argparse
import glob
import json
import os
import pickle
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_dataset_rt import parse_line, SUBC, WIN  # noqa: E402
from fast_preprocess import FastDataPreprocess  # noqa: E402

from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score, confusion_matrix

BASE = r"D:\Wifi CSI\实验工作区"
OUT = os.path.join(BASE, "data", "model", "CSI_presence_local_hgb.pkl")


def feats_of(path):
    dp = FastDataPreprocess(len(SUBC), WIN, WIN)
    rows = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if not line.startswith("CSI_DATA"):
                continue
            mod = parse_line(line)
            if mod is None:
                continue
            v = dp.data_preprocess(mod)
            if v:
                rows.append(v)
    return np.asarray(rows, dtype=float)


def vote_accuracy(pred, files, y, win=75):
    """按文件内 75 窗滑窗多数表决，逐窗给出平滑后预测。"""
    out = np.array(pred, copy=True)
    for fn in np.unique(files):
        idx = np.where(files == fn)[0]
        for i in range(len(idx)):
            lo = max(0, i - win + 1)
            seg = pred[idx[lo:i + 1]]
            out[idx[i]] = 1 if seg.mean() > 0.5 else 0
    return accuracy_score(y, out), out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vote", type=int, default=75)
    args = ap.parse_args()

    files, X, y = [], [], []
    print("%-34s %-6s %6s" % ("文件", "标签", "窗口"))
    print("-" * 52)
    for d in sorted(glob.glob(os.path.join(BASE, "data", "collect", "action", "*"))):
        cls = os.path.basename(d)
        label = 0 if cls == "无人" else 1
        for p in sorted(glob.glob(os.path.join(d, "*.txt"))):
            v = feats_of(p)
            if len(v) == 0:
                continue
            files += [os.path.basename(p)] * len(v)
            X.append(v)
            y += [label] * len(v)
            print("%-34s %-6s %6d" % (os.path.basename(p), cls, len(v)))
    X = np.vstack(X)
    y = np.asarray(y)
    files = np.asarray(files)
    print("-" * 52)
    print("合计 %d 个文件 / %d 窗口（有人 %d，无人 %d）"
          % (len(np.unique(files)), len(y), int((y == 1).sum()), int((y == 0).sum())))

    pred = np.zeros(len(y), dtype=int)
    for fn in np.unique(files):
        tr = files != fn
        te = ~tr
        clf = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1,
                                             max_depth=6, random_state=0)
        clf.fit(X[tr], y[tr])
        pred[te] = clf.predict(X[te])
    acc = accuracy_score(y, pred)
    cm = confusion_matrix(y, pred)
    print("\n留一文件交叉验证：%.2f%%" % (100 * acc))
    print("  有人召回 %.2f%%   无人正确 %.2f%%   误报率 %.2f%%"
          % (100 * cm[1, 1] / max(cm[1].sum(), 1),
             100 * cm[0, 0] / max(cm[0].sum(), 1),
             100 * cm[0, 1] / max(cm[0].sum(), 1)))

    acc_v, _ = vote_accuracy(pred, files, y, args.vote)
    print("  表决 %d 窗后准确率 %.2f%%" % (args.vote, 100 * acc_v))

    clf = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1,
                                         max_depth=6, random_state=0)
    clf.fit(X, y)
    with open(OUT, "wb") as f:
        pickle.dump({"model": clf, "labels": [0, 1],
                     "feature": "FastDataPreprocess 59 维", "vote": args.vote}, f)
    meta = {"lofo_accuracy": float(acc), "lofo_voted": float(acc_v),
            "n_samples": int(len(y)), "n_features": int(X.shape[1]),
            "vote": args.vote}
    with open(OUT.replace(".pkl", ".json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print("\n模型已保存: %s (%.2f MB)" % (OUT, os.path.getsize(OUT) / 1024.0 / 1024.0))


if __name__ == "__main__":
    main()
