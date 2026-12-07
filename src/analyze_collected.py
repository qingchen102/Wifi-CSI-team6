# -*- coding: utf-8 -*-
"""分析自采数据：跨域存在检测、手捂 bug 时间线、动作分类。

用法:
    python analyze_collected.py presence   # 大华模型 → 我们房间（跨域准确率）
    python analyze_collected.py bug        # 手捂松开 bug 时间线
    python analyze_collected.py action     # 7 类动作分类（留一文件交叉验证）
"""
import argparse
import contextlib
import glob
import os
import shutil
import sys

import numpy as np
from libsvm.svmutil import svm_load_model, svm_predict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_dataset_rt import parse_line, SUBC, WIN          # noqa: E402
from fast_preprocess import FastDataPreprocess              # noqa: E402
from csi_count import window_features                       # noqa: E402

BASE = r'D:\Wifi CSI\实验工作区'
COLLECT = os.path.join(BASE, 'data', 'collect')
MODEL = os.path.join(BASE, 'data', 'model', 'CSI_presence_final.model')
ASCII = r'D:\wifi_csi_work\model'
_NULL = open(os.devnull, 'w')


def load_model():
    os.makedirs(ASCII, exist_ok=True)
    tmp = os.path.join(ASCII, 'eval_collected.model')
    shutil.copyfile(MODEL, tmp)
    return svm_load_model(tmp)


def iter_windows(path):
    """逐窗产出 (帧序号, 59 维特征, 原始 27 维窗口)。"""
    dp = FastDataPreprocess(len(SUBC), WIN, WIN)
    buf = []
    idx = 0
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            mod = parse_line(line)
            if mod is None:
                continue
            idx += 1
            buf.append(mod)
            if len(buf) > WIN:
                buf.pop(0)
            with contextlib.redirect_stdout(_NULL):
                feats = dp.data_preprocess(mod)
            if feats:
                yield idx, feats, np.asarray(buf, dtype=float)


def files_of(*groups):
    out = []
    for g in groups:
        out.extend(sorted(glob.glob(os.path.join(COLLECT, g, '*.txt'))))
    return out


def cmd_presence(args):
    m = load_model()
    files = files_of(os.path.join('action', '*'))
    print('%-10s %-30s %7s %7s %8s' % ('类别', '文件', '窗口', '判有人', '有人比例'))
    print('-' * 70)
    agg = {}
    for p in files:
        cls = os.path.basename(os.path.dirname(p))
        X, n = [], 0
        for _idx, feats, _w in iter_windows(p):
            X.append({i + 1: v for i, v in enumerate(feats)})
            n += 1
        if not X:
            continue
        y, _, _ = svm_predict([0] * len(X), X, m, '-q')
        pos = sum(1 for v in y if v > 0)
        agg.setdefault(cls, [0, 0])
        agg[cls][0] += pos
        agg[cls][1] += n
        print('%-10s %-30s %7d %7d %7.1f%%' % (cls, os.path.basename(p)[:28], n, pos,
                                               100.0 * pos / n))
    print('-' * 70)
    print('按类别汇总（应为：无人 ≈ 0%，其余 ≈ 100%）：')
    for cls in sorted(agg):
        pos, n = agg[cls]
        print('  %-8s 有人比例 %6.1f%%  (%d/%d)' % (cls, 100.0 * pos / n, pos, n))
    tot_pos = sum(v[0] for k, v in agg.items() if k != '无人')
    tot_n = sum(v[1] for k, v in agg.items() if k != '无人')
    none_pos, none_n = agg.get('无人', [0, 0])
    print()
    print('跨域准确率（大华模型 → 本房间）：%.2f%%' %
          (100.0 * (tot_pos + (none_n - none_pos)) / max(tot_n + none_n, 1)))
    print('  有人召回 %.2f%%   无人正确 %.2f%%' %
          (100.0 * tot_pos / max(tot_n, 1), 100.0 * (none_n - none_pos) / max(none_n, 1)))
    return 0


