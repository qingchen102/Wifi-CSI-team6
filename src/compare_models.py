# -*- coding: utf-8 -*-
"""三个候选模型的全指标对比（同一划分、同一测试集）。

输出：逐模型总指标 + 分场景 + 分文件，存 JSON 与 Markdown。
"""
import csv
import json
import os
import pickle
import time

import numpy as np
from libsvm.svmutil import svm_load_model, svm_predict

BASE = r"D:\Wifi CSI\实验工作区"
MODEL_DIR = os.path.join(BASE, "data", "model")
OUT_MD = os.path.join(BASE, "交付物", "03_测试报告", "模型对比实验.md")

Xte = np.load(os.path.join(BASE, "data", "_Xte.npy"))
yte = np.load(os.path.join(BASE, "data", "_yte.npy"))
rows = list(csv.DictReader(open(os.path.join(BASE, "data", "test_index.csv"),
                                encoding="utf-8-sig")))


def tolist(X):
    return [{i + 1: float(v) for i, v in enumerate(r) if v != 0} for r in X]


def metrics(pred, y):
    pred = np.asarray(pred).astype(int)
    y = np.asarray(y).astype(int)
    tp = int(((pred == 1) & (y == 1)).sum())
    tn = int(((pred == 0) & (y == 0)).sum())
    fp = int(((pred == 1) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum())
    acc = (tp + tn) / len(y)
    prec = tp / max(tp + fp, 1)
    rec = tp / max(tp + fn, 1)
    f1 = 2 * prec * rec / max(prec + rec, 1e-9)
    fpr = fp / max(fp + tn, 1)
    fnr = fn / max(fn + tp, 1)
    ba = (rec + (1 - fpr)) / 2
    return dict(acc=acc, precision=prec, recall=rec, f1=f1, fpr=fpr, fnr=fnr,
                balanced_acc=ba, tp=tp, tn=tn, fp=fp, fn=fn)


def by_group(pred, key):
    out = {}
    for r in rows:
        s, n = int(r["start"]), int(r["count"])
        g = r[key]
        m = metrics(pred[s:s + n], yte[s:s + n])
        out.setdefault(g, []).append(m)
    agg = {}
    for g, ms in out.items():
        tot = sum(m["tp"] + m["tn"] + m["fp"] + m["fn"] for m in ms)
        corr = sum(m["tp"] + m["tn"] for m in ms)
        fp = sum(m["fp"] for m in ms)
        tn = sum(m["tn"] for m in ms)
        agg[g] = dict(acc=corr / tot, fpr=fp / max(fp + tn, 1), n=tot)
    return agg


def main():
    models = {}

    # libsvm 的 C 实现读不了中文路径，先拷到 ASCII 临时目录
    import shutil
    src = os.path.join(MODEL_DIR, "CSI_presence_v1.model")
    ascii_path = r"D:\wifi_csi_work\model\compare_v1.model"
    os.makedirs(os.path.dirname(ascii_path), exist_ok=True)
    shutil.copyfile(src, ascii_path)
    m = svm_load_model(ascii_path)
    t0 = time.time()
    p, _, _ = svm_predict(list(np.where(yte == 1, 1, -1)), tolist(Xte), m, "-q")
    t_svm = time.time() - t0
    models["SVM (libsvm RBF)"] = dict(
        pred=np.where(np.array(p) == 1, 1, 0), size=os.path.getsize(
            os.path.join(MODEL_DIR, "CSI_presence_v1.model")) / 1048576,
        infer=len(yte) / t_svm, train=102.3, params="9,798 个支持向量")

    # HGB
    d = pickle.load(open(os.path.join(MODEL_DIR, "CSI_presence_hgb_dahua.pkl"), "rb"))
    t0 = time.time(); pred = d["model"].predict(Xte); t = time.time() - t0
    models["HGB (LightGBM 同类)"] = dict(
        pred=pred, size=os.path.getsize(os.path.join(MODEL_DIR, "CSI_presence_hgb_dahua.pkl")) / 1048576,
        infer=len(yte) / t, train=3.0, params="200 棵树 × 深度 6")

    # MLP
    d = pickle.load(open(os.path.join(MODEL_DIR, "CSI_presence_mlp_dahua.pkl"), "rb"))
    t0 = time.time(); pred = d["model"].predict(d["scaler"].transform(Xte)); t = time.time() - t0
    n_w = sum(w.size for w in d["model"].coefs_) + sum(b.size for b in d["model"].intercepts_)
    models["MLP 59-64-32"] = dict(
        pred=pred, size=os.path.getsize(os.path.join(MODEL_DIR, "CSI_presence_mlp_dahua.pkl")) / 1048576,
        infer=len(yte) / t, train=5.4, params="%d 个权重" % n_w)

    result = {}
    for name, d in models.items():
        mm = metrics(d["pred"], yte)
        mm.update(size_mb=round(d["size"], 3), infer_per_sec=round(d["infer"]),
                  train_sec=d["train"], params=d["params"],
                  per_scene=by_group(d["pred"], "scene"))
        result[name] = mm

    with open(os.path.join(MODEL_DIR, "report_model_compare.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    # Markdown
    lines = ["# 模型对比实验", "",
             "同一划分（按文件分组）：训练 72,580 样本 / 测试 27,058 样本（10 个录制文件），59 维特征。", "",
             "## 总指标", "",
             "| 指标 | " + " | ".join(result) + " |",
             "|---|" + "---|" * len(result)]
    keys = [("acc", "准确率", "{:.2%}"), ("precision", "精确率", "{:.2%}"),
            ("recall", "召回率", "{:.2%}"), ("f1", "F1", "{:.4f}"),
            ("fpr", "误报率 FPR", "{:.2%}"), ("fnr", "漏报率 FNR", "{:.2%}"),
            ("balanced_acc", "平衡准确率", "{:.2%}"), ("size_mb", "模型体积", "{:.2f} MB"),
            ("params", "参数量", "{}"), ("train_sec", "训练耗时", "{:.1f} s"),
            ("infer_per_sec", "推理速度", "{:,} 样本/s")]
    for k, label, fmt in keys:
        vals = []
        for name in result:
            v = result[name][k]
            vals.append(fmt.format(v) if isinstance(v, (int, float)) else str(v))
        lines.append("| %s | %s |" % (label, " | ".join(vals)))

    lines += ["", "## 分场景", "", "| 场景 | " + " | ".join(result) + " |",
              "|---|" + "---|" * len(result)]
    for scene in ["穿墙场景", "公寓场景", "小会议室场景"]:
        vals = ["%.2f%%" % (100 * result[n]["per_scene"][scene]["acc"]) for n in result]
        lines.append("| %s | %s |" % (scene, " | ".join(vals)))

    lines += ["", "## 分文件", "", "| 文件 | 标签 | " + " | ".join(result) + " |",
              "|---|" + "---|" * (len(result) + 1)]
    for r in rows:
        s, cnt = int(r["start"]), int(r["count"])
        vals = ["%.2f%%" % (100 * (models[nm]["pred"][s:s + cnt] == yte[s:s + cnt]).mean()) for nm in result]
        lines.append("| %s | %s | %s |" % (r["file"].split("__", 1)[1][:42], r["label"], " | ".join(vals)))

    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    for name, mm in result.items():
        print("%-22s acc %.2f%%  P %.2f%%  R %.2f%%  F1 %.4f  FPR %.2f%%  BA %.2f%%  %6.2fMB  %8d/s"
              % (name, 100 * mm["acc"], 100 * mm["precision"], 100 * mm["recall"],
                 mm["f1"], 100 * mm["fpr"], 100 * mm["balanced_acc"], mm["size_mb"],
                 mm["infer_per_sec"]))
    print("\n已写 %s" % OUT_MD)


if __name__ == "__main__":
    main()
