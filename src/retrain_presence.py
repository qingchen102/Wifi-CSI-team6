# -*- coding: utf-8 -*-
"""用自采数据重训"本房间"存在检测模型，并按文件留一验证，逐文件报告判对率。

和 train_local_presence_hgb.py 的区别
  - 不写死路径；可同时用 action / count / nlos / shoot 等多组数据；
  - 标签按类别目录名自动判定（见 label_of），含"进出""捂板"的过程类录音不参与训练；
  - 逐文件列出"表决后判对率"，无人类、有人类分开统计——只看总准确率会被有人样本撑高；
  - 可排除可疑文件（默认排除 action 里疑似有人的 无人_20261206_155455）；
  - 特征缓存到 data/feat_cache，第二次运行几秒完成。

目录约定（与 collect_plan.py 一致）:
  data/collect/<组>/<类别>/*.txt     例：data/collect/shoot/无人/无人_20261208_093000.txt

用法（仓库根目录）:
  python src/retrain_presence.py --groups shoot action count
  python src/retrain_presence.py --groups shoot --test-groups action count   # 只用新数据训练，旧数据做测试
  python src/retrain_presence.py --groups shoot action --exclude 155455 155227

产物: models/CSI_presence_room.pkl（demo_live.py 直接加载：-m models/CSI_presence_room.pkl）
"""
import argparse
import collections
import contextlib
import glob
import hashlib
import json
import os
import pickle
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from demo_live import setup_course_path  # noqa: E402

SKIP_WORDS = ('进出', '捂板', '过程')                  # 混合标签的录音，不参与训练/测试
NEG_WORDS = ('无人', '0人', '绿植', '风扇转动', '门口路过')  # 负样本（无人）


def label_of(cls):
    if any(w in cls for w in SKIP_WORDS):
        return None
    if '有人' in cls:
        return 1
    if any(w in cls for w in NEG_WORDS):
        return 0
    return 1


def list_files(src, groups):
    out = []
    for g in groups:
        for d in sorted(glob.glob(os.path.join(src, g, '*'))):
            if not os.path.isdir(d):
                continue
            cls = os.path.basename(d)
            y = label_of(cls)
            for p in sorted(glob.glob(os.path.join(d, '*.txt'))):
                out.append((g, cls, y, p))
    return out


def feats_of(path, cache_dir):
    from build_dataset_rt import parse_line, SUBC, WIN
    from fast_preprocess import FastDataPreprocess
    st = os.stat(path)
    key = hashlib.md5(('%s|%d|%d' % (os.path.abspath(path), st.st_size, int(st.st_mtime)))
                      .encode('utf-8')).hexdigest()[:16]
    cp = os.path.join(cache_dir, key + '.npy') if cache_dir else None
    if cp and os.path.exists(cp):
        return np.load(cp)
    dp = FastDataPreprocess(len(SUBC), WIN, WIN)
    rows = []
    with open(path, 'r', encoding='utf-8', errors='ignore') as f, \
            contextlib.redirect_stdout(open(os.devnull, 'w')):
        for line in f:
            if not line.startswith('CSI_DATA'):
                continue
            mod = parse_line(line)
            if mod is None:
                continue
            v = dp.data_preprocess(mod)
            if v:
                rows.append(v)
    X = np.asarray(rows, dtype=float).reshape(-1, 59)
    if cp:
        os.makedirs(cache_dir, exist_ok=True)
        np.save(cp, X)
    return X


def voted(pred, win):
    out = np.empty(len(pred), dtype=int)
    q = collections.deque(maxlen=win)
    for i, v in enumerate(pred):
        q.append(v)
        out[i] = 1 if sum(q) / float(len(q)) > 0.5 else 0
    return out


