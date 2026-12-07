# -*- coding: utf-8 -*-
"""用标定特征表拟合人数判别规则，导出 JSON（运行时零依赖）。

用法:
  python count_calibrate.py --csv "data\\count_feats.csv" --out "data\\count_calib.json"
  python count_calibrate.py --csv x.csv --depth 2      # 更粗的树，抗过拟合

输出:
  - 每个特征的分类统计（看可分性）
  - 决策树文本
  - 训练集混淆矩阵
  - 按文件分组的留一交叉验证（每类 >=2 个文件时才做，才是无偏估计）
"""
import argparse
import csv
import json
import os
import sys

import numpy as np
from sklearn.tree import DecisionTreeClassifier, export_text

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from csi_count import FEATURES, FEATURE_CN, export_tree  # noqa: E402


def load(csv_path):
    rows = []
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            rows.append(r)
    if not rows:
        raise SystemExit('CSV 为空')
    X = np.array([[float(r[k]) for k in FEATURES] for r in rows])
    y = np.array([int(r['cls']) for r in rows])
    files = np.array([r['file'] for r in rows])
    return X, y, files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--csv', default=r'D:\Wifi CSI\实验工作区\data\count_feats.csv')
    ap.add_argument('--out', default=r'D:\Wifi CSI\实验工作区\data\count_calib.json')
    ap.add_argument('--depth', type=int, default=3)
    ap.add_argument('--min-leaf', type=int, default=40)
    args = ap.parse_args()

    X, y, files = load(args.csv)
    classes = sorted(set(y.tolist()))
    print('样本 %d  类别 %s' % (len(y), classes))
    for c in classes:
        print('  %d 人: %d 窗口, %d 个文件' % (c, (y == c).sum(), len(set(files[y == c]))))

    # 空房间基线：类 0 的 raw 能量中位数
    idx = {k: i for i, k in enumerate(FEATURES)}
    if 0 in classes:
        empty_ref = float(np.median(X[y == 0, idx['rel_energy']]))
    else:
        empty_ref = float(np.median(X[:, idx['rel_energy']]))
        print('!! 没有 0 人样本，空房间基线用全体中位数近似')
    X[:, idx['rel_energy']] = X[:, idx['rel_energy']] / max(empty_ref, 1e-9)

    print('\n===== 各特征分布（均值 ± 标准差）=====')
    header = '%-14s' % '特征' + ''.join('%16s' % ('%d人' % c) for c in classes)
    print(header)
    for k in FEATURES:
        i = idx[k]
        cells = ''
        for c in classes:
            v = X[y == c, i]
            cells += '%16s' % ('%.4g±%.2g' % (v.mean(), v.std()))
        print('%-14s%s' % (FEATURE_CN.get(k, k), cells))

    clf = DecisionTreeClassifier(max_depth=args.depth, min_samples_leaf=args.min_leaf,
                                 class_weight='balanced', random_state=0)
    clf.fit(X, y)

    print('\n===== 判别规则 =====')
    print(export_text(clf, feature_names=FEATURES, decimals=4))

    pred = clf.predict(X)
    print('===== 训练集混淆矩阵（偏乐观，仅看是否有硬伤）=====')
    print('真\\预测 ' + ''.join('%8d' % c for c in classes))
    for c in classes:
        row = ''.join('%8d' % ((pred[y == c] == k).sum()) for k in classes)
        print('%7d %s' % (c, row))
    acc = (pred == y).mean()
    print('训练集准确率 %.2f%%' % (acc * 100))

    # 按文件分组留一交叉验证
    uniq = sorted(set(files.tolist()))
    per_class_files = {c: len(set(files[y == c])) for c in classes}
    if min(per_class_files.values()) >= 2 and len(uniq) >= 3:
        print('\n===== 留一文件交叉验证（无偏估计）=====')
        correct = 0
        total = 0
        for f in uniq:
            te = files == f
            if te.all() or len(set(y[~te].tolist())) < 2:
                continue
            m = DecisionTreeClassifier(max_depth=args.depth, min_samples_leaf=args.min_leaf,
                                       class_weight='balanced', random_state=0)
            m.fit(X[~te], y[~te])
            p = m.predict(X[te])
            correct += (p == y[te]).sum()
            total += te.sum()
            print('  留出 %-36s 准确率 %5.1f%%' % (f[:36], 100 * (p == y[te]).mean()))
        if total:
            print('  合计 %.2f%%（%d/%d）' % (100 * correct / total, correct, total))
    else:
        print('\n（每类文件数 <2，跳过留一文件交叉验证；建议每类录 2 段）')

    spec = export_tree(clf, FEATURES, classes, empty_ref)
    spec['meta'] = {
        'n_samples': int(len(y)),
        'n_files': int(len(uniq)),
        'train_acc': float(acc),
        'depth': args.depth,
        'min_leaf': args.min_leaf,
    }
    os.makedirs(os.path.dirname(args.out) or '.', exist_ok=True)
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump(spec, f, ensure_ascii=False, indent=2)
    print('\n已保存: %s' % args.out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
