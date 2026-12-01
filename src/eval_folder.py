# -*- coding: utf-8 -*-
r"""用已有模型评估一个新目录下的 .feat 文件（现场实测专用）。

用法:
    python eval_folder.py --model "..\交付物\04_模型\CSI_presence_final.model" --dir "..\data\feat_验收"

输出每个文件的准确率/召回率/误报率，以及总体汇总。
文件名需含 exist（有人）或 none（无人）以确定标签。
"""
import argparse
import os
import sys

from libsvm.svmutil import svm_load_model, svm_predict

ASCII_TMP = r"D:\wifi_csi_work\model"


def load_feat(path):
    y, x = [], []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if not parts:
                continue
            y.append(int(float(parts[0])))
            x.append({int(kv.split(":")[0]): float(kv.split(":")[1]) for kv in parts[1:]})
    return y, x


def label_of(name):
    n = name.lower()
    if "exist" in n:
        return 1
    if "none" in n:
        return -1
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--dir", required=True)
    ap.add_argument("--batch", type=int, default=5000)
    args = ap.parse_args()

    os.makedirs(ASCII_TMP, exist_ok=True)
    # libsvm 的 C 实现打不开中文路径，先复制到纯英文目录
    tmp = os.path.join(ASCII_TMP, "eval_tmp.model")
    with open(args.model, "rb") as src, open(tmp, "wb") as dst:
        dst.write(src.read())
    model = svm_load_model(tmp)
    if model is None:
        print("模型加载失败:", args.model)
        return 1

    files = sorted(f for f in os.listdir(args.dir) if f.endswith(".feat"))
    if not files:
        print("目录里没有 .feat 文件:", args.dir)
        return 1

    total = {"n": 0, "correct": 0, "tp": 0, "tn": 0, "fp": 0, "fn": 0}
    rows = []
    for name in files:
        lab = label_of(name)
        if lab is None:
            print("[跳过] 文件名无 exist/none:", name)
            continue
        y, x = load_feat(os.path.join(args.dir, name))
        if not y:
            continue
        preds = []
        for i in range(0, len(x), args.batch):
            p, _, _ = svm_predict(y[i:i + args.batch], x[i:i + args.batch], model, "-q")
            preds.extend(p)
        n = len(preds)
        correct = sum(1 for p, t in zip(preds, y) if p == t)
        tp = sum(1 for p, t in zip(preds, y) if p == 1 and t == 1)
        tn = sum(1 for p, t in zip(preds, y) if p == -1 and t == -1)
        fp = sum(1 for p, t in zip(preds, y) if p == 1 and t == -1)
        fn = sum(1 for p, t in zip(preds, y) if p == -1 and t == 1)
        rows.append((name, lab, n, correct, correct / n, tp, tn, fp, fn))
        for k, v in zip(("n", "correct", "tp", "tn", "fp", "fn"), (n, correct, tp, tn, fp, fn)):
            total[k] += v

    print("\n%-58s %-6s %6s %8s %8s" % ("文件", "标签", "样本", "准确率", "FPR"))
    for name, lab, n, c, acc, tp, tn, fp, fn in rows:
        fpr = fp / (fp + tn) if (fp + tn) else float("nan")
        fpr_s = "   -  " if fpr != fpr else "%6.2f%%" % (fpr * 100)
        print("%-58s %-6s %6d %7.2f%% %s" % (name[:58], "有人" if lab == 1 else "无人", n, acc * 100, fpr_s))

    n = total["n"]
    if n:
        acc = total["correct"] / n
        prec = total["tp"] / (total["tp"] + total["fp"]) if (total["tp"] + total["fp"]) else float("nan")
        rec = total["tp"] / (total["tp"] + total["fn"]) if (total["tp"] + total["fn"]) else float("nan")
        fpr = total["fp"] / (total["fp"] + total["tn"]) if (total["fp"] + total["tn"]) else float("nan")
        print("\n汇总：样本 %d  准确率 %.2f%%  精确率 %.2f%%  召回率 %.2f%%  误报率 %.2f%%"
              % (n, acc * 100, prec * 100, rec * 100, fpr * 100))
        print("混淆矩阵：TP=%d TN=%d FP=%d FN=%d" % (total["tp"], total["tn"], total["fp"], total["fn"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