def make_clf():
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, max_depth=6,
                                          class_weight='balanced', random_state=0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default=os.path.join(REPO, 'data', 'collect'))
    ap.add_argument('--groups', nargs='+', default=['shoot', 'action', 'count'],
                    help='参与训练的组（data/collect 下的子目录）')
    ap.add_argument('--test-groups', nargs='*', default=[],
                    help='只做测试、不参与训练的组')
    ap.add_argument('--exclude', nargs='*', default=['155455'],
                    help='文件名包含这些字符串的录音不用（默认排除疑似有人的 无人_155455）')
    ap.add_argument('--vote', type=int, default=75)
    ap.add_argument('--thr', type=float, default=0.5)
    ap.add_argument('--out', default=os.path.join(REPO, 'models', 'CSI_presence_room.pkl'))
    ap.add_argument('--cache', default=os.path.join(REPO, 'data', 'feat_cache'))
    ap.add_argument('--course-dir', default=None)
    args = ap.parse_args()
    setup_course_path(args.course_dir)

    def keep(item):
        return item[2] is not None and not any(e in os.path.basename(item[3]) for e in args.exclude)

    train = [x for x in list_files(args.src, args.groups) if keep(x)]
    test = [x for x in list_files(args.src, args.test_groups) if keep(x)]
    if not train:
        print('没有找到训练数据：%s 下的 %s' % (args.src, args.groups))
        return 1

    t0 = time.time()
    print('提取特征（首次较慢，之后走缓存）…')
    data = []
    for g, cls, y, p in train + test:
        X = feats_of(p, args.cache)
        data.append(dict(group=g, cls=cls, y=y, path=p, X=X, train=(g, cls, y, p) in train))
        print('  [%s] %-8s %-34s 窗口 %5d' % (g, cls, os.path.basename(p)[:34], len(X)), flush=True)
    data = [d for d in data if len(d['X'])]
    tr = [d for d in data if d['train']]
    n0 = sum(1 for d in tr if d['y'] == 0)
    n1 = len(tr) - n0
    print('特征完成 %.0f s。训练文件：无人 %d 段 / 有人 %d 段' % (time.time() - t0, n0, n1))
    if n0 < 3:
        print('⚠ 无人录音少于 3 段，留一验证结论不可靠，请先补录空房间。')

    # 留一文件交叉验证（训练组）+ 全量模型测试（测试组）
    results = []
    for i, d in enumerate(tr):
        others = [o for o in tr if o is not d]
        Xtr = np.vstack([o['X'] for o in others])
        ytr = np.concatenate([np.full(len(o['X']), o['y']) for o in others])
        if len(set(ytr)) < 2:
            continue
        clf = make_clf().fit(Xtr, ytr)
        p = clf.predict_proba(d['X'])[:, list(clf.classes_).index(1)]
        results.append((d, p))
    final = make_clf().fit(np.vstack([d['X'] for d in tr]),
                           np.concatenate([np.full(len(d['X']), d['y']) for d in tr]))
    pos = list(final.classes_).index(1)
    for d in data:
        if not d['train']:
            results.append((d, final.predict_proba(d['X'])[:, pos]))

    print('\n%-6s %-10s %-34s %6s %8s %8s' % ('方式', '类别', '文件', '窗口', '单窗判对', '表决判对'))
    print('-' * 82)
    agg = collections.defaultdict(lambda: [0, 0, 0])   # (类, 方式) -> [单窗对, 表决对, 总]
    bad_files = []
    for d, p in results:
        raw = (p > args.thr).astype(int)
        vt = voted(raw, args.vote)
        a1 = float((raw == d['y']).mean())
        a2 = float((vt == d['y']).mean())
        how = '留一' if d['train'] else '测试'
        k = ('无人' if d['y'] == 0 else '有人', how)
        agg[k][0] += int((raw == d['y']).sum())
        agg[k][1] += int((vt == d['y']).sum())
        agg[k][2] += len(raw)
        flag = '  ←' if a2 < 0.9 else ''
        if a2 < 0.9:
            bad_files.append(os.path.basename(d['path']))
        print('%-6s %-10s %-34s %6d %7.1f%% %7.1f%%%s'
              % (how, d['cls'][:10], os.path.basename(d['path'])[:34], len(raw),
                 100 * a1, 100 * a2, flag))
    print('-' * 82)
    summary = {}
    for (c, how), (r1, r2, n) in sorted(agg.items()):
        print('  %s · %s：单窗 %.2f%%   表决 %d 窗 %.2f%%   （%d 窗口）'
              % (how, c, 100.0 * r1 / n, args.vote, 100.0 * r2 / n, n))
        summary['%s_%s' % (how, c)] = {'raw': r1 / n, 'voted': r2 / n, 'windows': n}
    for how in ('留一', '测试'):
        if ('无人', how) in agg and ('有人', how) in agg:
            b = (agg[('无人', how)][1] / agg[('无人', how)][2] +
                 agg[('有人', how)][1] / agg[('有人', how)][2]) / 2
            print('  %s · 平衡准确率（表决后）：%.2f%%' % (how, 100 * b))
            summary['%s_平衡准确率' % how] = b
    if bad_files:
        print('\n表决后判对率 < 90%% 的文件 %d 个（标 ←）。先确认录音本身没录错，再决定排除或补数据。'
              % len(bad_files))

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, 'wb') as f:
        pickle.dump({'model': final, 'labels': [0, 1], 'feature': 'FastDataPreprocess 59 维',
                     'vote': args.vote, 'groups': args.groups, 'exclude': args.exclude}, f)
    meta = dict(summary=summary, groups=args.groups, test_groups=args.test_groups,
                exclude=args.exclude, vote=args.vote, thr=args.thr,
                files=[os.path.basename(d['path']) for d in tr],
                bad_files=bad_files)
    with open(args.out.replace('.pkl', '.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print('\n模型已保存: %s（%.2f MB）' % (args.out, os.path.getsize(args.out) / 1048576.0))
    print('演示: python src/demo_live.py -p COM16 -m "%s"' % args.out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
