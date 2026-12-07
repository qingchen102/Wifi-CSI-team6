# -*- coding: utf-8 -*-
"""用现有自采数据全量训练「人数 3 分类」与「动作 7 分类 / 强度 3 档」模型。

- 特征：窗口级统计 + 频谱 + 时序包络（见 build_feats）
- 验证：按文件分组（GroupKFold / 留一文件），避免重叠窗口泄漏
- 调参：小网格搜索，按分组 CV 准确率选最优
- 产物：data/model/collect_count3.pkl / collect_action7.pkl / collect_intensity3.pkl + *.json 元数据
"""
import argparse
import glob
import json
import os
import pickle
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze_collected import iter_windows  # noqa: E402

from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import GroupKFold
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report

ROOT = r"D:\Wifi CSI\实验工作区"
OUT = os.path.join(ROOT, "data", "model")
FS = 50.0


def build_feats(W):
    """窗口 (T,S) → 特征向量。"""
    W = np.asarray(W, dtype=float)
    if W.shape[0] < 60:
        return None
    W = W - W.mean(axis=0, keepdims=True)
    T, S = W.shape
    s = W.mean(axis=1)
    sd = s.std() + 1e-9
    f = []

    # 幅度统计
    a = np.abs(W)
    f += [float(sd), float(np.percentile(s, 95) - np.percentile(s, 5)),
          float(np.abs(s).max() / (np.abs(s).mean() + 1e-9)),
          float(np.mean(np.abs(np.diff(s))) / sd),
          float(np.mean(np.abs(np.diff(np.signbit(s).astype(np.int8)))))]

    # 频谱（0-10 Hz 分 5 带）
    spec = np.abs(np.fft.rfft(s * np.hanning(T))) ** 2
    freqs = np.fft.rfftfreq(T, 1.0 / FS)
    tot = spec.sum() + 1e-12
    for lo, hi in [(0, 0.3), (0.3, 0.8), (0.8, 2.0), (2.0, 5.0), (5.0, 10.0)]:
        m = (freqs >= lo) & (freqs < hi)
        f.append(float(spec[m].sum() / tot))
    p = spec / tot
    p = p[p > 1e-12]
    f += [float(-(p * np.log(p)).sum() / np.log(len(spec))),
          float((freqs * spec).sum() / tot)]

    # 时序包络：分 4 段看能量分布
    seg = T // 4
    segE = [float(W[i * seg:(i + 1) * seg].std()) for i in range(4)]
    totE = sum(segE) + 1e-9
    f += [e / totE for e in segE]
    f += [float(np.argmax(segE)) / 3.0, float(np.std(segE) / (np.mean(segE) + 1e-9))]

    # 自相关（节奏）
    for lag in (5, 10, 20, 40):
        if T > lag + 10:
            c = np.corrcoef(s[:-lag], s[lag:])[0, 1]
            f.append(float(np.nan_to_num(c)))
        else:
            f.append(0.0)

    # 子载波结构
    C = np.corrcoef(W.T)
    C = np.nan_to_num(C)
    iu = np.triu_indices(S, 1)
    cc = C[iu]
    f += [float(cc.mean()), float(cc.std()), float(np.percentile(cc, 10)),
          float(np.percentile(cc, 90))]

    cov = np.cov(W.T)
    ev = np.clip(np.linalg.eigvalsh(cov), 0, None)[::-1]
    evn = ev / (ev.sum() + 1e-12)
    f += [float(evn[0]), float(evn[1]), float(evn[2])]

    sd_s = W.std(axis=0) + 1e-9
    f += [float(sd_s.mean() / sd), float(sd_s.max() / sd_s.min())]
    return np.asarray(f, dtype=float)


def load_action():
    rows, labels, files = [], [], []
    for d in sorted(glob.glob(os.path.join(ROOT, "data", "collect", "action", "*"))):
        cls = os.path.basename(d)
        for p in sorted(glob.glob(os.path.join(d, "*.txt"))):
            n = 0
            for _i, _f, w in iter_windows(p):
                v = build_feats(w)
                if v is not None:
                    rows.append(v)
                    labels.append(cls)
                    files.append(os.path.basename(p))
                    n += 1
            print("  %-6s %-30s %4d" % (cls, os.path.basename(p), n))
    return np.asarray(rows), np.asarray(labels), np.asarray(files)


