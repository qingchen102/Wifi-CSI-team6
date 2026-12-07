# -*- coding: utf-8 -*-
"""大华数据集上的轻量化对比：SVM(基线) vs LightGBM/HGB vs 超轻量 MLP。

目的：回答"主线模型要不要换、能不能把 7.06 MB 压下来"。
同一份 train.txt / test.txt（80,000 / 26,000），同一套 59 维特征。
"""
import argparse
import json
import os
import pickle
import time

import numpy as np

BASE = r"D:\Wifi CSI\实验工作区"
OUT = os.path.join(BASE, "data", "model")
DIM = 59


def load_libsvm(path, dim=DIM, limit=None):
    X = np.zeros((limit or 0, dim), dtype=np.float32) if limit else None
    y = []
    rows = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for i, line in enumerate(f):
            if limit and i >= limit:
                break
            parts = line.split()
            if not parts:
                continue
            y.append(1 if float(parts[0]) > 0 else 0)
            v = np.zeros(dim, dtype=np.float32)
            for p in parts[1:]:
                k, val = p.split(":")
                k = int(k)
                if 1 <= k <= dim:
                    v[k - 1] = float(val)
            rows.append(v)
    return np.asarray(rows, dtype=np.float32), np.asarray(y, dtype=np.int8)


def evaluate(name, clf, Xte, yte, size_bytes, train_sec, save_path=None):
    t0 = time.time()
    pred = clf.predict(Xte)
    el = time.time() - t0
    acc = float((pred == yte).mean())
    tp = int(((pred == 1) & (yte == 1)).sum())
    tn = int(((pred == 0) & (yte == 0)).sum())
    fp = int(((pred == 1) & (yte == 0)).sum())
    fn = int(((pred == 0) & (yte == 1)).sum())
    rec = tp / max(tp + fn, 1)
    fpr = fp / max(fp + tn, 1)
    print("%-10s 准确率 %.4f%%  召回 %.2f%%  误报 %.2f%%  模型 %7.2f MB  训练 %5.0fs  推理 %5.0f 样本/s"
          % (name, 100 * acc, 100 * rec, 100 * fpr, size_bytes / 1024.0 / 1024.0,
             train_sec, len(yte) / max(el, 1e-6)))
    return dict(name=name, accuracy=acc, recall=rec, fpr=fpr,
                size_mb=round(size_bytes / 1024.0 / 1024.0, 3),
                train_sec=round(train_sec, 1),
                infer_per_sec=round(len(yte) / max(el, 1e-6)),
                confusion=dict(tp=tp, tn=tn, fp=fp, fn=fn),
                save_path=save_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train-limit", type=int, default=80000)
    ap.add_argument("--test-limit", type=int, default=26000)
    args = ap.parse_args()

    print("读取训练集…")
    Xtr, ytr = load_libsvm(os.path.join(BASE, "data", "train.txt"), limit=args.train_limit)
    print("读取测试集…")
    Xte, yte = load_libsvm(os.path.join(BASE, "data", "test.txt"), limit=args.test_limit)
    print("训练 %s，测试 %s，特征 %d" % (Xtr.shape, Xte.shape, Xtr.shape[1]))

    results = []

    # 1) HGB（LightGBM 的 sklearn 等价物，零额外依赖）
    from sklearn.ensemble import HistGradientBoostingClassifier
    t0 = time.time()
    hgb = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1,
                                         max_depth=6, random_state=0)
    hgb.fit(Xtr, ytr)
    t_hgb = time.time() - t0
    p = os.path.join(OUT, "CSI_presence_hgb_dahua.pkl")
    with open(p, "wb") as f:
        pickle.dump({"model": hgb, "labels": [0, 1], "feature": "59 维"}, f)
    results.append(evaluate("HGB", hgb, Xte, yte, os.path.getsize(p), t_hgb, p))

    # 2) 超轻量 MLP 59→64→32→1
    from sklearn.neural_network import MLPClassifier
    from sklearn.preprocessing import StandardScaler
    t0 = time.time()
    sc = StandardScaler().fit(Xtr)
    mlp = MLPClassifier(hidden_layer_sizes=(64, 32), activation="relu",
                        batch_size=512, learning_rate_init=1e-3,
                        max_iter=40, early_stopping=True, n_iter_no_change=5,
                        random_state=0)
    mlp.fit(sc.transform(Xtr), ytr)
    t_mlp = time.time() - t0
    p2 = os.path.join(OUT, "CSI_presence_mlp_dahua.pkl")
    with open(p2, "wb") as f:
        pickle.dump({"model": mlp, "scaler": sc, "labels": [0, 1],
                     "feature": "59 维 + StandardScaler"}, f)

    class _MLP:
        def __init__(self, m, s):
            self.m, self.s = m, s

        def predict(self, X):
            return self.m.predict(self.s.transform(X))

    results.append(evaluate("MLP 59-64-32", _MLP(mlp, sc), Xte, yte,
                            os.path.getsize(p2), t_mlp, p2))

    # 3) 参数量与 int8 估算
    n_w = sum(w.size for w in mlp.coefs_) + sum(b.size for b in mlp.intercepts_)
    print("\nMLP 参数量 %d 个（float32 %.1f KB，int8 约 %.1f KB）"
          % (n_w, n_w * 4 / 1024.0, n_w / 1024.0))

    with open(os.path.join(OUT, "report_light_models.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print("\n结果已存 data\\model\\report_light_models.json")


if __name__ == "__main__":
    main()