def cmd_bug(args):
    m = load_model()
    files = files_of(os.path.join('bug', '*'))
    for p in files:
        print('=' * 70)
        print(os.path.basename(p))
        xs, ds, agcs, rssis = [], [], [], []
        for idx, feats, _w in iter_windows(p):
            y, _, _ = svm_predict([0], [{i + 1: v for i, v in enumerate(feats)}], m, '-q')
            xs.append(idx)
            ds.append(y[0])
        # 单独扫一遍 rssi(3) 与 agc_gain(7)
        rssis = []
        with open(p, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                if not line.startswith('CSI_DATA'):
                    continue
                parts = line.split(',')
                if len(parts) < 14:
                    continue
                try:
                    rssis.append(float(parts[3]))
                    agcs.append(float(parts[7]))
                except ValueError:
                    rssis.append(np.nan)
                    agcs.append(np.nan)
        ds = np.asarray(ds)
        fps = float(args.fps)
        bucket = int(round(fps))  # 每秒一个桶
        print('  时间(s)  窗口数  判有人比例   agc中位数  rssi中位数')
        for b in range(0, len(ds), bucket):
            seg = ds[b:b + bucket]
            i0 = xs[b] if b < len(xs) else 0
            i1 = xs[min(b + bucket - 1, len(xs) - 1)] if xs else 0
            a = agcs[i0:i1 + 1] if agcs else [np.nan]
            r = rssis[i0:i1 + 1] if rssis else [np.nan]
            pos = int((seg > 0).sum())
            print('  %6.1f  %7d  %8.0f%%      %8.1f   %6.1f' %
                  (b / fps, len(seg), 100.0 * pos / max(len(seg), 1),
                   np.nanmedian(a), np.nanmedian(r)))
    return 0


def cmd_action(args):
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.metrics import accuracy_score, confusion_matrix

    data = []
    keys = None
    for p in files_of(os.path.join('action', '*')):
        cls = os.path.basename(os.path.dirname(p))
        rows = []
        for _idx, _f, w in iter_windows(p):
            d = window_features(w)
            if not d:
                continue
            if keys is None:
                keys = list(d.keys())
            rows.append([d[k] for k in keys])
        if rows:
            data.append((cls, os.path.basename(p), np.asarray(rows, dtype=float)))
    print('特征:', keys)
    print('文件数 %d，各类样本：' % len(data))
    for cls, name, X in data:
        print('  %-8s %-28s %5d' % (cls, name[:26], len(X)))

    classes = sorted({d[0] for d in data})
    X_all = np.vstack([d[2] for d in data])
    y_all = np.concatenate([[classes.index(d[0])] * len(d[2]) for d in data])
    print('\n特征维度 %d，类别 %s' % (X_all.shape[1], classes))

    # 留一文件交叉验证
    pred = np.zeros(len(y_all), dtype=int)
    off = 0
    for i, (_cls, name, X) in enumerate(data):
        tr_X = np.vstack([d[2] for j, d in enumerate(data) if j != i])
        tr_y = np.concatenate([[classes.index(d[0])] * len(d[2])
                               for j, d in enumerate(data) if j != i])
        clf = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1,
                                             max_depth=6, random_state=0)
        clf.fit(tr_X, tr_y)
        pred[off:off + len(X)] = clf.predict(X)
        off += len(X)
    acc = accuracy_score(y_all, pred)
    print('\n留一文件交叉验证准确率：%.2f%%' % (100 * acc))
    cm = confusion_matrix(y_all, pred)
    print('\n混淆矩阵（行=真实，列=预测）')
    print('%-8s' % '' + ''.join('%8s' % c[:6] for c in classes))
    for i, c in enumerate(classes):
        print('%-8s' % c[:6] + ''.join('%8d' % v for v in cm[i]))
    print('\n各类召回：')
    for i, c in enumerate(classes):
        tot = cm[i].sum()
        print('  %-8s %5.1f%%  (%d/%d)' % (c, 100.0 * cm[i, i] / max(tot, 1), cm[i, i], tot))

    # 全量训练并保存
    clf = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1,
                                         max_depth=6, random_state=0)
    clf.fit(X_all, y_all)
    import pickle
    out = os.path.join(BASE, 'data', 'model', 'action_model.pkl')
    with open(out, 'wb') as f:
        pickle.dump({'model': clf, 'classes': classes,
                     'feature': 'csi_count.window_features (8 维)'}, f)
    print('\n全量模型已保存: %s' % out)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['presence', 'bug', 'action'])
    ap.add_argument('--fps', type=float, default=50.0)
    args = ap.parse_args()
    return {'presence': cmd_presence, 'bug': cmd_bug, 'action': cmd_action}[args.cmd](args)


if __name__ == '__main__':
    sys.exit(main())
