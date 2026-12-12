# -*- coding: utf-8 -*-
"""静置测试审计：事后（或中途）检查数据里有没有被人打扰。

用途：空教室跑 12 小时，万一半夜有人进来转一圈，这段数据会被模型判成"有人"。
这个脚本把整份日志按分钟切开，逐分钟统计"判为有人"的比例，把可疑的分钟列出来，
并算出剔除这些片段之后还剩多少"干净时长"。

用法：
    python soak_audit.py                              # 审计 soak 目录下最新文件
    python soak_audit.py --file x.txt
    python soak_audit.py --last 30                    # 只看最后 30 分钟（测试进行中可用）
    python soak_audit.py --thr 0.2                    # 一分钟内"有人"占比超过 20% 算被打扰

速度：按批预测，约 1200 帧/秒；12 小时数据约 30 分钟跑完。
"""
import argparse
import collections
import glob
import json
import os
import pickle
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from build_dataset_rt import parse_line, SUBC, WIN  # noqa: E402
from fast_preprocess import FastDataPreprocess  # noqa: E402

FPS = 50.0        # 帧率，用来把帧号换算成秒
DEFAULT_MODEL = os.path.join(os.path.dirname(HERE), 'data', 'model', 'CSI_presence_room.pkl')


def mmss(minute):
    return '%dh%02dm' % (minute // 60, minute % 60)


def load_sk_model(path):
    with open(path, 'rb') as fh:
        obj = pickle.load(fh)
    return obj.get('model') if isinstance(obj, dict) else obj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--file', default=None)
    ap.add_argument('--dir', default=os.path.join(os.path.dirname(HERE), 'data', 'collect', 'soak'))
    ap.add_argument('--model', default=DEFAULT_MODEL)
    ap.add_argument('--vote', type=int, default=75)
    ap.add_argument('--thr', type=float, default=0.2,
                    help='一分钟内"有人"占比超过该值即标记为可疑（默认 0.2）')
    ap.add_argument('--last', type=int, default=0, help='只看最后 N 分钟')
    ap.add_argument('--json', default=None, help='审计结果另存为 json')
    args = ap.parse_args()

    path = args.file
    if not path:
        cands = sorted(glob.glob(os.path.join(args.dir, 'soak_*.txt')))
        if not cands:
            print('没有找到 soak 数据文件')
            return 1
        path = cands[-1]
    if not os.path.exists(path):
        print('文件不存在: %s' % path)
        return 1
    if not args.model.lower().endswith('.pkl'):
        print('只支持 .pkl 模型（当前: %s）' % args.model)
        return 1

    model = load_sk_model(args.model)
    dp = FastDataPreprocess(len(SUBC), WIN, WIN)

    print('审计文件: %s' % path)
    print('大小: %.1f MB' % (os.path.getsize(path) / 1e6))
    print('模型: %s' % args.model)

    buckets = collections.defaultdict(lambda: [0, 0])
    hist = collections.deque(maxlen=max(1, args.vote))
    pending = []          # [(minute, feats)]
    n_frame = 0
    n_pred = 0
    t0 = time.time()

    def flush():
        nonlocal n_pred
        if not pending:
            return
        X = np.asarray([f for _, f in pending], dtype=float)
        probs = model.predict_proba(X)[:, 1]
        for (minute, _), p in zip(pending, probs):
            hist.append(1 if p > 0.5 else -1)
            ratio = sum(1 for v in hist if v > 0) / float(len(hist))
            b = buckets[minute]
            b[1] += 1
            if ratio > 0.5:
                b[0] += 1
            n_pred += 1
        pending.clear()

    total_bytes = os.path.getsize(path)
    done_bytes = 0
    next_report = 0.1

    # --last：直接从文件尾部估算位置开始读，避免每次都从头扫 12 小时
    tail_start = 0
    if args.last and total_bytes > 20 * 1024 * 1024:
        est = int(args.last * 60 * FPS * 1150)   # 每行约 1.1 KB，宁可多读
        tail_start = max(0, total_bytes - est)
        done_bytes = tail_start
        print('从文件尾部 %.1f MB 处开始读（约最后 %d 分钟）'
              % ((total_bytes - tail_start) / 1e6, args.last))

    fh = open(path, 'r', encoding='utf-8', errors='ignore')
    if tail_start:
        fh.seek(tail_start)
        fh.readline()      # 丢掉被截断的首行
    with fh as f:
        for line in f:
            done_bytes += len(line)
            if 'CSI_DATA' not in line:
                continue
            n_frame += 1
            mod = parse_line(line)
            if mod is None:
                continue
            feats = dp.data_preprocess(mod)
            if not feats:
                continue
            pending.append((int(n_frame / FPS / 60), feats))
            if len(pending) >= 2048:
                flush()
            frac = done_bytes / float(total_bytes)
            if frac >= next_report:
                print('  ... %d%%  帧 %d  判决 %d  (%.0f 帧/s)'
                      % (int(frac * 100), n_frame, n_pred, n_frame / max(1e-6, time.time() - t0)),
                      flush=True)
                next_report += 0.1
    flush()

    if not buckets:
        print('没有解析出任何窗口，检查文件格式或模型')
        return 1

    minutes = sorted(buckets)
    total_min = minutes[-1] + 1
    if args.last and total_min > args.last:
        cut = total_min - args.last
        minutes = [m for m in minutes if m >= cut]
        print('只看最后 %d 分钟' % args.last)

    bad = []
    clean = 0
    for m in minutes:
        pos, tot = buckets[m]
        ratio = pos / float(tot) if tot else 0.0
        if ratio > args.thr:
            bad.append((m, ratio, tot))
        else:
            clean += 1

    runs = []
    if bad:
        cur = [bad[0][0], bad[0][0], bad[0][1]]
        for m, ratio, tot in bad[1:]:
            if m == cur[1] + 1:
                cur[1] = m
                cur[2] = max(cur[2], ratio)
            else:
                runs.append(cur)
                cur = [m, m, ratio]
        runs.append(cur)

    print()
    print('=' * 66)
    print('  用时 %.1f 分钟' % ((time.time() - t0) / 60.0))
    print('  总时长 %d 分钟（%.2f 小时）' % (len(minutes), len(minutes) / 60.0))
    print('  干净分钟 %d（%.2f 小时）' % (clean, clean / 60.0))
    print('  可疑分钟 %d（%.2f 小时）' % (len(bad), len(bad) / 60.0))
    print('=' * 66)

    if runs:
        print()
        print('可疑时间段（有人占比 > %.0f%%）：' % (100 * args.thr))
        for a, b, r in runs:
            print('  第 %3d–%3d 分钟（%s ~ %s）  峰值有人占比 %.0f%%'
                  % (a, b, mmss(a), mmss(b + 1), 100 * r))
        print()
        print('  这些片段建议从"无人"数据中剔除；剔除后仍有 %.2f 小时干净数据。'
              % (clean / 60.0))
    else:
        print()
        print('  没有发现被打扰的片段 —— 整份数据都可以算作"无人"')

    if args.json:
        out = {
            'file': path,
            'model': args.model,
            'total_minutes': len(minutes),
            'clean_minutes': clean,
            'bad_minutes': len(bad),
            'bad_runs': [[a, b, round(r, 3)] for a, b, r in runs],
            'threshold': args.thr,
            'frames': n_frame,
            'windows': n_pred,
        }
        with open(args.json, 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
        print('  结果已存: %s' % args.json)
    return 0


if __name__ == '__main__':
    sys.exit(main())