def load_count():
    rows, labels, files = [], [], []
    for d in sorted(glob.glob(os.path.join(ROOT, "data", "collect", "count", "*"))):
        n_people = int(os.path.basename(d).replace("人", ""))
        cls = "0人" if n_people == 0 else ("1人" if n_people == 1 else "多人")
        for p in sorted(glob.glob(os.path.join(d, "*.txt"))):
            n = 0
            for _i, _f, w in iter_windows(p):
                v = build_feats(w)
                if v is not None:
                    rows.append(v)
                    labels.append(cls)
                    files.append(os.path.basename(p))
                    n += 1
            print("  %-4s %-30s %4d" % (cls, os.path.basename(p), n))
    return np.asarray(rows), np.asarray(labels), np.asarray(files)


def grid_search(X, y, groups, n_splits=4):
    grid = []
    for depth in (3, 4, 6):
        for lr in (0.05, 0.1):
            for it in (200, 400):
                for leaf in (10, 20):
                    grid.append(dict(max_depth=depth, learning_rate=lr,
                                     max_iter=it, min_samples_leaf=leaf))
    best = None
    gkf = GroupKFold(n_splits=min(n_splits, len(np.unique(groups))))
    for params in grid:
        accs = []
        for tr, te in gkf.split(X, y, groups):
            clf = HistGradientBoostingClassifier(random_state=0, **params)
            clf.fit(X[tr], y[tr])
            accs.append(accuracy_score(y[te], clf.predict(X[te])))
        m = float(np.mean(accs))
        if best is None or m > best[0]:
            best = (m, params)
    return best


def lofo(X, y, files):
    pred = np.empty(len(y), dtype=object)
    for fn in np.unique(files):
        tr = files != fn
        te = ~tr
        if len(np.unique(y[tr])) < 2:
            pred[te] = y[te][0]
            continue
        clf = HistGradientBoostingClassifier(random_state=0, **BEST_PARAMS)
        clf.fit(X[tr], y[tr])
        pred[te] = clf.predict(X[te])
    return pred


def run(name, X, y, files, out_name, save=True):
    global BEST_PARAMS
    print("\n" + "=" * 60)
    print("%s：样本 %d，特征 %d，类别 %s" % (name, len(X), X.shape[1], sorted(set(y))))
    print("=" * 60)
    score, BEST_PARAMS = grid_search(X, y, files)
    print("网格最优（分组 %d 折）：%.2f%%  %s" % (min(4, len(np.unique(files))), 100 * score, BEST_PARAMS))
    pred = lofo(X, y, files)
    acc = accuracy_score(y, pred)
    print("留一文件准确率：%.2f%%" % (100 * acc))
    labels = sorted(set(y))
    cm = confusion_matrix(y, pred, labels=labels)
    print("%-8s" % "" + "".join("%7s" % l[:6] for l in labels))
    for i, l in enumerate(labels):
        print("%-8s" % l[:6] + "".join("%7d" % v for v in cm[i]))
    for i, l in enumerate(labels):
        print("   %-8s 召回 %.1f%%" % (l, 100 * cm[i, i] / max(cm[i].sum(), 1)))
    if save:
        clf = HistGradientBoostingClassifier(random_state=0, **BEST_PARAMS)
        clf.fit(X, y)
        path = os.path.join(OUT, out_name + ".pkl")
        with open(path, "wb") as f:
            pickle.dump({"model": clf, "labels": labels, "n_features": X.shape[1]}, f)
        meta = {"name": name, "params": BEST_PARAMS, "lofo_accuracy": acc,
                "n_samples": int(len(X)), "n_features": int(X.shape[1]),
                "class_counts": {l: int((y == l).sum()) for l in labels},
                "lofo_per_class_recall": {l: float(cm[i, i] / max(cm[i].sum(), 1))
                                          for i, l in enumerate(labels)}}
        with open(os.path.join(OUT, out_name + ".json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
        print("已保存 %s" % path)
    return acc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="all", choices=["all", "count", "action", "intensity"])
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)

    results = {}
    if args.only in ("all", "count"):
        print("\n--- 人数数据 ---")
        X, y, f = load_count()
        results["count3"] = run("人数 3 分类（0人/1人/多人）", X, y, f, "collect_count3")

    if args.only in ("all", "action", "intensity"):
        print("\n--- 动作数据 ---")
        X, y, f = load_action()
        if args.only in ("all", "action"):
            results["action7"] = run("动作 7 分类", X, y, f, "collect_action7")
        if args.only in ("all", "intensity"):
            m = {"无人": "无", "静止站": "静止", "静止坐": "静止", "走": "走动",
                 "挥手": "剧烈", "蹲下": "剧烈", "坐下": "剧烈"}
            y2 = np.asarray([m[v] for v in y])
            results["intensity4"] = run("动作强度 4 档（无/静止/走动/剧烈）", X, y2, f, "collect_intensity4")

    print("\n===== 汇总 =====")
    for k, v in results.items():
        print("  %-12s %.2f%%" % (k, 100 * v))


if __name__ == "__main__":
    main()
