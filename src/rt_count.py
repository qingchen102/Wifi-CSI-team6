# -*- coding: utf-8 -*-
"""人数粗估：实时（串口）/ 回放（日志文件）。

与 rt_infer.py 的区别：那边判"有人/无人"，这边估"几个人"。
流程：27 子载波模长 → 向量化 Hampel → 3 秒滑窗（150 帧）→ 8 维特征 → 决策树 → 时域多数表决。

用法:
  python rt_count.py --port COM5                          # 实时
  python rt_count.py --from-file 两人坐.txt                # 回放
  python rt_count.py --from-file x.txt --vote 1            # 关闭表决
  python rt_count.py --from-file x.txt --dump-csv out.csv  # 顺带存窗口特征，便于事后重调
"""
import argparse
import collections
import csv
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from build_dataset_rt import parse_line, SUBC  # noqa: E402
from fast_preprocess import FastDataPreprocess  # noqa: E402
from csi_count import window_features, TreeEstimator, FEATURES  # noqa: E402

WIN = 150
DEFAULT_CALIB = r'D:\Wifi CSI\实验工作区\data\count_calib.json'


class CountPredictor:
    def __init__(self, est, stride=50, vote=5):
        self.est = est
        self.dp = FastDataPreprocess(len(SUBC), 40, 30)
        self.buf = collections.deque(maxlen=WIN)
        self.stride = max(1, stride)
        self.hist = collections.deque(maxlen=max(1, vote))
        self.n_frame = 0
        self.n_pred = 0
        self.rows = []

    def feed(self, line):
        mod = parse_line(line)
        if mod is None:
            return None
        self.n_frame += 1
        filt = self.dp.hampel_filter_serizl__lenAdapt(mod)
        if len(filt) == 0:
            return None
        self.buf.append(filt)
        if len(self.buf) < WIN or self.n_frame % self.stride:
            return None
        feats = window_features(np.asarray(self.buf), empty_ref=self.est.empty_ref)
        if feats is None:
            return None
        self.n_pred += 1
        cls, proba, n = self.est.predict_detail(feats)
        self.hist.append(cls)
        smooth = collections.Counter(self.hist).most_common(1)[0][0]
        self.rows.append(dict(win=self.n_pred, raw=cls, smooth=smooth,
                              **{k: round(feats[k], 6) for k in FEATURES}))
        return cls, smooth, proba, feats


def run_file(path, pr, quiet=False, every=5):
    t0 = time.time()
    stats = collections.Counter()
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            r = pr.feed(line)
            if r is None:
                continue
            cls, smooth, proba, feats = r
            stats[smooth] += 1
            if not quiet and pr.n_pred % every == 0:
                top = max(proba.items(), key=lambda kv: kv[1]) if proba else ('?', 0)
                print('窗口%5d  单窗=%d人  平滑=%d人  (置信 %.0f%%, 能量比 %.2f)'
                      % (pr.n_pred, cls, smooth, 100 * top[1], feats['rel_energy']), flush=True)
    el = time.time() - t0
    total = sum(stats.values())
    print('\n回放完成：帧 %d，判决 %d，用时 %.1fs（%.0f 帧/s）'
          % (pr.n_frame, pr.n_pred, el, pr.n_frame / el if el else 0))
    if total:
        print('平滑后分布：' + '，'.join('%d人 %d (%.1f%%)' % (k, v, 100.0 * v / total)
                                     for k, v in sorted(stats.items())))


def run_serial(port, baud, pr):
    import serial
    ser = serial.Serial()
    ser.port = port
    ser.baudrate = baud
    ser.dtr = False
    ser.rts = False
    ser.timeout = 1
    ser.open()
    print('已打开 %s @ %d，等待 CSI 数据...' % (port, baud))
    try:
        while True:
            line = ser.readline().decode('utf-8', 'ignore')
            if not line.startswith('CSI_DATA'):
                continue
            r = pr.feed(line)
            if r is None:
                continue
            cls, smooth, proba, feats = r
            print('%s  单窗=%d人  平滑=%d人  能量比%.2f  相关%.3f'
                  % (time.strftime('%H:%M:%S'), cls, smooth,
                     feats['rel_energy'], feats['corr_mean']), flush=True)
    except KeyboardInterrupt:
        print('\n已停止')
    finally:
        ser.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-p', '--port', default='COM5')
    ap.add_argument('-b', '--baud', type=int, default=921600)
    ap.add_argument('-c', '--calib', default=DEFAULT_CALIB)
    ap.add_argument('--from-file', default=None)
    ap.add_argument('--stride', type=int, default=50, help='窗口步长（帧），50=1 秒')
    ap.add_argument('--vote', type=int, default=5, help='多数表决窗口数，1=关闭')
    ap.add_argument('--dump-csv', default=None)
    ap.add_argument('--quiet', action='store_true')
    args = ap.parse_args()

    if not os.path.exists(args.calib):
        print('找不到标定文件: %s' % args.calib)
        print('先跑: python build_count_dataset.py --src "data\\人数标定"')
        print('     python count_calibrate.py --csv "data\\count_feats.csv"')
        return 1
    with open(args.calib, 'r', encoding='utf-8') as f:
        est = TreeEstimator(json.load(f))
    print('标定已加载: %s（空房间基线 %.4f）' % (args.calib, est.empty_ref))

    pr = CountPredictor(est, args.stride, args.vote)
    try:
        if args.from_file:
            run_file(args.from_file, pr, args.quiet)
        else:
            run_serial(args.port, args.baud, pr)
    finally:
        if args.dump_csv and pr.rows:
            os.makedirs(os.path.dirname(args.dump_csv) or '.', exist_ok=True)
            with open(args.dump_csv, 'w', encoding='utf-8-sig', newline='') as f:
                w = csv.DictWriter(f, fieldnames=['win', 'raw', 'smooth'] + FEATURES)
                w.writeheader()
                w.writerows(pr.rows)
            print('窗口特征已存: %s' % args.dump_csv)
    return 0


if __name__ == '__main__':
    sys.exit(main())
