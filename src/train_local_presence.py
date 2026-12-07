# -*- coding: utf-8 -*-
"""用本房间自采数据训练存在检测模型（跨域失败的补救）。

训练集：
    无人 = action\\无人 + count\\0人
    有人 = action\\{静止站,静止坐,走,挥手,蹲下,坐下} + count\\{1人,2人,3人}
评估：留一文件交叉验证（避免同一段日志的相邻窗口泄漏）。
输出：data\\model\\CSI_presence_local.model（libsvm 格式，供 rt_infer.py 直接加载）

用法:
    python train_local_presence.py
    python train_local_presence.py --c 10 --g 1
"""
import argparse
import glob
import os
import shutil
import sys

import numpy as np
from libsvm.svmutil import svm_train, svm_save_model, svm_load_model, svm_predict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze_collected import iter_windows, COLLECT, BASE   # noqa: E402

ASCII = r'D:\wifi_csi_work\model'
OUT = os.path.join(BASE, 'data', 'model', 'CSI_presence_local.model')

NONE_DIRS = [('action', '无人'), ('count', '0人')]
EXIST_DIRS = [('action', d) for d in ('静止站', '静止坐', '走', '挥手', '蹲下', '坐下')] + \
             [('count', d) for d in ('1人', '2人', '3人')]


def gather(which='action'):
    data = []
    none_dirs = NONE_DIRS if which == 'all' else [('action', '无人')]
    exist_dirs = EXIST_DIRS if which == 'all' else [('action', d) for d in
                 ('静止站', '静止坐', '走', '挥手', '蹲下', '坐下')]
    for phase, sub in none_dirs:
        for p in sorted(glob.glob(os.path.join(COLLECT, phase, sub, '*.txt'))):
            data.append((0, os.path.basename(p), p))
    for phase, sub in exist_dirs:
        for p in sorted(glob.glob(os.path.join(COLLECT, phase, sub, '*.txt'))):
            data.append((1, os.path.basename(p), p))
    return data


def feats_of(path):
    return np.asarray([f for _i, f, _w in iter_windows(path)], dtype=float)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--c', type=float, default=10.0)
    ap.add_argument('--g', type=float, default=1.0)
    ap.add_argument('--set', default='action', choices=['action', 'all'],
                    help='action=只用 action 组（同一次录制，推荐）；all=并入 count 组')
    args = ap.parse_args()

    files = gather(args.set)
    Xs, ys, names = [], [], []
    print('%-34s %-6s %6s' % ('文件', '标签', '窗口'))
    print('-' * 52)
    for lab, name, path in files:
        X = feats_of(path)
        if len(X) == 0:
            continue
        Xs.append(X)
        ys.append(np.full(len(X), lab))
        names.append(name)
        print('%-34s %-6s %6d' % (name[:32], '有人' if lab else '无人', len(X)))
    y = np.concatenate(ys)
    print('-' * 52)
    print('合计 %d 个文件 / %d 窗口（有人 %d，无人 %d）' %
          (len(Xs), len(y), int(y.sum()), int((1 - y).sum())))

    # 留一文件交叉验证
    print('\n留一文件交叉验证…')
    correct = 0
    tp = tn = fp = fn = 0
    per_file = []
    for i in range(len(Xs)):
        tr_X = np.vstack([Xs[j] for j in range(len(Xs)) if j != i])
        tr_y = np.concatenate([ys[j] for j in range(len(Xs)) if j != i])
        te_X = Xs[i]
        te_y = ys[i]
        m = svm_train(tr_y.tolist(), tr_X.tolist(),
                      '-c %g -g %g -q' % (args.c, args.g))
        pred, _, _ = svm_predict(te_y.tolist(), te_X.tolist(), m, '-q')
        per_file.append((names[i], te_y, np.asarray(pred)))
        for t, p in zip(te_y, pred):
            if p == t:
                correct += 1
                if t > 0:
                    tp += 1
                else:
                    tn += 1
            else:
                if t > 0:
                    fn += 1
                else:
                    fp += 1
    acc = 100.0 * correct / len(y)
    print('  准确率 %.2f%%' % acc)
    print('  有人召回 %.2f%%   无人正确 %.2f%%   误报率 %.2f%%' % (
        100.0 * tp / max(tp + fn, 1), 100.0 * tn / max(tn + fp, 1),
        100.0 * fp / max(tn + fp, 1)))

    # 75 窗多数表决后的指标（与 rt_infer.py 默认一致）
    import collections
    vc = vn = 0
    for _name, te_y, pred in per_file:
        buf = collections.deque(maxlen=75)
        for t, p in zip(te_y, pred):
            buf.append(1 if p > 0 else 0)
            v = 1 if sum(buf) * 2 > len(buf) else 0
            vc += int(v == int(t))
            vn += 1
    print('  表决 75 窗后准确率 %.2f%%' % (100.0 * vc / max(vn, 1)))
    for name, te_y, pred in per_file:
        if int(te_y[0]) == 0:
            buf = collections.deque(maxlen=75)
            vs = []
            for p in pred:
                buf.append(1 if p > 0 else 0)
                vs.append(1 if sum(buf) * 2 > len(buf) else 0)
            print('    %s 无人误报 %.1f%%' % (name[:26], 100.0 * sum(vs) / len(vs)))

    # 全量训练并保存
    X_all = np.vstack(Xs)
    m = svm_train(y.tolist(), X_all.tolist(), '-c %g -g %g -q' % (args.c, args.g))
    os.makedirs(ASCII, exist_ok=True)
    tmp = os.path.join(ASCII, 'CSI_presence_local.model')
    svm_save_model(tmp, m)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    shutil.copyfile(tmp, OUT)
    print('\n模型已保存: %s  (%.2f MB)' % (OUT, os.path.getsize(OUT) / 1024.0 / 1024.0))
    chk = svm_load_model(tmp)
    print('回读校验: 支持向量 %d 个' % len(chk.get_sv_indices()))
    return 0


if __name__ == '__main__':
    sys.exit(main())
